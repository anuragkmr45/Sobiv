"""Static contracts only. An observed compliant or efficient turn requires separate evidence."""
from pathlib import Path
import unittest
import yaml

SKILLS = Path(__file__).resolve().parents[1] / 'skills'


def text(name):
    doc = (SKILLS / name / 'SKILL.md').read_text(encoding='utf-8')
    _, header, body = doc.split('---', 2)
    return yaml.safe_load(header)['description'].lower(), body.lower()


class WorkflowContract(unittest.TestCase):
    def test_grant_is_scoped_to_service_and_snapshot(self):
        for name in ('refresh-context', 'bootstrap-project-context'):
            with self.subTest(name=name):
                body = text(name)[1]
                for term in ('native', 'read-only', 'separate', 'host grant',
                             'user authorization', 'narrower', 'tool availability',
                             'current document', 'denial'):
                    self.assertIn(term, body)

    def test_planning_respects_no_execution_before_loading(self):
        description, body = text('plan-change')
        self.assertIn('no tools', description)
        self.assertIn('no commands', body)
        self.assertIn('git', body)

    def test_retrieval_recovery_and_critical_gaps(self):
        self.assertEqual(len(list(SKILLS.glob('*/SKILL.md'))), 7)
        for folder in SKILLS.iterdir():
            with self.subTest(skill=folder.name):
                intro, body = text(folder.name)
                self.assertIn('current evidence first', body)
                for term in ('resume', 'scope', 'snapshot', 'critical', 'gaps',
                             'stop', 'permission', 'omitted', 'protected metadata'):
                    self.assertIn(term, body)
                self.assertNotIn('repo_context', body + intro)

    def test_search_is_subject_to_task_restrictions(self):
        for name in ('explore-codebase', 'plan-change', 'trace-flow', 'verify-change'):
            intro, body = text(name)
            self.assertIn('permitted independent reads', body)
            self.assertLess(body.index('authorized root'), body.index('search'))
            self.assertNotIn('run git', intro)
            self.assertNotIn('always search', intro + body)
