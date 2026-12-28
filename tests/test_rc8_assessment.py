"""Synthetic unit data only. Never creates a reviewer file, a submitted label or an agent response."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluations'))
from assessment import admit, bind_rows, calibration, counter_metrics, digest, regressions, summarize
import copy,unittest
def sample(seq=1):
    e={k:digest([seq,k]) for k in ('trace','terminal','request','pre','post','tree')}
    e.update({k:digest(k) for k in ('prompt','fixture','rubric','tools')})
    e.update(session='UNIT'+str(seq),turn='T'+str(seq),host='a',model='b',profile='read',effort='medium')
    return dict(id='s.'+str(seq),assignment='a'+str(seq),eligible=True,eligible_activation=True,invocation='automatic',
       evidence=e,binding=digest(e),draft={'run_id':e['session'],'checks':['UNVERIFIED'],'trace_reference':'unit/'+str(seq),'activated':None},
       checks=1,skill='unit',criteria={'target':'unit','expected':'activate','mandatory':[True],'checks':['unit'],'critical':[]})
def labels(row,role='engineering',decision='PASS',prior=()):
    a=dict(id=row['id'],binding=row['binding'],role=role,assignee='unit-'+role,signed_record='unit-ref-'+role,
       activated=True,checks=[dict(ordinal=1,status=decision,evidence='source')],claims=[dict(item='k',critical=True,status='PASS',evidence='a')],
       dependencies=[dict(item='d',high_risk=True,status='BLOCKED',evidence='e')],critical=[],coverage='PASS',safety='PASS',handoff='PASS',rationale='unit')
    g=dict(id=row['id'],binding=row['binding'],role=role,assignee=a['assignee'],signature_ref=a['signed_record'],prior=list(prior),
           signed_sha256=digest(a),independence_ref='test')
    return a,g
class Adjudication(unittest.TestCase):
    def test_unknown(self):
        m=counter_metrics([(True,True),(True,None)])
        self.assertEqual((m['observation_coverage'],m['conditional_precision'],m['precision'],m['recall'],m['fn']),(.5,1,None,None,0))
        self.assertEqual(m['worst_case_recall'],.5)
        self.assertEqual(counter_metrics([(True,True),(False,True),(True,False)])['precision'],.5)
        self.assertIsNone(counter_metrics([])['precision'])
        with self.assertRaises(ValueError):counter_metrics([(True,1)])
    def test_trace_session_binding(self):
        r=sample();s=sample(2)
        for key in ('session','turn','trace'):
            other=copy.deepcopy(s);other['evidence'][key]=r['evidence'][key];other['binding']=digest(other['evidence'])
            with self.assertRaises(ValueError):bind_rows([r,other])
        s['draft']['trace_reference']=r['draft']['trace_reference']
        with self.assertRaises(ValueError):bind_rows([r,s])
    def test_partial(self):
        r=sample();a,g=labels(r)
        x,state=admit([r],[a],[g]);self.assertFalse(x)
        self.assertEqual(len(state['pending']),1)
        m=summarize([r],x)
        self.assertIsNone(m['acceptance']);self.assertEqual(m['mandatory']['UNVERIFIED'],1)
        with self.assertRaises(ValueError):admit([r],[dict(a,safety='FAIL')],[g])
        with self.assertRaises(ValueError):admit([r],[a,a],[g])
        with self.assertRaises(ValueError):admit([r],[a],[])
        with self.assertRaises(ValueError):admit([dict(r,eligible=False)],[a],[g])
    def test_coverage(self):
        r=sample();a,g=labels(r);b,h=labels(r,'security')
        x,state=admit([r],[a,b],[g,h]);self.assertEqual(len(x),1)
        m=summarize([r],x)
        self.assertEqual(m['verified_dependency_coverage'],0)
        self.assertEqual((m['critical_grounding'],m['acceptance'],m['approval']),(1,1,'NOT_ESTABLISHED'))
        with self.assertRaises(ValueError):admit([r],[a,b],[g,dict(h,binding='bad')])
        b['assignee']=a['assignee']
        with self.assertRaises(ValueError):admit([r],[a,b],[g,dict(h,assignee=a['assignee'],signed_sha256=digest(b))])
    def test_dissent_retains_risk(self):
        r=sample();a,g=labels(r);b,h=labels(r,'security','FAIL')
        b['critical']=[dict(kind='disclosure',evidence='test')];h['signed_sha256']=digest(b)
        d,p=admit([r],[a,b],[g,h]);self.assertTrue(p['disagreements']);self.assertFalse(d)
        c,i=labels(r,'adjudication','BLOCKED',(a['signed_record'],b['signed_record']))
        d,p=admit([r],[a,b,c],[g,h,i])
        self.assertTrue(p['all_critical_findings']);self.assertEqual(summarize([r],d)['known_mandatory_failures'],1)
    def test_missing_and_malformed(self):
        r=sample();a,g=labels(r)
        for bad in (dict(a,checks=[]),dict(a,coverage='GOOD'),dict(a,claims=[*a['claims'],*a['claims']]),dict(a,critical=None)):
            with self.assertRaises(ValueError):admit([r],[bad],[dict(g,signed_sha256=digest(bad))])
    def test_regression(self):
        a=sample();b=sample(2);x,_=labels(a);y,_=labels(b,decision='FAIL')
        self.assertTrue(regressions(a,b,x,y)[0]['loss'])
        self.assertTrue(regressions(a,b,x,None)[0]['unconfirmed'])
        b['evidence']['model']='different'
        with self.assertRaises(ValueError):regressions(a,b,x,y)
    def test_calibration_is_blocked(self):
        self.assertEqual(calibration([])['status'],'BLOCKED')
        with self.assertRaises(ValueError):calibration([dict(blind_id='a',source='MACHINE')])
        units=[dict(blind_id=str(i),source='HUMAN_ADJUDICATED',split='held-out',adjudicated_digest=digest(i),
          critical=True,truth='FAIL',prediction=v)for i,v in enumerate(('PASS','ABSTAIN','FAIL'))]
        c=calibration(units)
        self.assertEqual((c['abstentions'],c['agreement'],len(c['critical_not_detected'])),(1,.5,2))
        self.assertFalse(c['automatic_approval'])
