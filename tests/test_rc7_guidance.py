"""Author text checks only. They cannot establish activation or efficient behavior."""
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]/'skills'


def workflow(name):
    _, header, text = (ROOT/name/'SKILL.md').read_text(encoding='utf-8').split('---', 2)
    return yaml.safe_load(header)['description'].casefold(), text.casefold()


class InitialEvidence(unittest.TestCase):
    def test_parallel_discovery_is_permission_limited(self):
        for folder in ROOT.iterdir():
            with self.subTest(skill=folder.name):
                intro, body = workflow(folder.name)
                self.assertNotIn('first get', intro)
                self.assertIn('applicable guides',body)
                self.assertIn('permitted independent reads',body)
                self.assertIn('current evidence first',body)
                self.assertIn('denied access',body)
                self.assertIn('scope',body)
                self.assertIn('host enforcement',body)

    def test_searchable_trigger_does_not_require_an_exact_phrase(self):
        for name in ('explore-codebase','plan-change','trace-flow','verify-change'):
            with self.subTest(skill=name):
                intro, body = workflow(name)
                self.assertIn('search', body)
                self.assertIn('critical gaps', body)
                self.assertNotIn('first get', intro)
                self.assertNotIn('always search', intro + body)

    def test_trace_covers_ambiguous_requests_and_boundary_evidence(self):
        intro, body = workflow('trace-flow')
        for term in ('request','user action','uncertain'):
            self.assertIn(term,intro)
        for term in ('when authorized','plausible','discriminator','first unconfirmed',
                     'unavailable','runtime evidence','local'):
            self.assertIn(term,body)

    def test_permission_ambiguity_cannot_enable_execution(self):
        intro, body = workflow('plan-change')
        self.assertIn('without execution',intro)
        self.assertIn('without inspection',body)
        self.assertIn('no tools',body)
        self.assertIn('conditional at first use',body)

    def test_scope_summary_does_not_hide_material_gaps(self):
        for name in ('bootstrap-project-context','explore-codebase'):
            with self.subTest(skill=name):
                _, body = workflow(name)
                for term in ('summary','coverage','history','missing','tracked','untracked',
                             'boundary','recursive','one inventory'):
                    self.assertIn(term,body)

    def test_verification_preserves_independent_follow_up(self):
        _, body = workflow('verify-change')
        for term in ('before execution','side effects','after','protected state','unrun','zero','skipped'):
            self.assertIn(term, body)

    def test_catalog_and_steps_have_no_study_identifiers(self):
        for folder in ROOT.iterdir():
            with self.subTest(skill=folder.name):
                text = ' '.join(workflow(folder.name))
                for term in ('wide-', 'hold-', 'reserve-', 'confirm-', 'blind-', 'trial_id',
                             'run_id','repo_inspect','repo_git','repo_search','repo_list'):
                    self.assertNotIn(term, text)
