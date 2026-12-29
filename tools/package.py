"""Build Sobiv complete and skills-only ZIPs from a reviewed source allowlist.

Use a clean, idle checkout. No network, signing, Git mutation or publication.
"""
import argparse
import hashlib
from pathlib import Path
import stat
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentkit as kit
from install import catalog, checked_files
from release_preflight import ROOT

ALLOWLIST = 'governance/source-files.txt'
LICENSE_SHA256 = '084ef968aadb08f08b80c7b9fc2248150033ec90a13edc6ce4e088f407aecf4a'


def sums(members):
    return ''.join(f'{hashlib.sha256(data).hexdigest()}  ./{name}\n'
                   for name, data in sorted(members.items())).encode('utf-8')


def files_under(root, folder, directories):
    for path in folder.iterdir():
        entry = path.lstat()
        if kit.linked_entry(path, entry):
            raise ValueError('linked entry in source tree')
        if path == root / '.git' and stat.S_ISDIR(entry.st_mode):
            continue
        if stat.S_ISDIR(entry.st_mode):
            if path not in directories:
                raise ValueError('unexpected directory. Use a clean checkout')
            yield from files_under(root, path, directories)
        elif stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1:
            yield path.relative_to(root).as_posix()
        else:
            raise ValueError('unexpected file type or hard link')


def inspect(root):
    allowed = kit.read(root, ALLOWLIST).splitlines()
    if (not allowed or allowed != sorted(set(allowed)) or ALLOWLIST not in allowed
            or len({name.casefold() for name in allowed}) != len(allowed)
            or any(not name.isascii() or name != name.strip() for name in allowed)):
        raise ValueError('expected sorted, unique portable source paths')
    directories = {root / d for name in allowed for d in kit.relpath(name).parents}
    found = set(files_under(root, root, directories))
    if found - {'SHA256SUMS'} != set(allowed):
        raise ValueError('source differs from allowlist. Inspect missing, ignored and untracked files')
    files = {p: kit.read_bytes(root, p) for p in allowed}
    if 'SHA256SUMS' in found and kit.read_bytes(root, 'SHA256SUMS') != sums(files):
        raise ValueError('source differs from supplied manifest')
    if hashlib.sha256(files.get('LICENSE', b'')).hexdigest() != LICENSE_SHA256:
        raise ValueError('missing or changed LICENSE')
    index = catalog(root)
    portable = {'LICENSE': files['LICENSE']}
    for skill, hashes in index.items():
        for rel, data in checked_files(root / 'skills', skill, hashes).items():
            portable[f'skills/{skill}/{rel}'] = data
    if any(files.get(p) != data for p, data in portable.items()):
        raise ValueError('skill bytes differ from source selection')
    discovered = {p for p in files if Path(p).name.casefold() == 'skill.md'}
    if discovered != {f'skills/{n}/SKILL.md' for n in index}:
        raise ValueError('additional or missing discoverable skills')
    return files, portable


def archive(folder, name, files):
    path = folder / (name + '.zip')
    entries = {name + '/' + k: v for k, v in {**files, 'SHA256SUMS': sums(files)}.items()}
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_STORED) as output:
        for key, data in sorted(entries.items()):
            info = zipfile.ZipInfo(key, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            output.writestr(info, data)
    with zipfile.ZipFile(path) as result:
        if result.namelist() != sorted(entries) or any(result.read(k) != v for k, v in entries.items()):
            raise ValueError('archive contents differ from source')
    return path


def build(root, destination):
    root = kit.rootpath(root)
    parent = kit.rootpath(destination.parent)
    if parent.is_relative_to(root) or not destination.name or destination.name in ('.', '..'):
        raise ValueError('use a new directory outside the source tree')
    full, portable = inspect(root)
    destination = parent / destination.name
    destination.mkdir(mode=0o700)
    name = 'Sobiv-v' + kit.VERSION
    archives = [archive(destination, name, full),
                archive(destination, name + '-skills-only', portable)]
    with (destination / 'SHA256SUMS').open('xb') as output:
        output.write(sums({p.name: p.read_bytes() for p in archives}))
    return archives


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('destination', type=Path, help='new output directory outside the checkout')
    args = cli.parse_args()
    try:
        for path in build(ROOT, args.destination):
            print(path.name)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        print(f'Sobiv packaging stopped. {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
