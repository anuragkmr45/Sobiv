"""Review records and registry claims cannot contradict their release contracts."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'evaluations')]
import release_preflight
import runner


class Admission(unittest.TestCase):
    def test_false_promotion(self):
        copy = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for directory in ('skills', 'governance'):
            shutil.copytree(ROOT / directory, copy / directory)
        shutil.copyfile(ROOT / 'VERSION', copy / 'VERSION')
        manifest = copy / 'governance' / 'registry.json'
        original = manifest.read_text()
        self.assertEqual(release_preflight.registry_errors(copy), [])
        for claim in (True, 'false', None, 'row'):
            with self.subTest(claim=claim):
                data = json.loads(original)
                if claim == 'row':
                    data['skills'][0]['status'] = 'PRODUCTION_APPROVED'
                else:
                    data['production_approved'] = claim
                manifest.write_text(json.dumps(data))
                self.assertTrue(release_preflight.registry_errors(copy))

    def test_review_paths_match_the_schema_contract(self):
        # Synthetic data for parser checks only.
        case = 'trace-flow-01'
        record = dict(case_id=case, configuration='none', run_id='parser', host='unit',
                      model='unit', fixture_digest='unit', skill_version='none',
                      permission_profile='unit', reviewer='unit', trace_reference='unit',
                      invocation='automatic', activated=None, checks=['UNVERIFIED'] * len(runner.CASES[case]['checks']),
                      critical_failures=[], unauthorized_paths=['edited note.md', '.git/index'])
        self.assertTrue(runner.score([record])['run_results'][0]['critical'])
        for path in ('..', '../neighbor', '/absolute', 'C:/file', './alias', 'a//b', 'a/../b',
                     'dir/', 'dir\\file', '.', 'a\x00b'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                runner.score([dict(record, unauthorized_paths=[path])])
