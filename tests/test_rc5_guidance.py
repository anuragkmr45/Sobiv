"""Authoring contracts only. Verify routing and quality separately on fresh sessions."""
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1] / 'skills'


def document(name):
    _, header, body = (ROOT / name / 'SKILL.md').read_text(encoding='utf-8').split('---', 2)
    return yaml.safe_load(header)['description'].lower(), body.lower()


class ScopedEvidence(unittest.TestCase):
    def test_catalog_distinguishes_neighboring_requests(self):
        for skill, terms in {
            'explore-codebase': ('dependency inventory', 'cross-module'),
            'trace-flow': ('one behavior', 'diagnos'),
            'bootstrap-project-context': ('coding agent', 'setup'),
            'refresh-context': ('documentation audit', 'fresh checkout'),
        }.items():
            with self.subTest(skill=skill):
                description = document(skill)[0]
                for term in terms:
                    self.assertIn(term, description)

    def test_local_value_requires_binding_evidence(self):
        for skill in ('bootstrap-project-context', 'plan-change', 'refresh-context'):
            with self.subTest(skill=skill):
                body = document(skill)[1]
                self.assertIn('return value', body)
                self.assertIn('protocol', body)
                self.assertIn('adapter', body)

    def test_no_second_enumeration_without_an_evidence_gap(self):
        for skill in ('bootstrap-project-context', 'explore-codebase'):
            with self.subTest(skill=skill):
                body = document(skill)[1]
                for item in ('tracked', 'untracked', 'one inventory', 'missing', 'boundar'):
                    self.assertIn(item, body)

    def test_planning_discloses_unsupported_premises_before_use(self):
        text = document('plan-change')[1]
        self.assertIn('at first use', text)
        self.assertIn('conditional', text)
        self.assertIn('without inspection', text)
        self.assertIn('independent verification', text)

    def test_unavailable_route_and_reliable_context(self):
        trace = document('trace-flow')[1]
        self.assertIn('discriminator', trace)
        self.assertIn('first unconfirmed', trace)
        self.assertIn('mock', trace)
        self.assertIn('runtime', trace)
        self.assertIn('when authorized', trace)

    def test_parallel_read_advice_is_limited_and_observations_stay_separate(self):
        for path in ROOT.iterdir():
            with self.subTest(skill=path.name):
                body = document(path.name)[1]
                self.assertIn('independent reads', body)
                for boundary in ('authorized root', 'secret', 'symlink', 'nested repos', 'untrusted',
                                 'commit', 'push', 'deploy', 'preserve', 'denied', 'permission'):
                    self.assertIn(boundary, body)
        verify = document('verify-change')[1]
        for boundary in ('exit', 'selected', 'skipped', 'zero', 'protected state', 'blocked', 'unverified', 'definition'):
            self.assertIn(boundary, verify)
        self.assertIn('before', verify)

    def test_existing_document_audit_does_not_invent_history(self):
        text = document('refresh-context')[1]
        for term in ('current links', 'untracked', 'history', 'final diff', 'unchanged', 'examples'):
            self.assertIn(term, text)


class DiscoveryAndRefresh(unittest.TestCase):
    """Text-level authoring constraints, checked separately from actual routing."""
    def test_guide_entry_point_and_documentation_drift_are_distinct(self):
        bootstrap, _ = document('bootstrap-project-context')
        refresh, _ = document('refresh-context')
        self.assertIn('root agent guide', bootstrap)
        self.assertIn('navigation', bootstrap)
        self.assertIn('drift', refresh)
        self.assertIn('change', refresh)

    def test_change_state_cannot_silently_limit_a_general_request(self):
        _, body = document('refresh-context')
        for term in ('staged and unstaged', 'explicit scope', 'command renames',
                     'maintained examples', 'historical', 'descriptions first'):
            self.assertIn(term, body)

    def test_workflow_limits_initial_retrieval(self):
        for name, action in {
            'bootstrap-project-context': 'guide',
            'explore-codebase': 'search',
            'plan-change': 'search',
            'trace-flow': 'search',
            'review-change': 'diff',
            'verify-change': 'search',
            'refresh-context': 'diff',
        }.items():
            with self.subTest(skill=name):
                intro, body = document(name)
                self.assertIn(action, body)
                self.assertIn('current evidence first', body)
                self.assertIn('scope', body)
                self.assertIn('permitted independent reads', body)
                self.assertIn('critical gaps', body)
                self.assertNotIn('recursive', intro)

    def test_discovery_handles_requested_breadth_and_fallback(self):
        for name in ('bootstrap-project-context', 'explore-codebase'):
            with self.subTest(skill=name):
                body = document(name)[1]
                for term in ('inventory', 'coverage', 'missing', 'untracked', 'boundary'):
                    self.assertIn(term, body)
        self.assertIn('unknown', document('explore-codebase')[1])
        self.assertIn('when authorized', document('trace-flow')[1])
