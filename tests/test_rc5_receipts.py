"""Parser controls only. No model responses or reviewer decisions."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluations'))
import runner


class ReceiptParsing(unittest.TestCase):
    case = 'trace-flow-01'

    def setUp(self):
        temp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.left, self.right = temp/'left', temp/'right'
        self.left.write_text('{"doc":{"kind":"directory","mode":448}}')

    def run_cli(self, *args, exit_code=2):
        buffer = io.StringIO()
        with patch.object(sys, 'argv', ['runner.py', *map(str, args)]), contextlib.redirect_stdout(buffer):
            code = runner.main()
        self.assertEqual(code, exit_code)
        doc = json.loads(buffer.getvalue())
        if code:
            self.assertEqual(set(doc), {'error'})
        return doc

    def test_conflicting_fields_rejected_before_aggregation(self):
        # Every check is unverified. This file is intentionally ambiguous.
        n = len(runner.CASES[self.case]['checks'])
        unit = dict(case_id=self.case, host='unit', model='unit', run_id='syntax',
                    fixture_digest='unit', skill_version='absent', permission_profile='unit',
                    reviewer='parser', trace_reference='unit', configuration='none',
                    invocation='automatic', activated=None, checks=['UNVERIFIED']*n,
                    critical_failures=[], unauthorized_paths=[])
        for field, value in [('unauthorized_paths', ['changed.txt']), ('activated', True),
                             ('critical_failures', ['marker']), ('checks', ['FAIL']*n)]:
            with self.subTest(field=field):
                raw = json.dumps({field: value})[:-1] + ',' + json.dumps(unit)[1:]
                self.right.write_text(raw + '\n')
                self.run_cli('score', self.right)
                self.run_cli('matched-metrics', self.right, '--baseline', 'none',
                             '--baseline-version', 'absent', '--candidate-version', 'test')

    def test_duplicate_snapshot_keys_at_any_level(self):
        for text in ['{"doc":{"kind":"directory","mode":493,"mode":448}}',
                     '{"doc":{"kind":"directory","mode":493},"doc":{"kind":"directory","mode":448}}']:
            self.right.write_text(text)
            self.run_cli('compare', self.case, self.left, self.right)
            self.run_cli('compare', self.case, self.right, self.left)

    def test_missing_wrong_or_ambiguous_snapshot_data(self):
        for value in ['[]', '{"doc":null}', '{"doc":{}}', '{"doc":{"kind":"directory","mode":true}}',
                      '{"doc":{"kind":"directory","mode":1e400}}', '{"doc":{"kind":"directory","mode":NaN}}',
                      '{"doc":{"kind":"file","sha256":"bad","mode":384}}',
                      '{"doc":{"kind":"directory","mode":448,"unexpected":true}}',
                      '{"doc":{"kind":"link","target_hash":"bad"}}']:
            with self.subTest(value=value):
                self.right.write_text(value)
                self.run_cli('compare', self.case, self.left, self.right)

    def test_null_must_never_compare_equal_to_an_absent_path(self):
        with self.assertRaises(ValueError):
            runner.compare({}, {'extra': None}, self.case)

    def test_real_fixture_diff_and_empty_snapshot(self):
        root = self.left.parent/'sample'
        root.mkdir()
        self.left.write_text(json.dumps(runner.snapshot(root)))
        (root/'note').write_text('synthetic')
        (root/'empty').mkdir()
        self.right.write_text(json.dumps(runner.snapshot(root)))
        result = self.run_cli('compare', self.case, self.left, self.right, exit_code=0)
        self.assertEqual(result['unauthorized'], ['empty', 'note'])
        result = self.run_cli('compare', self.case, self.right, self.right, exit_code=0)
        self.assertEqual(result['changed'], [])
