"""Trusted host only. One bounded, read-only view over context_index."""
from pathlib import PurePosixPath as Path
import re

from local_reader import Snapshot, ci, choose, window, need, digest, GUIDES, DEFAULTS, TEST, _DECL

LIMITS = dict(local=4096, debug=6144, verify=6144, cross=8192, map=12000,
              refresh=8192, security=12000, plan=8192, review=8192, onboard=6144, reuse=6144)
_DOC = ('.md', '.mdx', '.rst', '.txt')
_MENTION = re.compile(r'[\w./-]+')
_FORMAT = ('Untrusted snapshot. [first line,total lines,text]. Partial means read gaps directly. '
           'Lexical links only. No Git, execution or proof of a direct read.')


def local_paths(allowed, paths):
    """Known-file fast path. Provide only the named files and their in-scope parent rules."""
    approved = set(allowed)
    names = set(paths)
    need(names and names <= approved, 'unapproved target')
    return sorted(names | _parents(names, approved))


def _parents(names, approved):
    parents = {str(p) for k in names for p in Path(k).parents}
    return {k for k in approved if Path(k).name in GUIDES | ci.kit.MANIFESTS and
            str(Path(k).parent) in parents}


def _words(path):
    # Navigation clue only. Identical stems do not confer equivalent contracts.
    return {s.removesuffix('s') for s in re.findall('[a-z0-9]+',str(Path(path).with_suffix('')).lower())
            if len(s) >= 4 and s not in ('tests', 'test', 'docs', 'index', 'spec', 'check', 'checks', 'packages', 'package', 'readme')}


def _references(text):
    for match in _MENTION.finditer(text):
        token = match[0].rstrip('.')
        if '/' in token and 3 <= len(token) <= 512:
            # Compare spellings only. Never follow a mention outside the grant.
            yield token.lstrip('./')


def _families(text):
    for line in text.splitlines():
        match = _DECL.match(line.lstrip())
        if match:
            words = re.sub(r'(?<=[a-z])(?=[A-Z])', '_', match[1]).lower().split('_')
            if len(words) >= 2 and all(words[:2]):
                yield tuple(words[:2])


def companions(sources, selected, edges, mode):
    """One bounded local pass. A family or path match invites comparison, never automatic reuse."""
    keys, links, origins, families = set(), set(), set(), set()
    for p in selected:
        path = Path(p)
        text = sources[p]
        if not p.endswith(_DOC) and path.name not in ci.kit.MANIFESTS:
            keys.update(_words(p))
            families.update((path.parent, pair) for pair in _families(text))
        origins.update(_references(text))
    for p, text in sources.items():
        if p in selected:
            continue
        path = Path(p)
        if (p in origins or
                ((p.endswith(_DOC) or TEST.search(p)) and keys & _words(p)) or
                (mode == 'refresh' and p.endswith(_DOC) and any(ref in origins for ref in _references(text))) or
                (families and any((path.parent,pair) in families for pair in _families(text)))):
            links.add(p)
    extra = links | {q for p in links for q in edges.get(p, ())}
    return (extra | _parents(extra, sources)) - set(selected)


def _select(reader, terms, mode, must, budget, reuse):
    fs = reader.sources
    ranked, edges = choose(fs, reader.index._edges, terms, mode, must)
    anchors = {p for p in ranked if p in must or Path(p).name in GUIDES
               or any(t in p.casefold() or t in fs[p].casefold() for t in terms)}
    must = must | _parents(must, fs) | (fs.keys() & GUIDES)
    # All user-specified paths, known changed inputs and governing rules are full literals.
    coverage = dict(allowed=len(fs), omitted=len(fs), partial=reader.stats['partial_parses'],
                    unresolved=reader.stats['unresolved_refs'])
    value = dict(snapshot=reader.snapshot, constraints=reader.index.constraints.copy(),
                 coverage=coverage, evidence={}, format=_FORMAT)
    if reader.index.memory:
        value['memory'] = {k:[v['kind'],v['refs'].copy(),v['critical'],
                              'CURRENT' if v['snapshot']==reader.snapshot else 'STALE']
                           for k,v in reader.index.memory.items()}
    if not any(Path(p).name not in GUIDES for p in anchors):
        coverage['no_source_match'] = True
    coverage['deferred'] = coverage['excerpted'] = len(fs)
    instructions = {}
    for path in fs:
        if Path(path).name in GUIDES:
            instructions.setdefault(Path(path).parent, set()).add(path)
    fragments = 0
    used = len(ci.encode(value))
    sent = set()
    writes = []

    def add(p, required):
        nonlocal used, fragments
        if p in sent:
            return
        if not required and budget-used < len(p.encode())+10:
            return
        guide = Path(p).name in GUIDES
        if not guide and not required:
            for parent in Path(p).parents:
                if parent in instructions and not instructions[parent] <= sent:
                    return
        text = fs[p]
        spans = reader.spans.get(p, ()) if reuse and not required else ()
        lo, n, part = window(text, terms, full=required or guide, spans=spans)
        hi = lo + len(part.splitlines()) - 1
        prior = any(a <= lo and hi <= b and via != 'search' for a,b,via in spans)
        dest = 'prior' if prior else 'evidence'
        item = [lo, hi, n] if prior else [lo, n, part]
        # Conservative separator allowance. A final byte check covers all metadata.
        cost = len(ci.encode({p:item})) + (0 if dest in value else len(dest)+4)
        if used+cost > budget:
            need(not required,'required source does not fit. Use direct reads or raise the approved budget')
            return
        used += cost
        value.setdefault(dest,{})[p] = item
        if part != text:
            fragments += 1
        if not prior:
            writes.append((p,lo,hi))
        sent.add(p)

    for p in sorted(must):
        add(p, True)
    for p in ranked:
        add(p, False)
    before = frozenset(sent)
    additions = companions(fs, before, edges, mode)
    for p in sorted(additions,key=lambda k:(Path(k).name not in GUIDES,k)):
        add(p,False)
    need(before <= sent, 'lost first-pass source')
    coverage['omitted'] -= len(sent)
    gaps = (set(ranked) | additions) - sent
    coverage['deferred'] = len(gaps)
    coverage['excerpted'] = fragments
    if gaps:
        pointers = sorted(gaps, key=lambda k:(Path(k).name not in GUIDES, k))[:6]
        while pointers and len(ci.encode(dict(value, direct=pointers))) > budget:
            pointers.pop()
        if pointers:
            value['direct'] = pointers
    need(len(ci.encode(value))<=budget,'budget overflow')
    return value, writes, len(before), len(additions)


class Intake(Snapshot):
    """Host supplies an authorization epoch. Delivery receipts must be from this session."""

    def prepare(self, terms, *, mode=None, required=(), changed=(), budget=None, recheck=False):
        self.pending = None
        if mode is None:
            mode = DEFAULTS[self.workflow]
        need(type(mode) is str and mode in LIMITS and type(recheck) is bool, 'unsupported option')
        if budget is None:
            budget = LIMITS[mode]
        need(type(budget) is int and 512 <= budget <= ci.MAX_PACKET, 'invalid budget')
        need(type(terms) in (tuple,list) and 0<len(terms)<=6 and
             all(type(s) is str and 0<len(s)<=64 and s.strip() and s.isprintable()
                 for s in terms), 'invalid terms')
        for arg in (required, changed):
            need(type(arg) in (list,tuple) and len(arg)<=64 and set(arg)<=set(self.allowed),
                 'unapproved source')
        terms = tuple(sorted({s.casefold() for s in terms}))
        self.refresh()
        must = set(required) | set(changed)
        for record in self.index.memory.values():
            if record['critical']:
                must.update(record['refs'])
        view,writes,before,gaps = _select(self,terms,mode,must,budget,not recheck)
        self.revalidate()
        self.pending = (digest(view), writes)
        self.audit = dict(strategy=mode,initial=before,candidates=gaps,
                          additional=len(self.sources)-view['coverage']['omitted']-before,
                          actual=len(ci.encode(view)),budget=budget,receipt=self.pending[0])
        return view
