"""Boundary and resource controls for explicit filesystem mode."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import agentkit as kit


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / 'src'
        self.root.mkdir()

    def inventory(self, **kwargs):
        return kit.inventory(self.root, force_fs=True, **kwargs)

    def test_prune_sensitive_folder_before_searching_for_metadata(self):
        hidden = self.root / '.env-empty'
        hidden.mkdir()
        ordinary = self.root / 'active'
        ordinary.mkdir()
        with patch.object(kit, 'git_boundary', wraps=kit.git_boundary) as lookup:
            result = self.inventory()
        observed = [call.args[0] for call in lookup.call_args_list]
        self.assertTrue(result['complete'])
        self.assertIn(ordinary, observed)
        self.assertNotIn(hidden, observed)
        self.assertEqual([x['path'] for x in result['exclusions']], [hidden.name])

    def test_link_disposition_does_not_depend_on_target_kind(self):
        target = self.base / 'other'
        target.mkdir()
        (target / 'inert.txt').write_text('not in the inventory')
        try:
            (self.root / 'pointer').symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest(str(error))
        directory = self.inventory()
        target.rename(self.base / 'moved')
        dangling = self.inventory()
        self.assertEqual(directory, dangling)
        self.assertEqual(directory['counts'], {'SYMLINK': 1})
        self.assertEqual(directory['files'][0]['path'], 'pointer')

    def test_excluded_folders_cannot_grow_without_bound(self):
        for i in range(5):
            (self.root / ('.env-empty-' + str(i))).mkdir()
        with patch.object(kit, 'MAX_PATHS', 4):
            result = self.inventory(limit=4)
        self.assertFalse(result['complete'])
        self.assertLessEqual(len(result['exclusions']), 4)
        self.assertTrue(any('limit' in s for s in result['issues']))

    def test_whole_walk_directory_limit_and_cli_status(self):
        for name in ('a', 'b', 'a/m', 'b/n'):
            (self.root / name).mkdir()
        with patch.object(kit, 'MAX_PATHS', 3):
            self.assertFalse(self.inventory(limit=3)['complete'])
            with patch('builtins.print') as out:
                rc = kit.main(['inventory', str(self.root), '--filesystem', '--limit', '3'])
            self.assertEqual(rc, 2)
            self.assertIn('"complete": false', out.call_args.args[0])

    def test_exact_file_limit_and_deterministic_partial_result(self):
        for name in ('b', 'c', 'a'):
            (self.root / name).write_text('inert')
        self.assertTrue(self.inventory(limit=3)['complete'])
        fewer = self.inventory(limit=2)
        self.assertFalse(fewer['complete'])
        self.assertEqual([r['path'] for r in fewer['files']], ['a', 'b'])

    def test_directory_read_failure_visible_even_with_other_results(self):
        (self.root / 'open').write_text('inert')
        private = self.root / 'denied'
        private.mkdir()
        scan = kit.os.scandir
        def limited(path):
            if Path(path) == private:
                raise PermissionError(13, 'synthetic refusal', str(path))
            return scan(path)
        with patch.object(kit.os, 'scandir', limited):
            result = self.inventory()
        self.assertFalse(result['complete'])
        self.assertEqual(result['counts'], {'INVENTORIED': 1})
        self.assertTrue(any('denied' in message for message in result['issues']))


class IsolatedGitLayout(unittest.TestCase):
    """Do not open referenced data or dispatch Git on these synthetic layouts."""

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def metadata(self, name):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.base)))
        entry = folder / '.git' / name
        entry.parent.mkdir(parents=True)
        return folder, entry

    def denied(self, root):
        with patch.object(kit, 'git', side_effect=AssertionError('unexpected Git dispatch')):
            with self.assertRaises(kit.Invalid):
                kit.inventory(root)

    def test_indirect_administration_markers_stop_before_git(self):
        for name in ('commondir', 'gitdir', 'objects/info/alternates', 'objects/info/http-alternates'):
            with self.subTest(name=name):
                src, entry = self.metadata(name)
                entry.write_text('inert marker\n')
                self.denied(src)

    def test_nested_git_links_rejected_even_when_destination_is_missing(self):
        for name in ('info/exclude', 'info/attributes', 'info/grafts',
                     'info/sparse-checkout', 'shallow', 'objects/info', 'info', 'HEAD'):
            with self.subTest(name=name):
                src, entry = self.metadata(name)
                try:
                    entry.symlink_to(self.base / 'absent', target_is_directory=name.endswith('info'))
                except (NotImplementedError, OSError) as error:
                    self.skipTest(str(error))
                self.denied(src)

    def test_mismatched_file_and_directory_kinds(self):
        for name in ('index', 'config', 'objects', 'refs'):
            with self.subTest(name=name):
                src, entry = self.metadata(name)
                if name in ('index', 'config'):
                    entry.mkdir()
                else:
                    entry.touch()
                self.denied(src)

    def test_multilink_metadata_refused(self):
        src, entry = self.metadata('info/exclude')
        marker = self.base / 'marker'
        marker.touch()
        try:
            entry.hardlink_to(marker)
        except (NotImplementedError, OSError) as error:
            self.skipTest(str(error))
        self.denied(src)

    def test_filesystem_only_mode_prunes_metadata(self):
        src, entry = self.metadata('commondir')
        entry.touch()
        (src / 'src.py').touch()
        with patch.object(kit, 'git', side_effect=AssertionError('unexpected Git dispatch')):
            inv = kit.inventory(src, force_fs=True)
        self.assertTrue(inv['complete'])
        self.assertEqual([r['path'] for r in inv['files']], ['src.py'])
        self.assertEqual([r['path'] for r in inv['exclusions']], ['.git'])


class MetadataDenial(unittest.TestCase):
    """A missing path and a refused lookup have distinct meanings."""

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.nested = self.root / 'component'
        self.nested.mkdir()
        self.target = self.nested / 'sample.txt'
        self.target.write_text('synthetic')
        self.rel = self.target.relative_to(self.root).as_posix()

    def deny(self, path):
        def checked(original):
            def inspect(value, *args, **kwargs):
                if isinstance(value, (str, Path)) and Path(value) == path:
                    raise PermissionError(13, 'metadata unavailable', str(path))
                return original(value, *args, **kwargs)
            return inspect
        for name in ('stat', 'lstat'):
            self.enterContext(patch.object(kit.os, name, checked(getattr(kit.os, name))))

    def test_deny_unknown_nested_marker_before_descending(self):
        marker = self.nested / '.git'
        marker.touch()
        self.deny(marker)
        scan = kit.os.scandir
        def guarded(folder):
            self.assertNotEqual(Path(folder), self.nested)
            return scan(folder)
        with patch.object(kit.os, 'scandir', guarded):
            result = kit.inventory(self.root, force_fs=True)
        self.assertFalse(result['complete'])
        self.assertTrue(any('component' in line for line in result['issues']))
        self.assertEqual(result['files'], [])

    def test_path_state_and_reads_stop_before_unknown_marker(self):
        marker = self.nested / '.git'
        marker.touch()
        self.deny(marker)
        self.assertEqual(kit.path_state(self.root, self.rel)[0], 'UNREADABLE')
        with patch.object(kit.os, 'open', side_effect=AssertionError('unexpected open')):
            with self.assertRaises((kit.Invalid, PermissionError)):
                kit.read(self.root, self.rel)

    def test_inventory_does_not_fall_back_on_denied_checkout_marker(self):
        self.deny(self.root / '.git')
        with patch.object(kit, 'git', side_effect=AssertionError('unexpected Git dispatch')):
            with self.assertRaises((kit.Invalid, PermissionError)):
                kit.inventory(self.root)

    def test_refused_ancestor_cannot_be_treated_as_a_nonlink(self):
        self.deny(self.nested)
        self.assertEqual(kit.path_state(self.root, self.rel)[0], 'UNREADABLE')
        with self.assertRaises((kit.Invalid, PermissionError)):
            kit.safe(self.root, self.rel)

    def test_missing_remains_distinct_and_no_metadata_cache_between_files(self):
        self.assertEqual(kit.path_state(self.root, 'component/absent')[0], 'NOT_MATERIALIZED')
        self.assertEqual(kit.read(self.root, self.rel), 'synthetic')
        (self.nested / '.git').touch()
        self.assertEqual(kit.path_state(self.root, self.rel)[0], 'BOUNDARY')
        with self.assertRaises(kit.Invalid):
            kit.read(self.root, self.rel)

    def test_read_rejects_an_opened_file_with_another_identity(self):
        other = self.nested / 'different.txt'
        other.write_text('other synthetic file')
        original = kit.os.open
        def replace(path, flags, *args, **kwargs):
            return original(other if path == self.target else path, flags, *args, **kwargs)
        with patch.object(kit.os, 'open', replace):
            with self.assertRaises(kit.Invalid):
                kit.read(self.root, self.rel)
