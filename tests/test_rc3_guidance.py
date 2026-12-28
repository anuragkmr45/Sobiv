"""Instruction regressions. Behavioral evidence requires separate fresh trials."""
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1]/'skills'

def body(skill):
    return (SKILLS/skill/'SKILL.md').read_text().split('---',2)[2].lower()

class ScopeAndEvidence(unittest.TestCase):
    def test_no_parent_probe(self):
        text=body('bootstrap-project-context')
        self.assertIn('outside the authorized root',text)
        self.assertIn('do not probe',text)

    def test_selective_skill_content(self):
        self.assertIn('descriptions first',body('bootstrap-project-context'))

    def test_distinguish_return_value_from_transport(self):
        for skill in ('review-change','verify-change'):
            with self.subTest(skill=skill):
                text=body(skill)
                self.assertIn('return value',text)
                self.assertIn('transport',text)

    def test_inspection_and_execution_separate(self):
        self.assertIn('inspection commands',body('verify-change'))
