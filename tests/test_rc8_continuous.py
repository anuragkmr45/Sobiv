"""Unit-only control contracts. No model, reviewer or verification claims."""
from pathlib import Path
import copy
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluations'))
import continuous as c


def study():
    components = {}
    def node(name, group, requires=()):
        components[name] = dict(kind=group, sha256=c.digest(name), requires=list(requires))
        return name
    base = [node(k,k) for k in sorted(c.REQUIRED)]
    skill = node('workflow', 'skill')
    helper = node('packet','helper', [node('extractor','context')])
    slots = []
    for i, (config,extra) in enumerate([('none',[]),('v3',[skill]),('v3',[skill,helper])]):
        slots.append(dict(id='s'+str(i), case_id='case', skill='plan-change', repetition=1,
            trial_id='match', configuration=config, cohort='ordinary' if i<2 else 'service',
            invocation='automatic', installed=[] if i==0 else ['plan-change'],
            needs=base+extra, checks_sha256=c.digest('checks'), grader_sha256=c.digest('grade'),
            analysis_sha256=c.digest('stats')))
    return dict(format=1, components=components, slots=slots)


def observed(plan, n, status='UNVERIFIED'):
    slot=plan['slots'][n]
    receipt=dict(id=slot['id'], execution=c.fingerprints(plan)[slot['id']]['execution'],
                 status=status, submitted=True, session='u'+str(n), turn='t'+str(n),
                 trace=c.digest(['trace',n]), result=c.digest(['result',n]),
                 evidence=c.digest(['evidence',n]), tools=0, usage=None)
    return receipt


class Continuous(unittest.TestCase):
    def test_transitive_change_selects_only_the_exposed_arm(self):
        p=study()
        for key,scope in [('extractor',['s2']),('packet',['s2']),('workflow',['s1','s2']),
                          ('permission',['s0','s1','s2']),('model',['s0','s1','s2']),
                          ('contract',['s0','s1','s2']),('agent',['s0','s1','s2'])]:
            q=copy.deepcopy(p);q['components'][key]['sha256']=c.digest('replacement')
            impact=c.impact(p,q)
            self.assertEqual(impact['new_exposure'],scope)
            self.assertFalse(impact['launch_authorized'])
            self.assertIn(key,impact['why'][scope[-1]])

    def test_changes_separate_measurement_judgment_and_execution(self):
        p=study()
        for key,group in [('checks_sha256','regrade'),('grader_sha256','regrade'),('analysis_sha256','reanalyze')]:
            q=copy.deepcopy(p);q['slots'][1][key]=c.digest('changed')
            result=c.impact(p,q)
            self.assertFalse(result['new_exposure'])
            self.assertEqual(result[group],['s1'])
        q=copy.deepcopy(p);q['slots'][1]['invocation']='explicit'
        self.assertEqual(c.impact(p,q)['new_exposure'],['s1'])

    def test_unexpected_or_incomplete_input(self):
        for method in ('cycle','detached','duplicate','unknown','missing','unknown-field','missing-skill'):
            p=study()
            if method=='cycle':p['components']['extractor']['requires']=['packet']
            if method=='detached':p['components']['unmapped']=dict(p['components']['extractor'])
            if method=='duplicate':p['slots'].append(p['slots'][0])
            if method=='unknown':p['components']['workflow']['kind']='other'
            if method=='missing':p['slots'][1]['needs'].remove('runtime')
            if method=='missing-skill':p['slots'][2]['needs'].remove('workflow')
            if method=='unknown-field':p['slots'][1]['override']='force'
            with self.subTest(method=method),self.assertRaises(ValueError):c.fingerprints(p)

    def test_reconcile_incomplete_and_disputed_slots(self):
        p=study()
        r=observed(p,0)
        blocked=dict(observed(p,1),status='BLOCKED',turn=None,usage=None,tools=None)
        data=c.reconcile(p,[r,blocked])
        self.assertEqual(data['counts'],{'UNVERIFIED':1,'BLOCKED':1,'NOT_RUN':1})
        self.assertEqual(data['missing_usage'],['s0','s1'])
        self.assertEqual(data['new_executions'],0)
        self.assertFalse(data['complete'])
        for key in ('session','turn','trace','result','evidence','id'):
            other=observed(p,1);other[key]=r[key]
            with self.subTest(key=key),self.assertRaises(ValueError):
                c.reconcile(p,[r,other])

    def test_contract_binding_and_missing_fields(self):
        p=study();r=observed(p,2)
        for key,value in [('status','PASS'),('trace',None),('id','unknown'),('usage',{'totalTokens':10}),('tools',True),
                          ('submitted',False),('execution',c.digest('wrong'))]:
            wrong=dict(r);wrong[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.reconcile(p,[wrong])
        invalid=dict(r,status='INVALID',submitted=False,session=None,turn=None,trace=None,evidence=None,tools=None)
        out=c.reconcile(p,[invalid])
        self.assertEqual(out['counts']['INVALID'],1)
        self.assertFalse(out['complete'])

    def test_cli_source_pin(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t).resolve()/'manifest.json'
            raw=c.encoded(study());p.write_bytes(raw)
            self.assertEqual(c.load(p,c.sha(raw)),study())
            for data in (b'{}',b'{"a":0,"a":1}',b'{"x":NaN}',b'{"x":9e999}'):
                p.write_bytes(data)
                with self.assertRaises(ValueError):c.load(p,c.sha(raw) if data==b'{}' else c.sha(data))
