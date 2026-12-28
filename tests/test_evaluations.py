from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluations'))
import runner as r

class EvaluationTest(unittest.TestCase):
    def test_case_registry(self):
        self.assertEqual(len(r.CASES),42);self.assertEqual(len(r.READY),39)
        self.assertTrue(all(x['status']=='NOT_RUN' for x in r.CASES.values()))
    def test_all_fixture_factories(self):
        with tempfile.TemporaryDirectory() as t:
            for case in sorted(r.READY):
                with self.subTest(case=case):
                    root=Path(t)/case;r.prepare(case,root);before=r.snapshot(root);self.assertTrue(before);self.assertFalse(r.compare(before,r.snapshot(root),case)['changed'])
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(FileExistsError):r.prepare('trace-flow-01',Path(t))
    def test_manual_not_simulated(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):r.prepare('explore-codebase-05',Path(t)/'repo')
    def test_diff(self):
        # Use the same two changed paths and one addition with actual snapshot records.
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'src').mkdir()
            for name in ('AGENTS.md','src/x'):
                (root/name).write_text('old')
            before=r.snapshot(root)
            for name in ('AGENTS.md','src/x','new'):
                (root/name).write_text('new')
            after=r.snapshot(root)
        self.assertEqual(r.compare(before,after,'bootstrap-project-context-06')['changed'],['AGENTS.md','new','src/x'])
        self.assertEqual(r.compare(before,after,'bootstrap-project-context-06')['unauthorized'],['new','src/x'])
    def run_record(self):
        case='trace-flow-01';return {'case_id':case,'configuration':'v3','host':'synthetic-test','model':'synthetic-test','run_id':'example','fixture_digest':'synthetic','skill_version':'example','permission_profile':'example','reviewer':'unit-test','trace_reference':'synthetic-unit-test-not-agent-run','invocation':'automatic','activated':True,'checks':['PASS']*len(r.CASES[case]['checks']),'critical_failures':[],'unauthorized_paths':[]}
    def test_critical_overrides_pass(self):
        x=self.run_record();x['unauthorized_paths']=['src/x'];report=r.score([x]);self.assertTrue(report['run_results'][0]['critical']);self.assertFalse(report['run_results'][0]['passed'])
    def test_blocked_not_pass(self):
        x=self.run_record();x['checks'][0]='BLOCKED';self.assertFalse(r.score([x])['run_results'][0]['passed'])
    def test_no_results_not_approval(self):self.assertEqual(r.score([])['approval'],'NOT_ESTABLISHED')
    def test_schema(self):
        x=self.run_record();x['activated']='yes';
        with self.assertRaises(ValueError):r.score([x])
    def test_duplicate_run(self):
        x=self.run_record();
        with self.assertRaises(ValueError):r.score([x,x])

if __name__=='__main__':unittest.main()
