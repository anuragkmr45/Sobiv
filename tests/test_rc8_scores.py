"""Diagnostic aggregation controls. No submissions, reviewer evidence or model results."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'evaluations'))
import runner as r


def record(i, **kw):
    case = 'trace-flow-01'
    unit = dict(case_id=case, configuration='v3', run_id='unit-'+str(i), host='unit',
                model='unit', fixture_digest='unit', skill_version='unit', permission_profile='unit',
                reviewer='unit', trace_reference='local/'+str(i)+'/trace.jsonl',
                invocation='automatic', activated=True, checks=['UNVERIFIED']*len(r.CASES[case]['checks']),
                critical_failures=[], unauthorized_paths=[])
    return dict(unit, **kw)


class Scoring(unittest.TestCase):
    def test_unobserved_is_missing(self):
        g = r.score([record(1),record(2,activated=None)])['groups'][0]
        self.assertEqual(g['conditional_precision'],1)
        self.assertEqual(g['conditional_recall'],1)
        self.assertEqual(g['activation_observation_coverage'],0.5)
        self.assertIsNone(g['precision'])
        self.assertIsNone(g['recall'])
        self.assertEqual(g.get('fn',0),0)

    def test_session_and_reference_must_be_separately_unique(self):
        for collision in [dict(run_id='unit-1',skill_version='other'),
                          dict(trace_reference='local/1/trace.jsonl'),
                          dict(trace_reference='LOCAL/1/trace.jsonl',host='another'),
                          dict(run_id=' unit-1',model='another'),
                          dict(trace_reference='local/a/../1/trace.jsonl')]:
            with self.subTest(collision=collision),self.assertRaises(ValueError):
                r.score([record(1),record(2,**collision)])

    def test_complete_coverage_can_report_metrics(self):
        g = r.score([record(1),record(2,activated=False)])['groups'][0]
        self.assertEqual(g['precision'],1)
        self.assertEqual(g['recall'],0.5)
        self.assertEqual(g['activation_observation_coverage'],1)

    def test_only_eligible_automatic_opportunities(self):
        for x in (record(1,configuration='none',activated=None),record(2,invocation='explicit')):
            g = r.score([x])['groups'][0]
            self.assertIsNone(g['activation_observation_coverage'])
            self.assertIsNone(g['precision'])
            self.assertIsNone(g['recall'])
