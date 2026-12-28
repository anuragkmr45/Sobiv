"""Read-only snapshot and lexical navigation for a stable, explicitly authorized checkout."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import os
import re
import stat
from pathlib import PurePosixPath as Path

import context_index as ci

need = ci.require


def digest(value):
    return ci.sha(ci.encode(value))


DEFAULTS = {'bootstrap-project-context': 'onboard', 'explore-codebase': 'local',
            'trace-flow': 'debug', 'plan-change': 'plan', 'review-change': 'review',
            'verify-change': 'verify', 'refresh-context': 'refresh'}
GUIDES = ci.kit.GUIDES | {'CONTRIBUTING.md'}
TEST = re.compile(r'(^|/)(checks?|tests?|spec)(/|[_.])|[.](test|spec)[.]',re.I)
DYNAMIC = re.compile(r'\b(import_module|getattr|registry|register|dispatchEvent|require\s*\(|import\s*\()')
TOKEN = re.compile(r'["\x27]([\w./-]{1,200})["\x27]')


def seal(index):
    """Also bind owner and directory identity. Failure invalidates all references."""
    keys = {}
    with ExitStack() as stack:
        root = ci.open_root(stack,index.root)
        def metadata(st):
            need(st.st_dev==index.root_id[0],'filesystem boundary')
            return (*ci.identity(st),st.st_uid,st.st_gid,getattr(st,"st_flags",None))
        keys['']=metadata(os.fstat(root))
        for path in index.paths:
            parent = root
            parts = path.split('/')
            try:
                with ExitStack() as handles:
                    for i,part in enumerate(parts[:-1],1):
                        parent = ci.directory(handles,part,parent)
                        keys['/'.join(parts[:i])]=metadata(os.fstat(parent))
                    st = os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)
                    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,'unsafe source shape')
                    keys[path]=metadata(st)
            except FileNotFoundError:
                keys[path]=None
    return digest(keys)


def choose(sources, edges, terms, mode, priority):
    """Combine literal hits and lexical neighbors without treating a match as a contract."""
    layouts = Counter(ci.layout(k) for k in sources)
    guides, hits, extra = set(), set(), set()
    adj = defaultdict(set)
    for p, text in sources.items():
        if Path(p).name in GUIDES:
            guides.add(p)
        low = text.casefold()
        if any(t in low or t in p.casefold() for t in terms):
            hits.add(p)
        group = ci.layout(p)
        if mode == 'map' and (not group or layouts[group] < 16):
            extra.add(p)
        neighbors = set(edges[p]['resolved'])
        if p.endswith(('.json', '.yaml', '.toml', '.yml', '.py', '.mjs', '.js', '.ts')):
            for item in TOKEN.finditer(text):
                word = item[1]
                for dest in (word, word.replace('.', '/') + '.py'):
                    if dest in sources:
                        neighbors.add(dest)
        for q in neighbors - {p}:
            adj[p].add(q)
            adj[q].add(p)

    if mode == 'onboard':
        extra.update(p for p in sources if '/' not in p and
                     (p in ci.kit.MANIFESTS or p.lower().startswith(('readme', 'codeowners'))))
    seed = (priority | hits) & sources.keys()
    related = set(seed)
    front = seed
    depth = 1 if mode == 'local' else 2
    if mode in ('cross', 'security', 'map', 'refresh', 'review', 'reuse', 'plan') or any(
            edges[p]['partial'] or edges[p]['unresolved'] or DYNAMIC.search(sources[p]) for p in seed):
        depth = len(sources)
    for _ in range(depth):
        front = {y for x in front for y in adj[x]} - related
        if not front:
            break
        related.update(front)

    choices = related | extra
    parents = {parent for p in choices for parent in Path(p).parents}
    choices.update(p for p in guides if Path(p).parent in parents or Path(p).parent == Path('.') or mode == 'map')

    def rank(p):
        family = ci.layout(p)
        repeated = bool(family and layouts[family] >= 16 and (p not in related or p in seed))
        test = bool(TEST.search(p))
        preferred = ((mode in ('verify', 'debug', 'review') and test) or
                     (mode in ('refresh', 'plan') and p.endswith(('.md', '.mdx', '.rst'))) or
                     (mode == 'onboard' and p in extra) or
                     (mode == 'reuse' and p in hits and any(
                         (decl := _DECL.match(line.lstrip())) and any(t in decl[1].casefold() for t in terms)
                         for line in sources[p].splitlines())))
        return (p not in priority, p not in guides, repeated, p not in related,
                not preferred, p not in hits, not test, -ci.priority(p, sources[p], terms), p.count('/'), p)
    return sorted(choices, key=rank), adj


_DECL = re.compile(r'^(?:(?:export|default|async|public|private|abstract|static|declare)\s+)*'
                   r'(?:def|class|function|const|let|var|interface|type|enum|fn|func|struct|trait)\s+([\w$]+)')


def _locations(lines, terms):
    # Definition before usage, then import or narrative. These are lexical hints, not binding proofs.
    ranked = []
    for i, raw in enumerate(lines):
        line = raw.lstrip()
        lower = line.casefold()
        if not any(t in lower for t in terms):
            continue
        decl = _DECL.match(line)
        if decl and any(t in decl[1].casefold() for t in terms):
            rank = 0
        elif line.startswith(('#', '//', '/*', '* ', 'import ', 'from ')):
            rank = 2
        else:
            rank = 1
        ranked.append((rank, i))
    if not ranked:
        return [0]
    relevant = sorted(ranked)
    return [i for rank, i in relevant if rank < 2 or relevant[0][0] == 2]


def window(text, terms, full=False, spans=()):
    """Return a whole source or a precise range around a new occurrence where available."""
    lines = text.splitlines()
    if full or len(text.encode()) <= 2400:
        return 1, len(lines), text
    locations = _locations(lines, terms)
    lines = text.splitlines(keepends=True)
    excluded = set()
    for lo, hi, via in spans:
        if via != 'search':
            excluded.update(range(lo-1, hi))
    hit = next((i for i in locations if i not in excluded), locations[0])
    start, stop = max(0, hit-2), min(hit+6, len(lines))
    while stop-start > 1 and len(''.join(lines[start:stop]).encode()) > 2400:
        if start < hit:
            start += 1
        else:
            stop -= 1
    return start+1, len(lines), ''.join(lines[start:stop])


def read_span(text, page):
    """Validate the local broker's one-based, numbered direct-read format."""
    lines = text.splitlines()
    need(type(page) is dict and set(page) == {'lines', 'total', 'next_line'}
         and type(page['total']) is int and page['total'] == len(lines)
         and type(page['lines']) is list and 0 < len(page['lines']) <= 180
         and all(type(x) is str for x in page['lines']), 'invalid direct receipt')
    start = page['lines'][0].partition(' ')[0]
    need(start.isascii() and start.isdecimal() and len(start) <= 8, 'invalid line number')
    first = int(start)
    last = first + len(page['lines']) - 1
    need(1 <= first <= last <= len(lines)
         and page['lines'] == [f'{i} {lines[i-1]}' for i in range(first, last+1)]
         and (page['next_line'] is None if last == len(lines)
              else type(page['next_line']) is int and page['next_line'] == last+1),
         'incomplete direct receipt')
    return first, last


class Snapshot:
    """Caller is the trusted broker. No model can provide the authorization callback or receipts."""
    def __init__(self, root, files, authorize, *, workflow='explore-codebase', resume=None):
        self.authorize = authorize
        self.grant = authorize()
        need(type(files) in (tuple, list) and 0 < len(files) <= ci.MAX_FILES and
             not any(part.casefold().startswith(('id_rsa','id_ed25519'))
                     for name in files for part in ci.acceptable(name).split('/')),
             'protected identity')
        ci.identifiers([self.grant])
        self.index = ci.Session(root,files,workflow=workflow,grant=self.grant,
                      constraints=['data-only','no-command','no-writes','review-omissions'],resume=resume)
        self.workflow = workflow
        self.allowed = self.index.paths
        self.scope = self.index.scope
        self.root = self.index.root
        self.conditions = tuple(self.index.constraints)
        self.wipe()

    def wipe(self):
        self.spans = defaultdict(list)
        self.names = set()
        self.direct = set()
        self.full = set()
        self.sources = {}
        self.snapshot = None
        self.pending = None
        self.sealed = None
        self.index._seen.clear()
        self.index._checked = False

    def authority(self):
        try:
            allowed = (self.authorize()==self.grant and self.index.paths==self.allowed
                       and self.index.scope==self.scope and self.index.root==self.root
                       and tuple(self.index.constraints)==self.conditions)
        except Exception:
            self.wipe()
            raise
        if not allowed:
            self.wipe()
            raise PermissionError('expired or changed authorization')

    def refresh(self):
        try:
            self.authority()
            start = seal(self.index)
            fs,stats=self.index._refresh()
            self.authority()
            need(start==seal(self.index),'unstable scope')
            key = digest([start,self.index.snapshot])
            need(not stats['unavailable'], 'missing or protected source in scope')
            if self.snapshot != key:
                self.wipe()
            self.sealed = start
            self.snapshot = self.index.snapshot = key
            self.sources = fs
            self.index._seen = set(self.full)
            self.index._checked = True
            self.stats = stats
            return key
        except Exception:
            self.wipe()
            raise

    def mark(self, p, start, stop, via):
        if stop >= start and (start, stop, via) not in self.spans[p]:
            self.spans[p].append((start, stop, via))
        if via != 'search' and start == 1 and stop == len(self.sources[p].splitlines()):
            self.full.add(p)
            self.index._seen.add(p)
            if via == 'read':
                self.direct.add(p)

    def observe(self, tool, value, at):
        """Validate a complete trusted broker reply before granting any delivery credit."""
        self.revalidate()
        need(tool in ('repo_read', 'repo_search', 'repo_list'), 'unsupported observation')
        need(self.snapshot and at == self.snapshot and type(value) is dict, 'foreign observation')
        spans = []
        if tool == 'repo_read':
            need(0 < len(value) <= 8, 'invalid read count')
            for path, page in value.items():
                need(path in self.sources, 'unknown path')
                first, last = read_span(self.sources[path], page)
                spans.append((path, first, last, 'read'))
        elif tool == 'repo_search':
            for line in value['lines']:
                match = re.fullmatch(r'([^:\n]+):([1-9]\d*): (.*)', line)
                if not match or match[1] not in self.sources:
                    continue
                lines = self.sources[match[1]].splitlines()
                number = int(match[2])
                if number <= len(lines) and lines[number-1] == match[3]:
                    spans.append((match[1], number, number, 'search'))
        else:
            self.names.update(set(value['lines']) & self.sources.keys())
        for span in spans:
            self.mark(*span)

    def revalidate(self):
        self.authority()
        try:
            need(self.sealed and self.sealed == seal(self.index), 'snapshot changed')
            self.authority()
        except Exception:
            self.wipe()
            raise

    def delivered(self, packet):
        self.revalidate()
        need(self.pending and self.pending[0] == digest(packet) and packet['snapshot'] == self.snapshot,
             'invalid or duplicate packet receipt')
        for path, lo, hi in self.pending[1]:
            self.mark(path, lo, hi, 'packet')
        self.pending = None
