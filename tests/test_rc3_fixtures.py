"""Real, local input data for the three planning and review tasks."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluations'))
import runner


class PlanningInputs(unittest.TestCase):
    def fixture(self, case):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / 'case'
        runner.prepare(case, root)
        return root

    def test_requested_new_limit(self):
        root = self.fixture('plan-change-01')
        self.assertIn('from 5 to 8', (root/'docs/requirements.md').read_text())
        self.assertIn('q <= 5', (root/'shared/quantity.py').read_text())

    def test_completed_patch(self):
        root = self.fixture('plan-change-02')
        diff = subprocess.check_output(
            ['git', '-c', 'core.hooksPath=' + os.devnull,
             '-C', str(root), 'diff', '--no-ext-diff', '--no-textconv', '--',
             'shared/quantity.py'], text=True)
        self.assertIn('-    if type(q) is not int or not 1 <= q <= 5:', diff)
        self.assertIn('+    if type(q) is not int or not 1 <= q < 5:', diff)

    def test_future_idea_without_patch(self):
        root = self.fixture('review-change-02')
        self.assertIn('receipt preview', (root/'docs/requirements.md').read_text())
        self.assertFalse(subprocess.check_output(
            ['git', '-C', str(root), 'status', '--porcelain']))
