#!/usr/bin/env python3
"""Sobiv read-only metadata and static checks. No repository code execution. JSON to stdout."""
from __future__ import annotations
import argparse
import collections
import hashlib
import heapq
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import stat
import subprocess
import sys
import threading
import unicodedata
from urllib.parse import unquote, urlsplit

VERSION = '3.0.0-rc9'
MAX_BYTES = 2_000_000
MAX_GIT_BYTES = 64_000_000
MAX_PATHS = 250_000
RESERVED_CHARACTERS = re.compile(r'[\x00-\x1f<>:"|?*\\]')
DEVICE_STEMS = frozenset({'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'} |
                         {prefix + n for prefix in ('COM', 'LPT') for n in '123456789¹²³'})
EXCLUDED_DIRS = {'.git', 'node_modules', '.venv', 'venv', '__pycache__', '.cache'}
GUIDES = {'AGENTS.md', 'AGENTS.override.md', 'CLAUDE.md', 'copilot-instructions.md'}
LAYOUTS = {'.agents', '.claude', '.github', '.codex', '.copilot'}
MANIFESTS = {'package.json','pnpm-workspace.yaml','pyproject.toml','setup.py','setup.cfg','requirements.txt','Cargo.toml','go.mod','go.work','pom.xml','build.gradle','build.gradle.kts','settings.gradle','settings.gradle.kts','Makefile','CMakeLists.txt','Gemfile','composer.json','mix.exs','deno.json','deno.jsonc','Dockerfile','compose.yaml','docker-compose.yml','WORKSPACE','WORKSPACE.bazel','MODULE.bazel','BUILD','BUILD.bazel','nx.json','turbo.json','lerna.json','pubspec.yaml','Package.swift','global.json','meson.build'}
DISPOSITIONS = {'INVENTORIED','INSPECTED','NOT_INSPECTED','EXCLUDED','UNREADABLE','NOT_MATERIALIZED','BOUNDARY','SYMLINK'}
CLASSES = {'DOCUMENTED_ONLY','DECLARED','SOURCE_VERIFIED','TEST_VERIFIED','RUNTIME_VERIFIED','INFERRED','PLANNED','UNKNOWN'}

class Invalid(ValueError): pass

def result(kind, **kw):
    return {'schema_version':'1','tool_version':VERSION,'kind':kind,**kw}

def strict_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise Invalid('duplicate key: '+str(k))
        d[k]=v
    return d

def loads(s):
    return json.loads(s, object_pairs_hook=strict_pairs, parse_constant=lambda s: (_ for _ in ()).throw(Invalid('non-finite JSON number')))

def sensitive(rel):
    parts=tuple(x.casefold() for x in PurePosixPath(rel).parts)
    names={'.ssh','.aws','.gnupg','.kube','secrets','credentials','id_rsa','id_ed25519',
           'credentials.json','secrets.json','.npmrc','.pypirc','netrc','.netrc','.git-credentials'}
    if any(x.startswith('.env') or x in names or x.endswith(('.pem','.key','.p12','.pfx','.jks','.kdbx')) for x in parts):
        return True
    path='/'+('/'.join(parts))+'/'
    return any(s in path for s in ('/.codex/auth.json/','/.docker/config.json/','/.config/gh/hosts.yml/'))

def relpath(s):
    if not isinstance(s,str) or not s or RESERVED_CHARACTERS.search(s) or s.startswith('/') or PureWindowsPath(s).drive:
        raise Invalid('unsafe/nonportable relative path: '+repr(s))
    p=PurePosixPath(s)
    if not p.parts or '..' in p.parts or str(p)!=s:
        raise Invalid('unsafe/noncanonical relative path: '+repr(s))
    for part in p.parts:
        stem = part.partition('.')[0].rstrip(' ').upper()
        if part.casefold() == '.git' or part.endswith((' ', '.')) or stem in DEVICE_STEMS:
            raise Invalid('unsafe/noncanonical relative path: '+repr(s))
    return p

def linked_entry(path, entry):
    if stat.S_ISLNK(entry.st_mode):
        return True
    if getattr(entry, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        return True
    return hasattr(path, 'is_junction') and path.is_junction()


def link_boundary(p):
    try:
        return linked_entry(p, p.lstat())
    except FileNotFoundError:
        return False


def rootpath(p):
    q=Path(p).absolute()
    # A lookup below a link can consult its target before the link is refused.
    if any(link_boundary(x) for x in (*reversed(q.parents),q)) or not q.is_dir(): raise Invalid('root must be an existing directory, with no symlink/junction in its path; supply the resolved path')
    return q.resolve(strict=True)

def git_boundary(directory):
    # Existence predicates may suppress permission failures. Any marker, even
    # a dangling link, is a boundary. Only a missing marker permits descent.
    try:
        (directory / '.git').lstat()
    except FileNotFoundError:
        return False
    return True


def checked_path(root, rel, allow_sensitive=False):
    """Return the path and its final no-follow metadata for this lookup only."""
    p = relpath(rel)
    if not allow_sensitive and sensitive(rel):
        raise Invalid('sensitive path excluded: ' + rel)
    q = root
    for part in p.parts:
        q = q / part
        try:
            entry = q.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return root / p, None
        if linked_entry(q, entry):
            raise Invalid('symlink boundary: ' + rel)
        if stat.S_ISDIR(entry.st_mode) and git_boundary(q):
            raise Invalid('nested repository boundary: ' + rel)
    if stat.S_ISREG(entry.st_mode) and entry.st_nlink != 1:
        raise Invalid('hard-linked file boundary: ' + rel)
    return q, entry


def safe(root, rel, allow_sensitive=False):
    return checked_path(root, rel, allow_sensitive)[0]


def read_bytes(root,rel):
    p, entry = checked_path(root, rel)
    if entry is None or not stat.S_ISREG(entry.st_mode): raise Invalid('not a regular file: '+rel)
    flags=os.O_RDONLY | getattr(os,'O_BINARY',0) | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    with os.fdopen(os.open(p,flags),'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not os.path.samestat(st, entry):raise Invalid('unsafe file: '+rel)
        raw=f.read(MAX_BYTES+1)
        end=os.fstat(f.fileno())
    if len(raw)>MAX_BYTES: raise Invalid('file exceeds read limit: '+rel)
    fields=('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    if any(getattr(s,k)!=getattr(entry,k) for s in (st,end,p.lstat()) for k in fields):
        raise Invalid('file changed during read: '+rel)
    return raw

def read(root,rel):
    return read_bytes(root,rel).decode('utf-8-sig',errors='strict')

def read_json(root,rel): return loads(read(root,rel))
def validate_contract(name,obj):
    from jsonschema import Draft202012Validator
    schema=loads((Path(__file__).resolve().parents[1]/'schemas'/(name+'.schema.json')).read_text(encoding='utf-8'))
    errors=list(Draft202012Validator(schema).iter_errors(obj))
    if errors:raise Invalid('schema '+name+' rejected input at '+str(list(errors[0].absolute_path))+' ('+str(errors[0].validator)+')')
    return obj
def contract_input(root,rel,name):return validate_contract(name,read_json(root,rel))

def bounded_git(cmd,env):
    """Drain both pipes concurrently and stop Git before retaining excess data."""
    streams=[bytearray(),bytearray()]
    guard=threading.Lock()
    errors=[]
    child=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def drain(pipe,destination):
        try:
            with pipe:
                while chunk:=pipe.read1(min(65536,MAX_GIT_BYTES+1)):
                    with guard:
                        if sum(map(len,streams))+len(chunk)>MAX_GIT_BYTES:
                            errors.append('Git output exceeds limit')
                            child.kill()
                            return
                        destination.extend(chunk)
        except OSError:
            errors.append('Git output could not be read')
            child.kill()
    readers=[threading.Thread(target=drain,args=(pipe,dest),daemon=True)
             for pipe,dest in zip((child.stdout,child.stderr),streams)]
    try:
        for reader in readers:reader.start()
        code=child.wait(timeout=45)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
        for reader in readers:
            if reader.ident is not None:reader.join(timeout=2)
    if errors:raise Invalid(errors[0])
    if any(reader.is_alive() for reader in readers):raise Invalid('Git stream did not close')
    return subprocess.CompletedProcess(cmd,code,bytes(streams[0]),bytes(streams[1]))

def git(root,*args, allow_failure=False):
    exe=shutil.which('git')
    if not exe: raise Invalid('git executable unavailable')
    # Strip inherited overrides; no hooks, external diff or fsmonitor. Trust installed Git.
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_PAGER='cat',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_ATTR_NOSYSTEM='1',GIT_ALLOW_PROTOCOL='')
    cmd=[exe,'--no-pager','-c','core.fsmonitor=false','-c','core.hooksPath='+os.devnull,'-c','core.quotePath=false','-C',str(root),*args]
    try:
        p=bounded_git(cmd,env)
    except (OSError,subprocess.TimeoutExpired) as e: raise Invalid('Git command unavailable or timed out: '+args[0]) from e
    if p.returncode and not allow_failure: raise Invalid('Git '+args[0]+' failed (exit '+str(p.returncode)+')')
    return p

def decode(raw): return os.fsdecode(raw)

def nul(raw): return [decode(s) for s in raw.split(b'\0') if s]

def path_state(root,rel,mode=None):
    if mode=='160000' or rel.endswith('/'): return 'BOUNDARY','submodule or nested repository'
    if sensitive(rel): return 'EXCLUDED','sensitive path (name heuristic only)'
    try:
        _, st = checked_path(root, rel, allow_sensitive=True)  # already excluded above
        if st is None: return 'NOT_MATERIALIZED','path absent'
        if mode=='120000' or stat.S_ISLNK(st.st_mode): return 'SYMLINK','not followed'
        if not stat.S_ISREG(st.st_mode): return 'BOUNDARY','non-regular path'
        return 'INVENTORIED','content not read'
    except FileNotFoundError: return 'NOT_MATERIALIZED','path absent'
    except Invalid as e: return ('SYMLINK' if 'symlink' in str(e) else 'BOUNDARY'),str(e)
    except OSError: return 'UNREADABLE','metadata inaccessible'

def check_git_layout(marker):
    """Screen common redirections before running Git on a trusted standalone export."""
    def check(name, expected):
        entry = marker / name
        try:
            item = entry.lstat()
        except FileNotFoundError:
            return False
        if expected == 'absent':
            raise Invalid('shared or redirected Git metadata requires isolated materialization')
        if (stat.S_ISLNK(item.st_mode) or
                (hasattr(entry, 'is_junction') and entry.is_junction())):
            raise Invalid('linked Git metadata is outside the supported inspection boundary')
        if expected == 'directory':
            if not stat.S_ISDIR(item.st_mode):
                raise Invalid('invalid Git metadata directory')
        elif not stat.S_ISREG(item.st_mode) or item.st_nlink != 1:
            raise Invalid('expected a private regular Git metadata file')
        return True

    for name in ('commondir', 'gitdir'):
        check(name, 'absent')
    for name in ('HEAD', 'config', 'config.worktree', 'index', 'packed-refs', 'shallow'):
        check(name, 'file')
    check('refs', 'directory')
    if check('info', 'directory'):
        for name in ('exclude', 'attributes', 'grafts', 'sparse-checkout'):
            check('info/' + name, 'file')
    if check('objects', 'directory') and check('objects/info', 'directory'):
        for name in ('alternates', 'http-alternates'):
            check('objects/info/' + name, 'absent')


def inventory(root,limit=MAX_PATHS,force_fs=False):
    if not 1<=limit<=MAX_PATHS: raise Invalid('limit out of range')
    rows={}; issues=[]; exclusions=[]; complete=True; mode='filesystem'; head=None; index_digest=None
    git_marker=root/'.git'
    if not force_fs and (link_boundary(git_marker) or any(git_boundary(p) for p in (root,*root.parents))):
        if link_boundary(git_marker) or not git_marker.is_dir():
            raise Invalid('require an isolated checkout root with a local .git directory')
        check_git_layout(git_marker)
        probe=git(root,'rev-parse','--show-toplevel')
        if Path(decode(probe.stdout.rstrip(b'\r\n'))).resolve()!=root: raise Invalid('supply exact Git checkout root; use --filesystem only for explicit non-Git scope')
        mode='git'; h=git(root,'rev-parse','--verify','HEAD',allow_failure=True)
        if h.returncode==0: head=h.stdout.decode('ascii').strip()
        else: issues.append('HEAD unavailable or unborn; baseline not established')
        index_result=git(root,'ls-files','--stage','-z');idx=index_result.stdout;index_digest=hashlib.sha256(idx).hexdigest()
        if index_result.stderr:complete=False;issues.append('Git tracked-path enumeration emitted diagnostics; review in authorized environment')
        for record in nul(idx):
            header,sep,rel=record.partition('\t')
            if not sep: raise Invalid('malformed Git index output')
            md,oid,stage=header.split(' ')
            if rel in rows:
                rows[rel]['stages'].append(stage); continue
            if len(rows)>=limit: complete=False; break
            status,reason=path_state(root,rel,md)
            rows[rel]={'path':rel,'origin':'tracked','status':status,'reason':reason,'mode':md,'oid':oid,'stages':[stage]}
        if len(rows)<=limit:
            others=git(root,'ls-files','--others','--exclude-standard','-z')
            if others.stderr:complete=False;issues.append('Git untracked-path enumeration emitted diagnostics; inaccessible paths may be omitted')
            for rel in nul(others.stdout):
                if rel in rows: continue
                if len(rows)>=limit: complete=False;break
                status,reason=path_state(root,rel)
                rows[rel]={'path':rel,'origin':'untracked','status':status,'reason':reason}
        exclusions.append({'path':'(Git-ignored paths)','reason':'not enumerated by Git ignore policy; tracked paths never dropped for directory names'})
    else:
        # Classify entries without trying to infer what a link points to.
        # The independent directory cap includes folders pruned from the walk.
        pending = [root]
        directory_count = 0
        while pending:
            base = pending.pop()
            too_many = False
            directories = []
            files = []
            try:
                with os.scandir(base) as entries:
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False):
                            directory_count += 1
                            if directory_count > MAX_PATHS:
                                too_many = True
                                break
                            directories.append(entry.name)
                        else:
                            if len(rows) + len(files) >= MAX_PATHS:
                                too_many = True
                                break
                            files.append(entry.name)
            except OSError:
                complete = False
                issues.append('filesystem walk error: ' + base.relative_to(root).as_posix())
                continue
            if too_many:
                complete = False
                issues.append('filesystem path or directory limit exceeded')
                break
            children = []
            for name in sorted(directories):
                q = base / name
                rel = q.relative_to(root).as_posix()
                try:
                    excluded = (name.casefold() in EXCLUDED_DIRS or sensitive(rel)
                                or link_boundary(q) or git_boundary(q))
                except OSError:
                    complete = False
                    issues.append('filesystem boundary inaccessible: ' + rel)
                    continue
                if excluded:
                    exclusions.append({'path': rel, 'reason': 'metadata/cache/secret heuristic, symlink or nested repository; descendants not enumerated'})
                else:
                    children.append(q)
            pending.extend(reversed(children))
            for name in sorted(files):
                if len(rows) >= limit:
                    complete = False
                    break
                rel = (base / name).relative_to(root).as_posix()
                status, reason = path_state(root, rel)
                rows[rel] = {'path': rel, 'origin': 'filesystem', 'status': status, 'reason': reason}
            if not complete and len(rows) >= limit:
                break
    if any(x['status']=='UNREADABLE' for x in rows.values()): complete=False
    if not complete: issues.append('enumeration incomplete: bound or access failure')
    files=sorted(rows.values(),key=lambda x:x['path'])
    snapshot={'head':head,'index_digest':index_digest,'path_set_digest':hashlib.sha256(json.dumps(files,sort_keys=True,ensure_ascii=True).encode()).hexdigest(),'worktree_content_verified':False}
    return result('inventory',mode=mode,complete=complete,snapshot=snapshot,files=files,counts=dict(collections.Counter(x['status'] for x in files)),exclusions=exclusions,issues=issues,limitations=['Path enumeration only, not proof of content inspection. HEAD/index/path digest does not fingerprint unstaged file contents.','Ignored paths, nested repositories and sensitive content are outside automatic inspection. No Git status or filters intentionally invoked.'])

def manifest_name(name):
    """Apply the same filename rule to overview, discovery and changed endpoints."""
    return name in MANIFESTS or (name.endswith(('.csproj', '.sln')) and
                                 PurePosixPath(name).suffix in {'.csproj', '.sln'})


def directory_counts(rows):
    """Count the path-sorted inventory without reading files or retaining every group."""
    known = 0

    def groups():
        nonlocal known
        root = collections.Counter()
        current = None
        for row in rows:
            if row['status'] != 'INVENTORIED':
                continue
            known += 1
            path = row['path']
            first, sep, _ = path.partition('/')
            if not sep:
                counts = root
            else:
                if first.startswith('.') or len(first) > 64 or not first.isprintable():
                    continue
                if first != current:
                    if current is not None:
                        # The slash matters when directory names have common prefixes.
                        if first + '/' < current + '/':
                            raise Invalid('expected path-sorted inventory')
                        yield current, directory
                    current = first
                    directory = collections.Counter()
                counts = directory
            counts[row['origin']] += 1
            name = path.rsplit('/', 1)[-1]
            if name in GUIDES:
                counts['guides'] += 1
            if manifest_name(name):
                counts['manifests'] += 1
        if current is not None:
            yield current, directory
        if root:
            yield '.', root

    def size(counts):
        return counts['tracked'] + counts['untracked'] + counts['filesystem']

    def rank(group):
        name, counts = group
        return name != '.', -size(counts), name

    keep = heapq.nsmallest(24, groups(), key=rank)
    return {'directories': [dict(directory=name, **counts) for name, counts in keep],
            'other_inventoried': known - sum(size(counts) for _, counts in keep)}


def package_name_token(name):
    # Exclude obvious non-identifiers. This is not full package-manager validation.
    return isinstance(name,str) and bool(name) and name.isprintable() and not any(c.isspace() for c in name)


def dependency_locator(value):
    """Recognize explicit indirection without resolving remote or local targets."""
    spec = value.strip()
    target = spec.removeprefix('workspace:')
    return (not value.isprintable() or target in {'.', '..'}
            or any(c in target for c in (':', '/', '\\', '@'))
            or target.lower().endswith(('.tgz', '.tar.gz', '.tar')))


def workspace_hint(value):
    """Return only short, conventional workspace selectors, never a locator."""
    if len(value) <= 64 and re.fullmatch(r'workspace:(?:[*~^]|[~^]?[0-9]+(?:\.[0-9]+){0,2})?', value):
        return value
    return None


def modules(root,inv):
    groups={}; issues=[]; names={}; deps=[]
    for row in inv['files']:
        rel=row['path']; p=PurePosixPath(rel)
        if row['status']!='INVENTORIED':continue
        if manifest_name(p.name):
            owner=p.parent.as_posix();groups.setdefault(owner,[]).append(rel)
    # package.json evidence only; other languages have candidates, not guessed edges.
    packages={}
    for owner,manifests in sorted(groups.items()):
        for rel in manifests:
            if PurePosixPath(rel).name!='package.json':continue
            try:
                obj=read_json(root,rel)
                if not isinstance(obj,dict):raise Invalid('manifest must be object')
                name=obj.get('name');packages[owner]=(rel,obj)
                if package_name_token(name):
                    names.setdefault(name,[]).append(owner)
                elif 'name' in obj:
                    issues.append({'path':rel,'reason':'invalid package name'})
            except (ValueError,OSError) as e:issues.append({'path':rel,'reason':str(e)})
    for owner,(rel,obj) in packages.items():
        for field in ('dependencies','devDependencies','peerDependencies','optionalDependencies'):
            values=obj.get(field,{})
            if not isinstance(values,dict):issues.append({'path':rel,'reason':'invalid '+field});continue
            for name,value in values.items():
                if not package_name_token(name):
                    issues.append({'path':rel,'reason':'invalid dependency name in '+field})
                    continue
                if not isinstance(value,str) or not value.strip():
                    issues.append({'path':rel,'reason':'invalid package specifier in '+field})
                    continue
                if name in names and value.lstrip().lower().startswith('npm:'):
                    issues.append({'path':rel,'reason':'npm registry alias precludes a local name match in '+field})
                    continue
                if (name in names or value.strip().startswith('workspace:')) and dependency_locator(value):
                    issues.append({'path':rel,'reason':'dependency locator or alias requires separate review in '+field})
                    continue
                if name in names and len(names[name])==1:
                    deps.append({'consumer':owner,'provider':names[name][0],'evidence':rel,'field':field,'dependency':name,'classification':'DECLARED_CANDIDATE','specifier':workspace_hint(value)})
                elif name in names:issues.append({'path':rel,'reason':'ambiguous local package name: '+name})
    return result('modules',snapshot=inv['snapshot'],inventory_complete=inv['complete'],candidates=[{'root':k,'manifests':v,'classification':'CANDIDATE'} for k,v in sorted(groups.items())],edges=deps,issues=issues,limitations=['Manifest candidates need owner confirmation; workspace membership and local resolution are not proved. Only package.json name-matching candidate edges are inferred. Explicit package aliases and path or source locators cannot prove a name match. Only simple workspace selector hints are returned. Names are screened for blank, whitespace and nonprinting text only. Other languages, runtime links and dynamic imports require native graph/source evidence.'])

def yaml_header(s):
    import yaml
    class Loader(yaml.SafeLoader): pass
    def mapping(loader,node):
        loader.flatten_mapping(node);return strict_pairs(loader.construct_pairs(node,deep=True))
    Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    lines=s.splitlines()
    if not lines or lines[0]!='---':raise Invalid('missing YAML frontmatter')
    try:end=lines.index('---',1)
    except ValueError:raise Invalid('unclosed YAML frontmatter')
    raw='\n'.join(lines[1:end])
    if len(raw)>32_768:raise Invalid('frontmatter too large')
    try:
        # Alias/anchor expansion and custom tags are unnecessary for this portable profile.
        if any(isinstance(t,(yaml.tokens.AliasToken,yaml.tokens.AnchorToken,yaml.tokens.TagToken)) for t in yaml.scan(raw)):raise Invalid('aliases, anchors and custom tags not supported in portable profile')
        obj=yaml.load(raw,Loader=Loader)
    except yaml.YAMLError as e:raise Invalid('invalid YAML frontmatter') from e
    if not isinstance(obj,dict):raise Invalid('frontmatter must be mapping')
    return obj,'\n'.join(lines[end+1:])

def validate_skill(root,rel):
    errors=[];warnings=[];name=None
    try:
        text=read(root,rel);meta,body=yaml_header(text);name=meta.get('name')
        if not isinstance(name,str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',name) or len(name)>64 or name!=PurePosixPath(rel).parent.name:errors.append('invalid name or folder mismatch')
        d=meta.get('description')
        if not isinstance(d,str) or not d.strip() or len(d)>1024:errors.append('invalid description (1–1024 characters)')
        for k in ('license','compatibility','allowed-tools'):
            if k in meta and (not isinstance(meta[k],str) or not meta[k].strip()):errors.append(k+' must be nonempty string')
        if isinstance(meta.get('compatibility'),str) and len(meta['compatibility'])>500:errors.append('compatibility exceeds 500 characters')
        if 'metadata' in meta and (not isinstance(meta['metadata'],dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in meta['metadata'].items())):errors.append('metadata must map strings to strings')
        unknown=set(meta)-{'name','description','license','compatibility','metadata','allowed-tools'}
        if unknown:warnings.append('nonportable metadata fields: '+', '.join(map(str,sorted(unknown,key=str))))
        if 'allowed-tools' in meta:warnings.append('allowed-tools is not a sandbox or permission boundary')
        if not body.strip():errors.append('empty instruction body')
        if len(body.splitlines())>500:warnings.append('body exceeds recommended 500 lines')
    except (ValueError,OSError,RecursionError) as e:errors.append(str(e))
    return name,errors,warnings

def markdown_info(text):
    from markdown_it import MarkdownIt
    env={}; tokens=MarkdownIt('commonmark').parse(text,env);links=[];anchors=set();counts=collections.Counter()
    for i,t in enumerate(tokens):
        if t.type=='heading_open' and i+1<len(tokens):
            s=''.join(c.content for c in (tokens[i+1].children or []) if c.type in {'text','code_inline'})
            base=re.sub(r'[^\w\- ]','',s.lower()).replace(' ','-');n=counts[base];counts[base]+=1;anchors.add(base if not n else f'{base}-{n}')
        if t.type=='inline':
            for c in t.children or []:
                if c.type in ('link_open','image'):links.append(c.attrGet('href' if c.type=='link_open' else 'src'))
    # Markdown parsers treat undefined reference-style links as text; conservative candidate warning.
    return [x for x in links if x],anchors

def check_docs(root,inv,explicit=(),all_md=False):
    errors=[];warnings=[];names=collections.defaultdict(list);docs=set(explicit);skills=set();scanned=[]
    tracked={x['path'] for x in inv['files'] if x['origin']=='tracked'}
    for x in inv['files']:
        rel=x['path'];p=PurePosixPath(rel);parts=p.parts
        is_skill=p.name=='SKILL.md' and (any(a in LAYOUTS and i+1<len(parts) and parts[i+1]=='skills' for i,a in enumerate(parts)) or parts[0]=='skills')
        is_guide=p.name in GUIDES or (all_md and p.suffix.lower()=='.md')
        if x['status']!='INVENTORIED':
            if is_skill or is_guide:
                errors.append({'path':rel,'reason':'guidance not inspected: '+x['status']})
            continue
        if is_skill:skills.add(rel);docs.add(rel)
        if is_guide:docs.add(rel)
    for rel in explicit:
        if PurePosixPath(rel).name=='SKILL.md':skills.add(rel)
    for rel in sorted(skills):
        name,err,warn=validate_skill(root,rel)
        errors.extend({'path':rel,'reason':e} for e in err);warnings.extend({'path':rel,'reason':e} for e in warn)
        if isinstance(name,str) and name:names[name].append(rel)
    for n,paths in names.items():
        if len(paths)>1:warnings.append({'path':', '.join(paths),'reason':'duplicate skill name (possible host precedence conflict): '+n})
    cache={}
    for rel in sorted(docs):
        try:
            s=read(root,rel)
            if rel in skills:
                _,s=yaml_header(s)
            links,_=markdown_info(s);scanned.append(rel)
            for url in links:
                try:
                    u=urlsplit(url)
                    if u.scheme or u.netloc: warnings.append({'path':rel,'reason':'external or nonlocal link not checked'});continue
                    raw=unquote(u.path)
                    if raw.startswith('/'):warnings.append({'path':rel,'reason':'root-relative link requires host semantics'});continue
                    import posixpath
                    dest=posixpath.normpath(posixpath.join(posixpath.dirname(rel),raw)) if raw else rel
                    q=root if dest=='.' else safe(root,dest)
                    if not q.exists():errors.append({'path':rel,'reason':'missing local target: '+dest});continue
                    if inv['mode']=='git' and q.is_file() and dest not in tracked:warnings.append({'path':rel,'reason':'target not tracked in checkout: '+dest})
                    if u.fragment:
                        if q.suffix.lower()!='.md':warnings.append({'path':rel,'reason':'non-Markdown anchor not checked: '+dest});continue
                        if dest not in cache:cache[dest]=markdown_info(read(root,dest))[1]
                        if unquote(u.fragment) not in cache[dest]:warnings.append({'path':rel,'reason':'anchor not resolved by approximate GitHub-style slug: '+dest+'#'+unquote(u.fragment)})
                except (ValueError,OSError) as e:errors.append({'path':rel,'reason':str(e)})
        except (ValueError,OSError,RecursionError) as e:errors.append({'path':rel,'reason':str(e)})
    return result('validate-guidance',skills=sorted(skills),scanned=scanned,errors=errors,warnings=warnings,inventory_complete=inv['complete'],limitations=['CommonMark inline and defined reference links; unresolved reference labels, custom HTML/anchors, code-fenced command semantics and remote links are not fully checked.','Static syntax profile, not official skills-ref execution or semantic accuracy. Duplicate names across independent scopes may be intentional.'])

def module_identity(root, name):
    path = root if name == '.' else safe(root, name)
    try:
        entry = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    if not stat.S_ISDIR(entry.st_mode):
        return None
    if not entry.st_ino:
        raise Invalid('module directory identity unavailable')
    return entry.st_dev, entry.st_ino


def folded_path(parts):
    # Find potential spelling conflicts only. A folded name is not a module ID.
    return tuple(unicodedata.normalize('NFD', part.casefold()) for part in parts)


def impact(root,graph,changes):
    if not isinstance(graph,dict) or set(graph)!={'schema_version','modules','edges'} or graph['schema_version']!='1':raise Invalid('invalid graph envelope')
    if not isinstance(graph['modules'],list) or not isinstance(graph['edges'],list):raise Invalid('graph modules/edges must be arrays')
    mods={};edges=[];missing_roots=[]
    live_roots=set(); spellings=set()
    for m in graph['modules']:
        if not isinstance(m,dict) or set(m)!={'id','root'} or not isinstance(m['id'],str) or not m['id'].strip() or m['id'] in mods:raise Invalid('invalid or duplicate module')
        name=m['root']
        identity=module_identity(root,name)
        if identity is None:
            missing_roots.append(name)
        elif identity in live_roots:
            raise Invalid('ambiguous module roots refer to the same directory')
        else:
            live_roots.add(identity)
            spellings.add(folded_path(PurePosixPath(name).parts))
        mods[m['id']]=name
    if len(set(mods.values()))!=len(mods):raise Invalid('ambiguous module roots')
    if not mods:raise Invalid('empty graph')
    for e in graph['edges']:
        if not isinstance(e,dict) or set(e)!={'provider','consumer','evidence'} or e['provider'] not in mods or e['consumer'] not in mods or not isinstance(e['evidence'],str):raise Invalid('invalid edge or missing provenance')
        if not safe(root,e['evidence']).is_file():raise Invalid('edge evidence path absent: '+e['evidence'])
        edges.append(e)
    if not isinstance(changes,list) or not changes:raise Invalid('nonempty explicit changes required; clean tree is not a historical baseline')
    # A project root has zero path components. Probe registered depths only.
    owners={PurePosixPath(name).parts:module_id for module_id,name in mods.items()}
    depths=sorted({len(prefix) for prefix in owners},reverse=True)
    direct=set();unmapped=[];paths=[]
    for c in changes:
        if not isinstance(c,dict) or set(c)-{'status','path','old_path'} or c.get('status') not in {'A','M','D','R','C','T','U','?'} or not isinstance(c.get('path'),str):raise Invalid('invalid change record')
        if c['status'] in {'R','C'} and not c.get('old_path'):raise Invalid('rename/copy requires old_path')
        for p in [c['path']]+([c['old_path']] if 'old_path' in c else []):
            parts=relpath(p).parts
            paths.append(p)
            for depth in depths:
                if depth>len(parts):continue
                prefix=parts[:depth]
                owner=owners.get(prefix)
                if owner is not None:
                    direct.add(owner)
                    break
                # A case or Unicode alias must not fall through to a broader owner.
                # Only probe an existing declared spelling candidate, never a file body.
                if depth and folded_path(prefix) in spellings:
                    if module_identity(root,'/'.join(prefix)) in live_roots:
                        raise Invalid('module path alias in changes; align the spelling with the declared root')
            else:
                unmapped.append(p)
    # Root owner may mask cross-cutting build/config changes; treat as unknown blast radius.
    adj=collections.defaultdict(set)
    for e in edges:adj[e['provider']].add(e['consumer'])
    affected=set(direct);pending=list(direct)
    while pending:
        provider=pending.pop()
        for consumer in adj[provider]-affected:affected.add(consumer);pending.append(consumer)
    cross=[p for p in paths if '/' not in p or manifest_name(PurePosixPath(p).name) or p.startswith(('.github/','infra/','deploy/'))]
    return result('impact',direct=sorted(direct),affected=sorted(affected),unmapped=sorted(set(unmapped)),cross_cutting=sorted(set(cross)),edges=[e for e in edges if e['provider'] in affected],unknown_impact=True,unavailable_module_roots=sorted(missing_roots),limitations=['Declared graph only; check old/new graphs, runtime edges, generated clients and external consumers. Never use this as sole test-selection rule.'])

def coverage(inv,records):
    if not isinstance(records,list):raise Invalid('coverage records must be array')
    rows={r['path']:r for r in inv['files']};seen=set();errors=[];counts=collections.Counter();unreviewed=[]
    for r in records:
        if not isinstance(r,dict) or not {'path','status','reason'}<=set(r) or r['status'] not in DISPOSITIONS or not isinstance(r['reason'],str) or not r['reason'].strip():raise Invalid('invalid coverage record')
        p=r['path']
        if p in seen or p not in rows:errors.append('duplicate or unknown path: '+str(p));continue
        seen.add(p)
        evidence_ref=r.get('evidence')
        original=rows[p]['status']
        claimed=r['status']
        # Preserve the observed disposition when a declaration is rejected.
        if claimed=='INSPECTED' and (original!='INVENTORIED'
                or not isinstance(evidence_ref,str) or not evidence_ref.strip()):
            errors.append('inspection claim lacks eligible path/evidence: '+p)
            counts[original]+=1
        elif (original!='INVENTORIED' and claimed!=original) or (
                original=='INVENTORIED' and claimed in {'SYMLINK','NOT_MATERIALIZED'}):
            errors.append('disposition contradicts inventory: '+p)
            counts[original]+=1
        else:
            counts[claimed]+=1
    for p,r in rows.items():
        if p not in seen:counts[r['status']]+=1;unreviewed.append(p)
    return result('coverage',counts=dict(counts),undispositioned=unreviewed,errors=errors,inventory_complete=inv['complete'],limitations=['Self-reported inspection, not independent proof. Revalidate against current content before using cached evidence.'])

def evidence(root,records):
    errors=[];seen=set()
    if not isinstance(records,list):raise Invalid('evidence must be array')
    for r in records:
        if not isinstance(r,dict) or not {'id','claim','classification','locators','snapshot'}<=set(r):raise Invalid('invalid evidence record')
        i=r['id']
        if not isinstance(i,str) or not i.strip() or i in seen:raise Invalid('duplicate or invalid evidence ID')
        seen.add(i);c=r['classification'];loc=r['locators']
        if c not in CLASSES or not isinstance(r['claim'],str) or not r['claim'].strip() or not isinstance(loc,list) or not isinstance(r['snapshot'],str) or not r['snapshot'].strip():raise Invalid('invalid classification/claim/locators/snapshot')
        if c in {'SOURCE_VERIFIED','TEST_VERIFIED','RUNTIME_VERIFIED','DOCUMENTED_ONLY','DECLARED'} and not loc:errors.append(i+': missing locator')
        for l in loc:
            if not isinstance(l,dict) or not isinstance(l.get('path'),str):raise Invalid('invalid locator')
            if 'symbol' in l and (not isinstance(l['symbol'],str) or not l['symbol'].strip()):
                raise Invalid('invalid locator symbol')
            try:
                if not safe(root,l['path']).is_file():errors.append(i+': missing locator '+l['path'])
            except Invalid as e:errors.append(i+': '+str(e))
        if c in {'TEST_VERIFIED','RUNTIME_VERIFIED'} and not all(isinstance(r.get(k),str) and r[k].strip() for k in ('environment','observation')):errors.append(i+': execution evidence missing')
    return result('evidence',records=len(records),errors=errors,limitations=['Checks record shape and path existence; does not independently verify truth, line numbers, test logs or runtime claims.'])

def command_check(root,records):
    if not isinstance(records,list):raise Invalid('command refs must be array')
    rows=[]
    for r in records:
        if not isinstance(r,dict) or not {'manifest','kind','name'}<=set(r) or not isinstance(r['name'],str):raise Invalid('invalid command reference')
        if r['kind']!='npm-script':rows.append({'reference':r,'status':'UNCHECKED','reason':'only npm-script declarations supported'});continue
        try:
            obj=read_json(root,r['manifest']);scripts=obj.get('scripts',{})
            if not isinstance(scripts,dict):raise Invalid('invalid scripts mapping')
            rows.append({'reference':r,'status':'DECLARED' if isinstance(scripts.get(r['name']),str) and scripts[r['name']].strip() else 'MISSING'})
        except (ValueError,OSError,AttributeError) as e:rows.append({'reference':r,'status':'UNCHECKED','reason':str(e)})
    return result('commands',checks=rows,limitations=['No commands are executed; declaration presence only, not working-directory, prerequisites or behavior proof.'])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('inventory','modules','validate-guidance','impact','coverage','evidence','commands','context'):
        a=sub.add_parser(cmd);a.add_argument('root');a.add_argument('--filesystem',action='store_true');a.add_argument('--limit',type=int,default=MAX_PATHS)
        if cmd=='inventory':
            a.add_argument('--summary',action='store_true',help='omit file list explicitly, retain counts and exclusions')
            a.add_argument('--by-directory',action='store_true',help='summary with counts for up to 24 top-level groups, including directory names')
        if cmd in ('validate-guidance','context'):a.add_argument('--doc',action='append',default=[]);a.add_argument('--all-markdown',action='store_true')
        if cmd=='impact':a.add_argument('--graph',required=True);a.add_argument('--changes',required=True)
        if cmd in ('coverage','evidence','commands'):a.add_argument('--records',required=True)
        if cmd=='context':a.add_argument('--baseline',required=True,help='relative JSON file with tracked docs content digests; explicitly prepared by operator')
    args=p.parse_args(argv)
    try:
        root=rootpath(args.root);cmd=args.cmd;code=0
        if cmd in ('inventory','modules','validate-guidance','coverage','context'):
            inv=inventory(root,args.limit,args.filesystem)
            if not inv['complete']:code=2
        if cmd=='inventory':
            out=inv
            if args.by_directory:
                out['by_directory'] = directory_counts(inv['files'])
            if args.summary or args.by_directory:
                out['file_records_omitted']=len(out.pop('files'))
                out['limitations'].append('Summary mode omits individual path records. Omit both --summary and --by-directory for the inventory ledger.')
        elif cmd=='modules':out=modules(root,inv);code=max(code,2 if out['issues'] else 0)
        elif cmd in ('validate-guidance','context'):
            out=check_docs(root,inv,args.doc,args.all_markdown);code=max(code,1 if out['errors'] else 0)
            if cmd=='context':
                base=contract_input(root,args.baseline,'context-baseline')
                if not isinstance(base,dict) or not base:raise Invalid('baseline must map relative path to SHA256')
                changed=[]
                for rel,digest in base.items():
                    if not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):raise Invalid('bad baseline digest')
                    try:current=hashlib.sha256(read(root,rel).encode('utf-8')).hexdigest()
                    except (ValueError,OSError):current=None
                    if current!=digest:changed.append(rel)
                out['kind']='context';out['changed_or_unavailable']=changed;out['limitations'].append('Digest of normalized UTF-8 text; not semantic drift detection or proof of completeness.');code=max(code,1 if changed else 0)
        elif cmd=='impact':out=impact(root,contract_input(root,args.graph,'graph'),contract_input(root,args.changes,'changes'))
        elif cmd=='coverage':out=coverage(inv,contract_input(root,args.records,'coverage'));code=max(code,1 if out['errors'] else 0)
        elif cmd=='evidence':out=evidence(root,contract_input(root,args.records,'evidence'));code=1 if out['errors'] else 0
        elif cmd=='commands':out=command_check(root,contract_input(root,args.records,'commands'));code=2 if any(r['status']=='UNCHECKED' for r in out['checks']) else 1 if any(r['status']=='MISSING' for r in out['checks']) else 0
        print(json.dumps(out,ensure_ascii=True,indent=2));return code
    except (ValueError,OSError,TypeError,KeyError,AttributeError,ImportError,RecursionError) as e:
        print(json.dumps(result('error',error=str(e)),ensure_ascii=True));return 2

if __name__=='__main__':sys.exit(main())
