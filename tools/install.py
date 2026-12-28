"""Install or check Sobiv skills in a trusted, idle, disposable project.

Never merge, replace or delete an installed directory. No agent or network access.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentkit as kit
from release_preflight import NAMES, ROOT, exact_directory

# Pin the reviewed file list so staging does not need a YAML parser or an installer.
REGISTRY = 'cb9fdfdd19a80f0d62a7fc92dc989c2b8ee08c1b2db4c574c49a0e9340a83466'


def catalog(root):
    data = kit.read_bytes(root, 'governance/registry.json')
    if sha256(data).hexdigest() != REGISTRY:
        raise ValueError('unexpected registry digest')
    release = kit.loads(data)
    if release['release'] != kit.VERSION or kit.read(root, 'VERSION').strip() != kit.VERSION:
        raise ValueError('inconsistent Sobiv version')
    files = {s['id']: s['file_sha256'] for s in release['skills']}
    if set(files) != set(NAMES) or not exact_directory(kit.safe(root, 'skills'), set(files)):
        raise ValueError('unexpected source catalog')
    return files


def checked_files(parent, name, hashes):
    """The portable profile permits one optional asset or reference directory."""
    folder = kit.safe(parent, name)
    expected = {p.split('/')[0] for p in hashes}
    if not exact_directory(folder, expected):
        raise ValueError(f'{name} has missing, linked or unexpected files')
    result = {}
    for rel, digest in hashes.items():
        path = Path(rel)
        if len(path.parts) > 1 and not exact_directory(kit.safe(folder, str(path.parent)), {path.name}):
            raise ValueError(f'{name} resource list differs')
        data = kit.read_bytes(folder, rel)
        if sha256(data).hexdigest() != digest or (folder / rel).lstat().st_mode & 0o111:
            raise ValueError(f'{name}/{rel} content or executable mode differs')
        result[rel] = data
    return result


def child(parent, name, *, create):
    path, entry = kit.checked_path(parent, name)
    aliases = [p.name for p in parent.iterdir() if p.name.casefold() == name.casefold()]
    if not aliases and entry is None and create:
        path.mkdir(mode=0o700)
    elif aliases != [name] or entry is None or not stat.S_ISDIR(entry.st_mode):
        raise ValueError(f'missing, conflicting or misnamed directory {name}')
    return path


def stage(project, names, *, check=False):
    root = kit.rootpath(ROOT)
    project = kit.rootpath(project)
    if (project in (Path.home().resolve(), Path(project.anchor))
            or root.is_relative_to(project) or project.is_relative_to(root)
            or any(part.casefold() in {'.git', '.codex', '.agents'} for part in project.parts)):
        raise ValueError('choose a separate project outside the kit, home root and agent settings')
    files = catalog(root)
    if not names or len(set(names)) != len(names) or not set(names) <= files.keys():
        raise ValueError('invalid skill selection')
    payload = {n: checked_files(root / 'skills', n, files[n]) for n in names}
    agents = child(project, '.agents', create=not check)
    dest = child(agents, 'skills', create=not check)
    if not check:
        occupied = {p.name.casefold() for p in dest.iterdir()}
        for name in names:
            if name in occupied or kit.checked_path(dest, name)[1] is not None:
                raise ValueError(f'{name} already exists or conflicts. No merge or overwrite')
        for name, members in payload.items():
            folder = dest / name
            folder.mkdir(mode=0o700)
            for rel, data in members.items():
                path = folder / rel
                if path.parent != folder:
                    path.parent.mkdir(mode=0o700)
                with path.open('xb') as handle:
                    handle.write(data)
    for name in names:
        child(dest, name, create=False)
        checked_files(dest, name, files[name])
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path, help='existing physical project root')
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--all', action='store_true', help='select all seven default skills')
    choice.add_argument('--skill', choices=NAMES, help='select one complete skill folder')
    parser.add_argument('--check', action='store_true', help='compare selected files without writing')
    args = parser.parse_args()
    names = NAMES if args.all else (args.skill,)
    try:
        os.umask(0o077)
        stage(args.project, names, check=args.check)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Sobiv stopped. {exc}. Keep the client disabled and inspect any partial copy.', file=sys.stderr)
        return 1
    print(f'Sobiv {kit.VERSION} verified {len(names)} selected folder(s) under .agents/skills')
    return 0


if __name__ == '__main__':
    sys.exit(main())
