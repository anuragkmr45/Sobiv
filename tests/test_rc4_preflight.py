"""No follow-up scan or external validation on an unsafe or incomplete release."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'tools'))
import release_preflight as release


class Admission(unittest.TestCase):
    def setUp(self):
        self.box = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.kit = self.box / 'kit'
        self.kit.mkdir()
        shutil.copyfile(SOURCE / 'VERSION', self.kit / 'VERSION')
        shutil.copytree(SOURCE / 'governance', self.kit / 'governance')
        self.enterContext(patch.object(release, 'ROOT', self.kit))

    def assert_skipped(self, report):
        self.assertTrue(report['local_profile']['errors'])
        self.assertFalse(report['local_profile']['inventory_complete'])
        self.assertEqual(report['local_profile']['scanned'], [])
        self.assertEqual(report['official_reference_validator']['status'], 'NOT_RUN')
        self.assertEqual(report['official_reference_validator']['results'], [])

    def test_linked_skill_root_stops_before_second_walk(self):
        other = self.box / 'other'
        shutil.copytree(SOURCE / 'skills', other)
        (self.kit / 'skills').symlink_to(other, target_is_directory=True)
        with patch.object(release.a, 'inventory', wraps=release.a.inventory) as walk:
            result = release.preflight()
        self.assertTrue(result['registry_errors'])
        self.assertEqual(walk.call_count, 0)
        self.assert_skipped(result)

    def test_changed_contents_stop_before_profile_scan(self):
        shutil.copytree(SOURCE / 'skills', self.kit / 'skills')
        member = self.kit / 'skills' / 'trace-flow' / 'SKILL.md'
        member.write_bytes(member.read_bytes() + b'\n')
        with patch.object(release.a, 'check_docs', wraps=release.a.check_docs) as check:
            result = release.preflight()
        self.assertTrue(result['registry_errors'])
        self.assertEqual(check.call_count, 0)
        self.assert_skipped(result)

    def test_incomplete_inventory_withholds_external_validation(self):
        shutil.copytree(SOURCE / 'skills', self.kit / 'skills')
        limited = release.a.inventory(self.kit / 'skills', limit=1, force_fs=True)
        self.assertFalse(limited['complete'])
        forbidden = self.box / 'unused'
        forbidden.touch()
        release.platform.platform()
        with patch.object(release.a, 'inventory', return_value=limited), \
                patch.object(release.subprocess, 'run', side_effect=PermissionError('test guard')) as external:
            result = release.preflight(str(forbidden))
        self.assertEqual(result['registry_errors'], [])
        self.assertEqual(external.call_count, 0)
        self.assert_skipped(result)
