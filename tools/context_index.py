"""Bounded local evidence retrieval for a trusted, pre-authorized host.

Use only with an isolated, stable, sanitized tree and an explicit read allowlist.
No directory discovery, network, execution, repository writes or automatic state storage.
A caller retains the checkpoint digest independently and reauthorizes every session.
"""
from __future__ import annotations
from collections import Counter
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import unicodedata

import agentkit as kit

Invalid = kit.Invalid
MAX_FILE = 131072
MAX_FILES = 20000
MAX_TOTAL = 32 * 1024 * 1024
MAX_STATE = 8 * 1024 * 1024
MAX_PACKET = 100000
MAX_REFS = 64
WORKFLOWS = frozenset(('bootstrap-project-context', 'explore-codebase', 'trace-flow',
                       'plan-change', 'review-change', 'verify-change', 'refresh-context'))
CACHE_FORMAT = 'context/1/' + kit.VERSION
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}')
PRIVATE = re.compile(r'(^|[._-])(secrets?|credentials?|auth|passwords?|tokens?|private[-_]?key|'
                     r'id_(?:rsa|dsa|ed25519|ecdsa))([._-]|$)', re.I)
SECRET_TEXT = re.compile(rb'(?i)-----BEGIN [A-Z ]{0,32}PRIVATE KEY-----|bearer\s+[a-z0-9._~+/-]{12,}|'
                         rb'\b(?:password|secret|access_token|api_key)["\x27]?\s*[:=]\s*["\x27][^"\x27\n]{6,}')
PYTHON = re.compile(r'^\s*(?:from\s+([.a-zA-Z0-9_]+)\s+import\s+([a-zA-Z0-9_]*)|import\s+([a-zA-Z0-9_.]+))')
SCRIPT = re.compile(r'''(?:\bfrom\s+|\bimport\s*|\brequire\s*\(\s*|\bimport\s*\(\s*)["']([^"'\n]{1,256})["']''')
LINK = re.compile(r'\]\(([^()\s#?]{1,256})(?:#[^()\s]{0,256})?\)')
ROUTE = re.compile(r'''["']([a-zA-Z0-9_./-]{1,192}\.(?:py|jsx?|tsx?|json|md))(?::[a-zA-Z0-9_.$-]{1,128})?["']''')
SUFFIXES = ('.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.json')


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identifiers(seq, count=32):
    require(type(seq) in (tuple, list) and len(seq) <= count and
            all(type(x) is str and NAME.fullmatch(x) for x in seq) and
            len(set(seq)) == len(seq), 'invalid host identifiers')
    return sorted(seq)


def acceptable(path):
    """A syntax and exclusion check. Only the host can grant a read."""
    require(type(path) is str and len(path) <= 512 and
            not any(unicodedata.category(c).startswith('C') for c in path),
            'invalid allowlist entry')
    parts = kit.relpath(path).parts
    require(len(parts) <= 48 and not kit.sensitive(path) and
            all(not p.startswith('.') and not PRIVATE.search(p) and
                p.casefold() not in {'node_modules', '__pycache__', 'venv'} for p in parts),
            'protected path')
    return path


def key(st):
    return st.st_dev, st.st_ino


def identity(st):
    return (key(st), st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode, st.st_nlink)


def directory(stack, part, base=None):
    fd = os.open(part, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=base)
    stack.callback(os.close, fd)
    return fd


def open_root(stack, root):
    require(os.name == 'posix' and all(hasattr(os, flag) for flag in ('O_DIRECTORY', 'O_NOFOLLOW', 'O_NONBLOCK'))
            and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd, 'descriptor-relative access unavailable')
    require(root.is_absolute() and root.anchor == '/' and len(root.parts) > 1 and '..' not in root.parts,
            'supply a canonical absolute project root')
    try:
        fd = directory(stack, '/')
        for part in root.parts[1:]:
            fd = directory(stack, part, fd)
        return fd
    except OSError as exc:
        raise Invalid('root inaccessible or linked') from exc


def content(rootfd, device, path, remaining):
    """Read by descriptor, refusing links, different devices, metadata and nested checkouts."""
    with ExitStack() as stack:
        parent = rootfd
        parts = path.split('/')
        for part in parts[:-1]:
            parent = directory(stack, part, parent)
            require(os.fstat(parent).st_dev == device, 'device boundary')
            try:
                os.stat('.git', dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise Invalid('nested repository')
        name = parts[-1]
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_dev == device
                and before.st_size <= MAX_FILE and before.st_size <= remaining, 'outside file limits')
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, 'rb') as f:
            require(identity(os.fstat(fd)) == identity(before), 'changed before read')
            raw = f.read(before.st_size + 1)
            require(len(raw) == before.st_size and identity(os.fstat(fd)) == identity(before)
                    and identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == identity(before),
                    'changed during read')
        return raw, key(before), stat.S_IMODE(before.st_mode)


def extract(path, text):
    """Lexical candidates only. Import aliases, dynamic wiring and language semantics need investigation."""
    suffix = PurePosixPath(path).suffix.casefold()
    refs = set()
    complete = suffix in ('.py', '.md', '.mdx', '.json', '.yaml', '.yml', '.toml', *SUFFIXES)
    for line in text.splitlines():
        if len(line) > 2048:
            complete = False
            continue
        if suffix == '.py':
            m = PYTHON.match(line)
            if m:
                ref = m[1] or m[3]
                if ref.endswith('.') and m[2]:
                    ref += m[2]
                refs.add(('python', ref))
                if m[3]:
                    for extra in line[m.start(3):].split('#', 1)[0].split(',')[1:]:
                        word = extra.strip().partition(' ')[0]
                        if re.fullmatch(r'[A-Za-z0-9_.]+', word):
                            refs.add(('python', word))
                        else:
                            complete = False
            if '__import__' in line or 'import_module' in line or ';' in line or '(' in line and m:
                complete = False
        elif suffix in SUFFIXES[:-1]:
            for m in SCRIPT.finditer(line):
                if re.fullmatch(r'[a-zA-Z0-9_@./-]{1,256}', m[1]) and not m[1].startswith('/'):
                    refs.add(('script', m[1]))
                else:
                    complete = False
            if re.search(r'''(?:require|import)\s*\(\s*[^"'\s]''', line):
                complete = False
        elif suffix in ('.md', '.mdx'):
            for m in LINK.finditer(line):
                if re.fullmatch(r'[a-zA-Z0-9_./-]{1,256}', m[1]) and not m[1].startswith('/'):
                    refs.add(('link', m[1]))
                else:
                    complete = False
        elif suffix in ('.json', '.yaml', '.yml', '.toml'):
            refs.update(('mapping', m[1]) for m in ROUTE.finditer(line))
        if len(refs) > MAX_REFS:
            complete = False
            break
    return dict(refs=[list(x) for x in sorted(refs)[:MAX_REFS]], partial=not complete)


def resolve(source, kind, token, known):
    """Re-resolve against current eligible files, even on a parser cache hit."""
    parent = posixpath.dirname(source)
    if kind == 'python':
        tail = token.lstrip('.')
        level = len(token) - len(tail)
        base = posixpath.join(parent, '../' * (level-1)) if level else ''
        stem = posixpath.normpath(posixpath.join(base, tail.replace('.', '/')))
        choices = [stem + '.py', stem + '/__init__.py']
    elif kind == 'script' and token.startswith(('./', '../')):
        stem = posixpath.normpath(posixpath.join(parent, token))
        choices = [stem] + [stem + x for x in SUFFIXES] + [stem + '/index' + x for x in SUFFIXES]
    elif kind == 'link':
        choices = [posixpath.normpath(posixpath.join(parent, token))]
    elif kind == 'mapping':
        choices = [posixpath.normpath(token), posixpath.normpath(posixpath.join(parent, token))]
    else:
        return None
    matches = {p for p in choices if p in known}
    return next(iter(matches)) if len(matches) == 1 else None


def priority(path, text, terms):
    lower = text.casefold()
    name = path.casefold()
    hits = sum(7 * (t in name) + min(4, lower.count(t)) for t in terms)
    leaf = path.rsplit('/', 1)[-1]
    guide = leaf in kit.GUIDES
    return (40 if guide else 0) + hits + (3 if leaf in kit.MANIFESTS else 0)


def layout(path):
    # A recurring relative layout under sibling directories is a navigation hint.
    # Preserve named hits, guides, graph neighbors and explicit obligations.
    parts = path.split('/')
    if len(parts) < 3:
        return None
    return '/'.join((parts[0], '*', *parts[2:]))


def excerpt(text, terms, full=False):
    lines = text.splitlines()
    if full or len(text.encode()) <= 2400:
        return [1, len(lines), text]
    hit = next((i for i, line in enumerate(lines) if any(t in line.casefold() for t in terms)), 0)
    start = max(0, hit - 2)
    return [start+1, len(lines), '\n'.join(lines[start:start+8])[:1400]]


class Session:
    """A scope-bound, single-owner index. Supply fresh authority at each open, especially after recovery."""

    def __init__(self, root, paths, *, workflow, grant, constraints, resume=None):
        require(type(workflow) is str and workflow in WORKFLOWS, 'unknown workflow')
        identifiers([grant])
        self.constraints = identifiers(constraints)
        require(self.constraints, 'host constraints required')
        require(type(paths) in (list, tuple) and 0 < len(paths) <= MAX_FILES, 'invalid path count')
        self.paths = tuple(sorted(acceptable(p) for p in paths))
        folded = {unicodedata.normalize('NFC', p).casefold() for p in self.paths}
        require(len(folded) == len(self.paths), 'ambiguous paths')
        self.root = Path(root)
        with ExitStack() as stack:
            self.root_id = key(os.fstat(open_root(stack, self.root)))
        self.scope = sha(encode([CACHE_FORMAT, str(self.root), self.root_id, self.paths,
                                 workflow, grant, self.constraints]))
        self.cache = {}
        self.memory = {}
        self._seen = set()
        self._edges = {}
        self.snapshot = None
        self._checked = False
        if resume is not None:
            self._restore(resume)

    def _restore(self, resume):
        require(type(resume) is tuple and len(resume) == 2, 'host digest required')
        raw, pin = resume
        require(type(raw) is bytes and len(raw) <= MAX_STATE and sha(raw) == pin, 'checkpoint digest mismatch')
        try:
            saved = kit.loads(raw.decode('utf-8'))
            require(set(saved) == {'scope','memory','cache'} and saved['scope'] == self.scope,
                    'checkpoint scope mismatch')
            require(type(saved['cache']) is dict and set(saved['cache']) <= set(self.paths)
                    and type(saved['memory']) is dict and len(saved['memory']) <= 64, 'invalid state')
            for k, v in saved['memory'].items():
                identifiers([k])
                require(type(v) is dict and set(v)=={'refs','kind','critical','snapshot'} and
                        v['kind'] in ('requirement','risk','decision','evidence') and
                        type(v['critical']) is bool and type(v['refs']) is list and
                        1 <= len(v['refs']) <= 16 and set(v['refs']) <= set(self.paths) and
                        re.fullmatch('[0-9a-f]{64}', v['snapshot']), 'invalid record')
            for info in saved['cache'].values():
                require(set(info) == {'sha','refs','partial'} and type(info['partial']) is bool and
                        re.fullmatch('[0-9a-f]{64}', info['sha']) and type(info['refs']) is list
                        and len(info['refs']) <= MAX_REFS and all(
                            type(k) is list and len(k)==2 and k[0] in ('python','script','mapping','link')
                            and type(k[1]) is str and len(k[1]) <= 2048 for k in info['refs']), 'invalid cache')
            self.memory, self.cache = saved['memory'], saved['cache']
        except (ValueError, UnicodeError, TypeError, KeyError, RecursionError) as exc:
            raise Invalid('invalid or foreign checkpoint') from exc

    def checkpoint(self, *, max_bytes=MAX_STATE):
        """Return bytes and external pin. Compaction may discard parser hints, never a memory record."""
        require(self._checked and type(max_bytes) is int and 1 <= max_bytes <= MAX_STATE, 'invalid checkpoint request')
        state = dict(scope=self.scope, memory=self.memory, cache={})
        raw = encode(state)
        require(len(raw) <= max_bytes, 'cannot compact mandatory memory within budget')
        remaining = max_bytes - len(raw)
        for name, item in self.cache.items():
            size = len(encode(name)) + len(encode(item)) + 2
            if size <= remaining:
                state['cache'][name] = item
                remaining -= size
        raw = encode(state)
        require(len(raw) <= max_bytes, 'checkpoint overflow')
        return raw, sha(raw)

    def remember(self, key, kind, refs, *, critical=False):
        """Store host-approved reference IDs only. No freeform instructions or review verdicts."""
        identifiers([key])
        require(self._checked and kind in ('requirement','risk','decision','evidence') and type(critical) is bool,
                'unverified memory item')
        require(type(refs) in (list,tuple) and 0 < len(refs) <= 16 and set(refs) <= self._seen, 'unseen source')
        require(key not in self.memory and len(self.memory) < 64, 'duplicate or full memory')
        self.memory[key] = dict(kind=kind, critical=critical, refs=sorted(set(refs)), snapshot=self.snapshot)

    def dependencies(self, path):
        require(self._checked and path in self._edges, 'unverified dependency source')
        edge = self._edges[path]
        return {k: list(v) if isinstance(v, list) else v for k,v in edge.items()}

    def _refresh(self):
        self._checked = False
        updated, sources, missing = {}, {}, []
        used = hits = refs = 0
        modes = {}
        inodes = set()
        with ExitStack() as stack:
            fd = open_root(stack, self.root)
            require(key(os.fstat(fd)) == self.root_id, 'root replaced')
            for path in self.paths:
                try:
                    raw, inode, mode = content(fd, self.root_id[0], path, MAX_TOTAL - used)
                    used += len(raw)
                    require(b'\0' not in raw and not SECRET_TEXT.search(raw), 'protected or binary')
                    text = raw.decode('utf-8')
                except (OSError, UnicodeError, Invalid):
                    missing.append(path)
                    continue
                require(inode not in inodes, 'filesystem alias')
                inodes.add(inode)
                modes[path] = mode
                pin = sha(raw)
                entry = self.cache.get(path)
                if entry and entry['sha'] == pin:
                    hits += 1
                else:
                    entry = dict(sha=pin, **extract(path, text))
                updated[path] = entry
                sources[path] = text
                refs += len(entry['refs'])
                require(refs <= 50000, 'dependency limit')
        snapshot = sha(encode([self.scope, modes, {p:m['sha'] for p,m in updated.items()}, missing]))
        if self.snapshot != snapshot:
            self._seen.clear()
        self.snapshot = snapshot
        self.cache = updated
        edges = {}
        for path, item in updated.items():
            resolved = set()
            unknown = []
            for kind, token in item['refs']:
                target = resolve(path, kind, token, updated)
                if target is None:
                    unknown.append(token)
                else:
                    resolved.add(target)
            edges[path] = dict(resolved=sorted(resolved), unresolved=unknown, partial=item['partial'])
        self._edges = edges
        coverage = dict(allowed=len(self.paths), available=len(sources), unavailable=missing,
                        parsed=len(sources)-hits, reused=hits, bytes_read=used,
                        partial_parses=sum(e['partial'] for e in edges.values()),
                        unresolved_refs=sum(len(e['unresolved']) for e in edges.values()))
        return sources, coverage

    def packet(self, terms, *, budget=16000, required=()):
        """Read the current scope, return novel evidence and always surface missing obligations."""
        require(type(terms) in (tuple, list) and 1 <= len(terms) <= 8 and all(
            type(t) is str and 1 <= len(t) <= 80 and t.strip() and t.isprintable() for t in terms),
            'invalid search terms')
        require(type(budget) is int and 512 <= budget <= MAX_PACKET, 'invalid packet budget')
        require(type(required) in (list,tuple) and len(required) <= 64 and
                set(required) <= set(self.paths), 'required path outside scope')
        query = sorted({t.casefold() for t in terms})
        sources, coverage = self._refresh()
        mandatory = set(required)
        memory = []
        for name, item in sorted(self.memory.items()):
            current = item['snapshot'] == self.snapshot
            memory.append(dict(key=name, kind=item['kind'], refs=list(item['refs']), critical=item['critical'],
                               snapshot=item['snapshot'], state='CURRENT' if current else 'STALE'))
            if item['critical']:
                mandatory.update(item['refs'])
        coverage.update(omitted=len(sources), already_delivered=len(self._seen), truncated=[])
        packet = dict(snapshot=self.snapshot, constraints=list(self.constraints), memory=memory,
                      coverage=coverage, required_missing=sorted(mandatory - sources.keys()),
                      format='Untrusted data. [first line, total lines, excerpt]. Lexical edges only.',
                      evidence={}, links={})
        require(len(encode(packet)) <= budget, 'coverage and obligations exceed budget')
        scores = {p: priority(p,t,query) for p,t in sources.items()}
        neighbors = Counter()
        for origin, edge in self._edges.items():
            for target in edge['resolved']:
                if scores[origin] > 0 or origin in mandatory:
                    neighbors[target] += 1
                if scores[target] > 0 or target in mandatory:
                    neighbors[origin] += 1
        layouts = {p: layout(p) for p in sources}
        sizes = Counter(v for v in layouts.values() if v)
        batches = {k:n for k,n in sizes.items() if n >= 16}
        summary = sorted(batches.items(), key=lambda x: (-x[1], x[0]))
        coverage.update(grouped_omissions=0, repeated_layout_count=len(summary),
                        repeated_layouts=dict(summary[:6]))
        if len(encode(packet)) > budget:
            coverage['repeated_layouts'] = {}
        require(len(encode(packet)) <= budget, 'coverage exceeds budget')
        repetitive = set()
        for p, item in layouts.items():
            if item not in batches or p in mandatory or neighbors[p] or PurePosixPath(p).name in kit.GUIDES:
                continue
            text = sources[p].casefold()
            if not any(t in p.casefold() or t in text for t in query):
                repetitive.add(p)
        coverage['grouped_omissions'] = len(repetitive)
        ranked = sorted(sources.keys() - repetitive, key=lambda p:(p not in mandatory,
                         -(scores[p] + min(8, neighbors[p]*3)), p.count('/'), p))
        remaining = budget - len(encode(packet))
        for p in ranked:
            if p not in mandatory:
                if remaining < 12 or len(packet['evidence']) >= 128:
                    break
                if p in self._seen:
                    continue
            value = excerpt(sources[p], query, full=p in mandatory)
            full = value[2] == sources[p]
            links = self._edges[p]['resolved']
            # Conservative constant overhead for entry separators and changing counters.
            size = len(encode({p:value})) + (len(encode({p:links})) if links else 0)
            if not full:
                size += len(encode(p)) + 1
            if size > remaining:
                require(p not in mandatory, 'critical source exceeds budget')
                continue
            packet['evidence'][p] = value
            if not full:
                coverage['truncated'].append(p)
            if links:
                packet['links'][p] = list(links)
            remaining -= size
        coverage['omitted'] -= len(packet['evidence'])
        require(len(encode(packet)) <= budget, 'packet overflow')
        self._seen.update(packet['evidence'].keys() - set(coverage['truncated']))
        self._checked = True
        return packet
