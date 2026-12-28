"""Bound real Git output on both streams in a synthetic repository."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'evaluations')]
import agentkit as a
import runner


class GitBounds(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        runner.init(self.root)

    def test_diagnostic_limit_even_for_expected_missing_head(self):
        with patch.object(a,'MAX_GIT_BYTES',4),self.assertRaisesRegex(a.Invalid,'output exceeds'):
            a.git(self.root,'rev-parse','--verify','HEAD',allow_failure=True)

    def test_stdout_limit(self):
        with patch.object(a,'MAX_GIT_BYTES',4),self.assertRaisesRegex(a.Invalid,'output exceeds'):
            a.git(self.root,'rev-parse','--show-toplevel')

    def test_complete_output_within_limit(self):
        observation=a.git(self.root,'rev-parse','--show-toplevel')
        self.assertEqual(Path(a.decode(observation.stdout.rstrip(b'\r\n'))),self.root)
        self.assertEqual(observation.returncode,0)
