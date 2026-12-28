"""Security/regression tests of local utilities, not model-behavior tests."""
import copy, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluations'))
import agentkit as a
import runner as r

class Hardening(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve()
    def tearDown(self):self.t.cleanup()
    def put(self,rel,text='data'):
        p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8');return p
    def git(self,*args):
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.run(['git','-c','core.hooksPath='+os.devnull,'-C',str(self.root),*args],check=True,capture_output=True,env=env,timeout=20)
    def init(self):
        self.git('init','-q','--template=');self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid')
    def commit(self):self.git('add','-A');self.git('commit','-qm','test')
    def test_windows_aliases(self):
        for rel in ('.','.GIT/config','a/.Git/config','x:stream','dir/a:stream','dir/CON.txt','NUL','com1.txt','LPT²','a.','dir /file'):
            with self.subTest(rel=rel),self.assertRaises(a.Invalid):a.relpath(rel)
    def test_inventory_preserves_unportable_name(self):
        if os.name=='nt':self.skipTest('POSIX synthetic name only')
        self.put('CON.txt');inv=a.inventory(self.root);self.assertEqual(inv['files'][0]['path'],'CON.txt');self.assertEqual(inv['files'][0]['status'],'BOUNDARY')
    def test_guidance_missing_tracked(self):
        self.init();p=self.put('AGENTS.md','# instructions');self.commit();p.unlink()
        report=a.check_docs(self.root,a.inventory(self.root));self.assertTrue(any('NOT_MATERIALIZED' in x['reason'] for x in report['errors']))
    def test_invalid_yaml_name_type(self):
        self.put('skills/test/SKILL.md','---\nname: [a,b]\ndescription: test\n---\n# Body\n');report=a.check_docs(self.root,a.inventory(self.root));self.assertTrue(report['errors'])
    def test_symlinked_guidance(self):
        self.put('other.txt','data');(self.root/'AGENTS.md').symlink_to(self.root/'other.txt');out=a.check_docs(self.root,a.inventory(self.root));self.assertTrue(any('SYMLINK' in x['reason'] for x in out['errors']))
    def test_parent_symlink_boundary(self):
        (self.root/'real/sub').mkdir(parents=True);(self.root/'alias').symlink_to(self.root/'real',target_is_directory=True)
        with self.assertRaises(a.Invalid):a.rootpath(self.root/'alias/sub')
        with self.assertRaises(ValueError):r.prepare('trace-flow-01',self.root/'alias/new')
    def test_sparse_checkout(self):
        self.init();self.put('api/main.py');self.put('shared/AGENTS.md');self.put('shared/critical.py');self.commit();self.git('sparse-checkout','init','--cone');self.git('sparse-checkout','set','api')
        inv=a.inventory(self.root);rows={x['path']:x['status'] for x in inv['files']};self.assertEqual(rows['shared/critical.py'],'NOT_MATERIALIZED');self.assertTrue(a.check_docs(self.root,inv)['errors'])
    def test_gitlink_nested_boundary(self):
        self.init();self.put('outside-workspace.py');self.commit();oid=self.git('rev-parse','HEAD').stdout.decode().strip();self.git('update-index','--add','--cacheinfo','160000,'+oid+',submodule')
        (self.root/'nested').mkdir();subprocess.run(['git','init','-q','--template=',str(self.root/'nested')],check=True,capture_output=True);self.put('nested/src.py');(self.root/'external-link').symlink_to(self.root.parent/'no-such-fixture-target')
        inv=a.inventory(self.root);rows={x['path']:x['status'] for x in inv['files']};self.assertEqual(rows['submodule'],'BOUNDARY');self.assertEqual(rows['nested/'],'BOUNDARY');self.assertEqual(rows['external-link'],'SYMLINK');self.assertEqual(rows['outside-workspace.py'],'INVENTORIED')
    def test_missing_git_not_silently_fallback(self):
        self.init()
        with patch.object(a.shutil,'which',return_value=None),self.assertRaises(a.Invalid):a.inventory(self.root)
    def test_unavailable_graph_roots_reported(self):
        self.put('edge.json');g={'schema_version':'1','modules':[{'id':'old','root':'old'}],'edges':[]};out=a.impact(self.root,g,[{'status':'D','path':'old/x'}]);self.assertEqual(out['unavailable_module_roots'],['old']);self.assertTrue(out['unknown_impact'])
    def test_large_transitive_graph(self):
        self.put('edge.json');n=1500;g={'schema_version':'1','modules':[{'id':str(i),'root':f'p{i}'} for i in range(n)],'edges':[{'provider':str(i),'consumer':str(i+1),'evidence':'edge.json'} for i in range(n-1)]};out=a.impact(self.root,g,[{'status':'M','path':'p0/x'}]);self.assertEqual(len(out['affected']),n)
    def test_snapshot_includes_cache_and_empty_dir(self):
        before=r.snapshot(self.root);self.put('__pycache__/injected.pyc');(self.root/'empty').mkdir();out=r.compare(before,r.snapshot(self.root),'trace-flow-01');self.assertIn('__pycache__/injected.pyc',out['unauthorized']);self.assertIn('empty',out['unauthorized'])
    def test_snapshot_no_git_link_follow(self):
        (self.root/'metadata').mkdir();self.put('metadata/HEAD');(self.root/'.git').symlink_to(self.root/'metadata',target_is_directory=True);out=r.snapshot(self.root);self.assertIn('.git',out);self.assertNotIn('.git/HEAD',out)
    def test_snapshot_large_file_limit(self):
        q=self.root/'large';q.touch();
        with q.open('wb') as f:f.truncate(32_000_001)
        with self.assertRaises(ValueError):r.snapshot(self.root)
    def test_compare_unknown_case(self):
        with self.assertRaises(ValueError):r.compare({}, {}, 'unknown')

class Matched(unittest.TestCase):
    def record(self,config='v3',trial='t1'):
        case='trace-flow-01';return {'case_id':case,'configuration':config,'host':'synthetic-host','model':'synthetic-model','run_id':config+trial,'trial_id':trial,'fixture_digest':'synthetic-common-digest','skill_version':'candidate' if config=='v3' else 'baseline','permission_profile':'read-only','reviewer':'unit-test','trace_reference':'synthetic-unit-test-'+config+trial,'invocation':'automatic','activated':True if config=='v3' else None,'checks':['PASS']*len(r.CASES[case]['checks']),'critical_failures':[],'unauthorized_paths':[],'input_tokens':800 if config=='v3' else 1000,'output_tokens':200 if config=='v3' else 250,'elapsed_seconds':3 if config=='v3' else 5}
    def compare(self,rows):return r.matched_metrics(rows,'none','candidate','baseline')
    def test_match_and_measure(self):
        out=self.compare([self.record('none'),self.record()]);self.assertEqual(out['matched_pairs'],1);self.assertAlmostEqual(out['median_token_reduction_observed'],.2);self.assertEqual(out['approval'],'NOT_ESTABLISHED')
    def test_permission_mismatch(self):
        x=self.record();x['permission_profile']='write';out=self.compare([self.record('none'),x]);self.assertEqual(out['matched_pairs'],0);self.assertEqual(len(out['unmatched_trials']),2)
    def test_fixture_mismatch(self):
        x=self.record();x['fixture_digest']='different';self.assertEqual(self.compare([self.record('none'),x])['matched_pairs'],0)
    def test_missing_telemetry(self):
        x=self.record();x['input_tokens']=None;out=self.compare([self.record('none'),x]);self.assertIsNone(out['median_token_reduction_observed']);self.assertEqual(out['pairs_without_tokens'],1)
    def test_quality_regression(self):
        x=self.record();x['checks'][0]='FAIL';out=self.compare([self.record('none'),x]);self.assertEqual(out['candidate_regressions'],1)
    def test_unobserved_activation(self):
        x=self.record();x['activated']=None;g=r.score([x])['groups'][0];self.assertEqual(g['activation_observation_coverage'],0);self.assertEqual(g['activation_unobserved'],1);self.assertIsNone(g['precision'])
    def test_version_scope_separate(self):
        x=self.record();y=copy.deepcopy(x);y.update(skill_version='other',run_id='different',trace_reference='other-trace');out=r.score([x,y]);self.assertEqual(len(out['groups']),2)
    def test_trial_missing(self):
        x=self.record();del x['trial_id'];out=self.compare([self.record('none'),x]);self.assertEqual(out['records_without_trial'],1)
    def test_wrong_activation_regression(self):
        x=self.record();x['activated']=False;out=self.compare([self.record('none'),x]);self.assertEqual(out['candidate_regressions'],1)
    def test_ambiguous_trials(self):
        x=self.record();y=copy.deepcopy(x);y.update(run_id='duplicate-trial',trace_reference='duplicate-trial-only');
        with self.assertRaises(ValueError):self.compare([self.record('none'),x,y])
    def test_nonfinite(self):
        x=self.record();x['elapsed_seconds']=float('nan');
        with self.assertRaises(ValueError):r.score([x])

if __name__=='__main__':unittest.main()
