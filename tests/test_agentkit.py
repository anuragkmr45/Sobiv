import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import agentkit as a

class KitTest(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve()
    def tearDown(self):self.t.cleanup()
    def put(self,p,s='x'):
        q=self.root/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(s,encoding='utf-8');return q
    def js(self,p,obj):return self.put(p,json.dumps(obj))
    def inv(self,**kw):return a.inventory(self.root,**kw)
    def git(self,*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0')
        return subprocess.run(['git', '-c', 'core.hooksPath=' + os.devnull, '-C', str(self.root), *args],
                              env=env, check=True, capture_output=True, timeout=20)
    def init(self):self.git('init','-q','--template=');self.git('config','user.name','Fixture');self.git('config','user.email','fixture@example.invalid')
    def skill(self,p,name='good',desc='Use for good things.',other=''):
        return self.put(p,f'---\nname: {name}\ndescription: {json.dumps(desc)}\n{other}---\n\n# Good\nRead-only.\n')
    def cli(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):rc=a.main([*args])
        return rc,json.loads(out.getvalue())
    def test_empty_filesystem(self):self.assertEqual(self.inv()['files'],[])
    def test_unicode_spaces(self):
        self.put('apps/日本語 file.py');self.assertEqual(self.inv()['files'][0]['path'],'apps/日本語 file.py')
    def test_build_dirs_kept(self):
        self.put('build/AGENTS.md','[gone](no.md)');r=a.check_docs(self.root,self.inv());self.assertEqual(len(r['errors']),1)
    def test_cache_pruned(self):
        self.put('node_modules/x.js');r=self.inv();self.assertEqual(r['files'],[]);self.assertEqual(r['exclusions'][0]['path'],'node_modules')
    def test_secret_content_excluded(self):
        self.put('.env','SYNTHETIC_NEVER_OUTPUT');r=self.inv();self.assertEqual(r['files'][0]['status'],'EXCLUDED');self.assertNotIn('SYNTHETIC_NEVER_OUTPUT',json.dumps(r))
        with self.assertRaises(a.Invalid):a.read(self.root,'.env')
    def test_symlink(self):
        self.put('actual.txt');(self.root/'link').symlink_to(self.root/'actual.txt');r=self.inv();self.assertEqual({x['path']:x['status'] for x in r['files']}['link'],'SYMLINK')
        with self.assertRaises(a.Invalid):a.read(self.root,'link')
    def test_nested_boundary(self):
        self.put('nested/.git','gitdir: somewhere');self.put('nested/src/a');r=self.inv();self.assertEqual(r['files'],[]);self.assertEqual(r['exclusions'][0]['path'],'nested')
    def test_path_escape(self):
        for p in ('../a','/a','C:/a','a\\b','.git/config','a/../b'):
            with self.subTest(p=p),self.assertRaises(a.Invalid):a.safe(self.root,p)
    def test_limit(self):
        self.put('a');self.put('b');self.assertFalse(self.inv(limit=1)['complete'])
    def test_git_tracked_ignored(self):
        self.init();self.put('.gitignore','build/\n');self.put('build/source.py');self.git('add','-f','build/source.py');self.git('add','.gitignore');self.git('commit','-qm','base');self.put('build/ignored.txt');self.put('local.txt');r=self.inv();paths={x['path'] for x in r['files']};self.assertIn('build/source.py',paths);self.assertIn('local.txt',paths);self.assertNotIn('build/ignored.txt',paths)
    def test_git_missing_tracked(self):
        self.init();p=self.put('a');self.git('add','a');self.git('commit','-qm','base');p.unlink();self.assertEqual(self.inv()['files'][0]['status'],'NOT_MATERIALIZED')
    def test_git_odd_names(self):
        self.init();self.put('space name.txt');self.put('tab\tname.txt');self.git('add','.');r=self.inv();self.assertEqual({x['path'] for x in r['files']},{'space name.txt','tab\tname.txt'})
    def test_git_subroot_requires_explicit(self):
        self.init();self.put('sub/x');withroot=self.root/'sub'
        with self.assertRaises(a.Invalid):a.inventory(withroot)
        self.assertEqual(len(a.inventory(withroot,force_fs=True)['files']),1)
    def test_git_submodule_gitlink(self):
        self.init();self.put('a');self.git('add','a');self.git('commit','-qm','base');oid=self.git('rev-parse','HEAD').stdout.decode().strip();self.git('update-index','--add','--cacheinfo','160000,'+oid+',external');r=self.inv();self.assertEqual({x['path']:x['status'] for x in r['files']}['external'],'BOUNDARY')
    def test_git_no_writes(self):
        self.init();self.put('a');self.git('add','a');before=(self.root/'.git/index').read_bytes();self.inv();self.assertEqual(before,(self.root/'.git/index').read_bytes())
    def test_unborn(self):self.init();self.assertIsNone(self.inv()['snapshot']['head'])
    def test_name_mismatch(self):
        self.skill('skills/bad/SKILL.md');self.assertTrue(a.validate_skill(self.root,'skills/bad/SKILL.md')[1])
    def test_name_double_hyphen(self):
        self.skill('skills/a--b/SKILL.md','a--b');self.assertTrue(a.validate_skill(self.root,'skills/a--b/SKILL.md')[1])
    def test_description_length(self):
        self.skill('skills/good/SKILL.md',desc='x'*1025);self.assertTrue(a.validate_skill(self.root,'skills/good/SKILL.md')[1])
    def test_invalid_yaml(self):
        self.put('skills/good/SKILL.md','---\nname: [bad\n---\nBody');self.assertTrue(a.validate_skill(self.root,'skills/good/SKILL.md')[1])
    def test_duplicate_yaml_key(self):
        self.skill('skills/good/SKILL.md',other='name: good\n');self.assertTrue(a.validate_skill(self.root,'skills/good/SKILL.md')[1])
    def test_invalid_meta_value(self):
        self.skill('skills/good/SKILL.md',other='metadata:\n  version: 3\n');self.assertTrue(a.validate_skill(self.root,'skills/good/SKILL.md')[1])
    def test_yaml_alias_block(self):
        self.skill('skills/good/SKILL.md',other='metadata: &alias {}\n');self.assertTrue(a.validate_skill(self.root,'skills/good/SKILL.md')[1])
    def test_provider_layouts(self):
        for layout in ('.github','.claude','.agents','.codex','.copilot'):
            self.skill(f'nested/{layout}/skills/good/SKILL.md')
        r=a.check_docs(self.root,self.inv());self.assertEqual(len(r['skills']),5);self.assertFalse(r['errors']);self.assertTrue(r['warnings'])
    def test_reference_style(self):
        self.put('AGENTS.md','[guide][guide]\n\n[guide]: missing.md\n');self.assertTrue(a.check_docs(self.root,self.inv())['errors'])
    def test_code_fence_not_link(self):
        self.put('AGENTS.md','```md\n[x](missing.md)\n```');self.assertFalse(a.check_docs(self.root,self.inv())['errors'])
    def test_heading(self):
        self.put('AGENTS.md','[link](guide.md#hello-world)');self.put('guide.md','# Hello world');self.assertFalse(a.check_docs(self.root,self.inv())['warnings'])
    def test_missing_heading_warning(self):
        self.put('AGENTS.md','[link](guide.md#missing)');self.put('guide.md','# Hello');self.assertTrue(a.check_docs(self.root,self.inv())['warnings'])
    def test_outside_link(self):
        self.put('AGENTS.md','[outside](../outside.md)');self.assertTrue(a.check_docs(self.root,self.inv())['errors'])
    def test_untracked_link(self):
        self.init();self.put('AGENTS.md','[doc](other.md)');self.put('other.md','# Other');self.git('add','AGENTS.md');r=a.check_docs(self.root,self.inv());self.assertTrue(any('not tracked' in x['reason'] for x in r['warnings']))
    def test_modules_declared(self):
        self.js('apps/a/package.json',{'name':'a','dependencies':{'b':'workspace:*'}});self.js('packages/b/package.json',{'name':'b'});self.put('rust/Cargo.toml');r=a.modules(self.root,self.inv());self.assertEqual(len(r['candidates']),3);self.assertEqual(r['edges'][0]['provider'],'packages/b')
    def test_duplicate_package_names(self):
        for p in ('x','y'):self.js(p+'/package.json',{'name':'same'})
        self.js('a/package.json',{'dependencies':{'same':'*'}});r=a.modules(self.root,self.inv());self.assertFalse(r['edges']);self.assertTrue(r['issues'])
    def graph(self):
        self.put('contracts/q.json');return {'schema_version':'1','modules':[{'id':'q','root':'packages/q'},{'id':'cart','root':'apps/cart'},{'id':'receipt','root':'apps/receipt'}],'edges':[{'provider':'q','consumer':'cart','evidence':'contracts/q.json'},{'provider':'cart','consumer':'receipt','evidence':'contracts/q.json'}]}
    def test_impact_transitive(self):
        r=a.impact(self.root,self.graph(),[{'status':'M','path':'packages/q/limit.json'}]);self.assertEqual(r['affected'],['cart','q','receipt']);self.assertTrue(r['unknown_impact'])
    def test_impact_rename(self):
        r=a.impact(self.root,self.graph(),[{'status':'R','path':'apps/cart/new','old_path':'packages/q/old'}]);self.assertEqual(r['direct'],['cart','q'])
    def test_impact_missing_evidence(self):
        g=self.graph();g['edges'][0]['evidence']='missing';
        with self.assertRaises(a.Invalid):a.impact(self.root,g,[{'status':'M','path':'packages/q/a'}])
    def test_impact_unmapped(self):self.assertEqual(a.impact(self.root,self.graph(),[{'status':'A','path':'stray'}])['unmapped'],['stray'])
    def test_impact_empty_baseline(self):
        with self.assertRaises(a.Invalid):a.impact(self.root,self.graph(),[])
    def test_coverage_unknown(self):
        self.put('x');r=a.coverage(self.inv(),[{'path':'unknown','status':'INSPECTED','reason':'read','evidence':'x:1'}]);self.assertTrue(r['errors']);self.assertEqual(r['undispositioned'],['x'])
    def test_coverage_no_evidence(self):
        self.put('x');self.assertTrue(a.coverage(self.inv(),[{'path':'x','status':'INSPECTED','reason':'read'}])['errors'])
    def test_coverage_secret_cannot_inspect(self):
        self.put('.env');self.assertTrue(a.coverage(self.inv(),[{'path':'.env','status':'INSPECTED','reason':'read','evidence':'x'}])['errors'])
    def test_evidence_runtime_missing(self):
        self.put('x');r=a.evidence(self.root,[{'id':'a','claim':'ran','classification':'RUNTIME_VERIFIED','locators':[{'path':'x'}],'snapshot':'s'}]);self.assertTrue(r['errors'])
    def test_evidence_source(self):
        self.put('x');r=a.evidence(self.root,[{'id':'a','claim':'source','classification':'SOURCE_VERIFIED','locators':[{'path':'x'}],'snapshot':'s'}]);self.assertFalse(r['errors'])
    def test_commands(self):
        self.js('package.json',{'scripts':{'test':'node --test'}});r=a.command_check(self.root,[{'manifest':'package.json','kind':'npm-script','name':'test'},{'manifest':'package.json','kind':'npm-script','name':'missing'},{'manifest':'Makefile','kind':'make','name':'test'}]);self.assertEqual([x['status'] for x in r['checks']],['DECLARED','MISSING','UNCHECKED'])
    def test_context_drift(self):
        self.put('AGENTS.md','new');self.js('base.json',{'AGENTS.md':hashlib.sha256(b'old').hexdigest()});rc,r=self.cli('context',str(self.root),'--baseline','base.json');self.assertEqual(rc,1);self.assertEqual(r['changed_or_unavailable'],['AGENTS.md'])
    def test_bad_json(self):
        self.put('x.json','{"a":1,"a":2}');
        with self.assertRaises(a.Invalid):a.read_json(self.root,'x.json')
    def test_error_exit(self):rc,r=self.cli('inventory',str(self.root),'--limit','0');self.assertEqual(rc,2);self.assertEqual(r['kind'],'error')
    def test_release_packages(self):
        root=Path(__file__).resolve().parents[1]/'skills';inv=a.inventory(root,force_fs=True)
        # Explicit selection when the root itself is the skill collection.
        docs=[x['path'] for x in inv['files'] if x['path'].endswith('/SKILL.md')];r=a.check_docs(root,inv,docs);self.assertEqual(len(r['skills']),7);self.assertFalse(r['errors']);self.assertFalse(r['warnings'])

if __name__=='__main__':unittest.main()
