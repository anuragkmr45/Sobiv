"""Release metadata must describe the exact distributed skill tree."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import release_preflight as release
import agentkit


class Release(unittest.TestCase):
    def test_version_and_registry_match_sources(self):
        self.assertEqual((ROOT/'VERSION').read_text().strip(),agentkit.VERSION)
        self.assertEqual(release.registry_errors(ROOT), [])

    def test_changes_are_detected(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for d in ('skills','governance'):
            shutil.copytree(ROOT/d, root/d)
        shutil.copyfile(ROOT/'VERSION', root/'VERSION')
        self.assertFalse(release.registry_errors(root))
        member = root/'skills/trace-flow/SKILL.md'
        previous = member.read_bytes()
        member.write_bytes(previous+b'\n')
        self.assertTrue(release.registry_errors(root))
        member.write_bytes(previous)
        (member.parent/'unlisted.txt').write_text('fixture')
        self.assertTrue(release.registry_errors(root))
        (member.parent/'unlisted.txt').unlink()
        reg = root/'governance/registry.json'
        data = json.loads(reg.read_text())
        data['skills'][-1] = data['skills'][0]
        reg.write_text(json.dumps(data))
        self.assertTrue(release.registry_errors(root))

    def test_preflight_includes_integrity_check(self):
        self.assertEqual(release.preflight()['registry_errors'], [])
