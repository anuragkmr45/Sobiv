"""Check distribution boundaries with a minimal copy, never the caller's working tree."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import package


class Packaging(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.kit = self.temp / 'source'
        shutil.copytree(ROOT / 'skills', self.kit / 'skills')
        (self.kit / 'governance').mkdir()
        for name in ('LICENSE', 'VERSION', 'governance/registry.json'):
            shutil.copyfile(ROOT / name, self.kit / name)
        self.list = self.kit / package.ALLOWLIST
        self.list.touch()
        self.allow()

    def allow(self):
        names = sorted(p.relative_to(self.kit).as_posix() for p in self.kit.rglob('*') if p.is_file())
        self.list.write_text('\n'.join(names) + '\n')

    def test_byte_reproducibility_and_portable_parity(self):
        full, thin = package.build(self.kit, self.temp / 'one')
        second = package.build(self.kit, self.temp / 'two')
        for a, b in zip((full, thin), second, strict=True):
            self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(full) as complete, zipfile.ZipFile(thin) as portable:
            self.assertEqual(len(portable.namelist()), 13)
            self.assertEqual(portable.read(thin.stem + '/LICENSE'), (ROOT / 'LICENSE').read_bytes())
            for name in portable.namelist():
                rel = name.split('/', 1)[1]
                if rel != 'SHA256SUMS':
                    self.assertTrue(rel == 'LICENSE' or rel.startswith('skills/'))
                    self.assertEqual(complete.read(full.stem + '/' + rel), portable.read(name))
            self.assertEqual(sum(p.endswith('/SKILL.md') for p in complete.namelist()), 7)
        with self.assertRaises(FileExistsError):
            package.build(self.kit, self.temp / 'one')

    def test_reviewed_notice_required_even_if_allowlist_changes(self):
        notice = self.kit / 'LICENSE'
        notice.write_text('unexpected replacement')
        with self.assertRaisesRegex(ValueError, 'LICENSE'):
            package.inspect(self.kit)
        notice.unlink()
        self.allow()
        with self.assertRaisesRegex(ValueError, 'LICENSE'):
            package.inspect(self.kit)

    def test_unlisted_hidden_and_missing_files(self):
        extra = self.kit / '.local'
        extra.write_text('private')
        with self.assertRaises(ValueError):
            package.inspect(self.kit)
        extra.unlink()
        (self.kit / 'VERSION').unlink()
        with self.assertRaises(ValueError):
            package.inspect(self.kit)

    def test_nested_discovery_and_aliases_fail_even_if_listed(self):
        extra = self.kit / 'examples/.agents/skills/demo/Skill.md'
        extra.parent.mkdir(parents=True)
        extra.write_text('unexpected')
        self.allow()
        with self.assertRaises(ValueError):
            package.inspect(self.kit)
        extra.unlink()
        extra.symlink_to(self.kit / 'VERSION')
        with self.assertRaises(ValueError):
            package.inspect(self.kit)

    def test_duplicate_rows_and_stale_manifest(self):
        self.list.write_text(self.list.read_text() + 'VERSION\n')
        with self.assertRaises(ValueError):
            package.inspect(self.kit)
        self.allow()
        (self.kit / 'SHA256SUMS').write_text('unverified')
        with self.assertRaises(ValueError):
            package.inspect(self.kit)

    def test_output_inside_source_is_forbidden(self):
        with self.assertRaises(ValueError):
            package.build(self.kit, self.kit / 'build')
        self.assertFalse((self.kit / 'build').exists())
