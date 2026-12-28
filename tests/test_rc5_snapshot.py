"""Snapshot consistency and lookup ordering in isolated trees."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import agentkit as a


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.tree = self.base / 'tree'
        self.tree.mkdir()
        (self.tree / 'module.py').write_text('answer = 5\n', encoding='utf-8')
        self.inv = a.inventory(self.tree, force_fs=True)

    def report(self, status, evidence=None):
        row = dict(path='module.py', status=status, reason='test record')
        if evidence is not None:
            row['evidence'] = evidence
        return a.coverage(self.inv, [row])

    def test_materialized_plain_file_cannot_be_a_link_or_absent(self):
        for status in ('SYMLINK', 'NOT_MATERIALIZED'):
            with self.subTest(status=status):
                report = self.report(status)
                self.assertTrue(report['errors'])
                self.assertEqual(report['counts'], {'INVENTORIED': 1})

    def test_rejected_inspections_do_not_inflate_counts(self):
        self.assertEqual(self.report('INSPECTED')['counts'], {'INVENTORIED': 1})
        for original in ('BOUNDARY', 'EXCLUDED', 'SYMLINK', 'NOT_MATERIALIZED', 'UNREADABLE'):
            with self.subTest(status=original):
                self.inv['files'][0]['status'] = original
                report = self.report('INSPECTED', 'module.py:1')
                self.assertTrue(report['errors'])
                self.assertEqual(report['counts'], {original: 1})

    def test_legitimate_followup_dispositions(self):
        for status in ('INVENTORIED', 'NOT_INSPECTED', 'UNREADABLE', 'EXCLUDED', 'BOUNDARY', 'INSPECTED'):
            with self.subTest(status=status):
                report = self.report(status, 'module.py:1')
                self.assertFalse(report['errors'])
                self.assertEqual(report['counts'], {status: 1})
                self.assertFalse(report['undispositioned'])

    def test_unchanged_nonregular_disposition(self):
        for original in ('BOUNDARY', 'SYMLINK', 'NOT_MATERIALIZED', 'EXCLUDED', 'UNREADABLE'):
            with self.subTest(status=original):
                self.inv['files'][0]['status'] = original
                self.assertEqual(self.report(original)['counts'], {original: 1})
                self.assertFalse(self.report(original)['errors'])

    def test_check_parent_before_descendant(self):
        pointer = self.base / 'via'
        queried = []
        real = a.link_boundary

        def inspect(path):
            queried.append(path)
            return path == pointer or real(path)

        with patch.object(a, 'link_boundary', side_effect=inspect):
            with self.assertRaises(a.Invalid):
                a.rootpath(pointer / 'child' / 'inner')
        self.assertIn(pointer, queried)
        self.assertFalse(any(pointer in p.parents for p in queried))

    def test_marker_link_checked_before_existence(self):
        marker = self.tree / '.git'
        calls = []
        exists = Path.exists
        real = a.link_boundary

        def watch(path):
            calls.append(path)
            return exists(path)

        def linked(path):
            return path == marker or real(path)

        with patch.object(a, 'link_boundary', side_effect=linked), patch.object(Path, 'exists', watch):
            with self.assertRaises(a.Invalid):
                a.inventory(self.tree)
        self.assertNotIn(marker, calls)

    def test_real_link_is_refused_and_plain_path_accepted(self):
        pointer = self.base / 'via'
        try:
            pointer.symlink_to(self.tree, target_is_directory=True)
        except (NotImplementedError, OSError) as error:
            self.skipTest(str(error))
        with self.assertRaises(a.Invalid):
            a.rootpath(pointer)
        with self.assertRaises(a.Invalid):
            a.rootpath(pointer / 'missing')
        self.assertEqual(a.rootpath(self.tree), self.tree)
