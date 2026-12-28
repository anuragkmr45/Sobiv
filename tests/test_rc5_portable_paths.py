"""Static Windows name exclusions. POSIX-only names must remain visible in inventory."""
from pathlib import Path
import os
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import agentkit


class PortablePaths(unittest.TestCase):
    def test_reserved_characters(self):
        for ch in '<>:"|?*' + ''.join(chr(n) for n in range(32)):
            with self.subTest(ch=ch), self.assertRaises(agentkit.Invalid):
                agentkit.relpath('dir/n' + ch + 'tail.txt')

    def test_reserved_device_stem_before_extension(self):
        for name in ('con .ini', 'Nul  .log', 'lPt² .txt', 'PRN .txt', 'Com3 .rst'):
            with self.subTest(name=name), self.assertRaises(agentkit.Invalid):
                agentkit.relpath('source/' + name + '/part')

    def test_keep_portable_similar_names(self):
        for name in ('Conifer', 'COM10.txt', 'aux_.ini', 'nul-info', '名称', 'safe .txt'):
            self.assertEqual(agentkit.relpath('lib/' + name).parts, ('lib', name))

    @unittest.skipIf(os.name == 'nt', 'Windows cannot materialize the POSIX controls')
    def test_posix_inventory_preserves_names_at_boundary(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        names = ('part|part.md', 'NUL .txt', 'tab\tname', 'has?.md')
        for name in names:
            (root/name).write_text('synthetic')
            with self.subTest(name=name), self.assertRaises(agentkit.Invalid):
                agentkit.read(root, name)
        rows = agentkit.inventory(root, force_fs=True)['files']
        self.assertEqual({r['path']: r['status'] for r in rows}, dict.fromkeys(names, 'BOUNDARY'))

    def test_device_variants_inside_longer_paths(self):
        stems = ['NUL', 'CON', 'PRN', 'AuX', 'CONIN$', 'conout$']
        stems += [prefix + n for n in '123456789¹²³' for prefix in ('CoM', 'LPT')]
        for name in stems:
            for suffix in ('', '.csv', '  .log', '.archive.tar'):
                with self.subTest(name=name, suffix=suffix):
                    path = 'work/' + name + suffix + '/row'
                    with self.assertRaises(agentkit.Invalid):
                        agentkit.relpath(path)
                    good = 'work/' + name + '-device' + suffix + '/row'
                    self.assertEqual(str(agentkit.relpath(good)), good)

    def test_embedded_ascii_printable_policy(self):
        for i in range(32, 127):
            token = chr(i)
            if token == '/':
                continue
            with self.subTest(token=token):
                item = 'lib/unit' + token + 'file.md'
                if token in '<>:"|?*\\':
                    with self.assertRaises(agentkit.Invalid):
                        agentkit.relpath(item)
                else:
                    self.assertEqual(str(agentkit.relpath(item)), item)
