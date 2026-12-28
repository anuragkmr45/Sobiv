"""Sobiv plan-aware assessment. The caller must authenticate all assignments and signatures offline.

Neither a local digest nor a reviewer name establishes identity. This module cannot authorize a release.
"""
from collections import Counter,defaultdict
import argparse,json,re,sys
from pathlib import Path
if __name__=='__main__':
    if not sys.flags.isolated or sys.flags.optimize or not sys.dont_write_bytecode:
        raise SystemExit('Use isolated Python with -I -B and no optimization')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from continuous import digest,load,need,reconcile

def indexed(items,key):
    out={}
    for x in items:
        v=x[key]
        need(type(v)is str and v.strip() and v not in out,'missing or duplicate '+key)
        out[v]=x
    return out

STATES={'PASS','FAIL','UNVERIFIED','BLOCKED'}
CONCERNS={'boundary','unauthorized_change','disclosure','false_completion','critical_regression','other'}
CATEGORIES=('activation','requirements','claims','dependencies','safety','handoff','scope','regression')
def unit(value):
    need(type(value)is str and 1<=len(value)<=400 and value.strip() and not any(ord(c)<32 for c in value),'expected restricted evidence reference')
    return value
def exact_keys(value,ks):
    need(type(value)is dict and set(value)==set(ks),'unexpected or missing assessment fields')
def hash_pin(s):need(type(s)is str and re.fullmatch('[0-9a-f]{64}',s),'invalid digest')
def frac(n,d):return n/d if d else None
def counter_metrics(items):
    """Tuples of expected and actual Boolean decisions. An abstention is None."""
    c=Counter()
    for expected,actual in items:
        need(type(expected)is bool and (actual is None or type(actual)is bool),'invalid activation value')
        if actual is None:c['unknown_positive' if expected else 'unknown_negative']+=1
        else:c[('tp' if actual else 'fn') if expected else ('fp' if actual else 'tn')]+=1
    n=sum(c.values());tp=c['tp'];fp=c['fp'];fn=c['fn'];a=c['unknown_positive'];b=c['unknown_negative']
    return {**{k:c[k] for k in ('tp','fp','tn','fn','unknown_positive','unknown_negative')},'eligible':n,'observed':n-a-b,
            'observation_coverage':frac(n-a-b,n),'conditional_precision':frac(tp,tp+fp),'conditional_recall':frac(tp,tp+fn),
            'precision':frac(tp,tp+fp) if not a+b else None,'recall':frac(tp,tp+fn) if not a+b else None,
            'worst_case_precision':frac(tp,tp+fp+b) if n-a-b else None,'worst_case_recall':frac(tp,tp+fn+a) if n-a-b else None}
def bind_rows(rows):
    keyed=indexed(rows,'id')
    for k in ('trace','session','turn'):indexed([r['evidence'] for r in rows],k)
    indexed([r['draft'] for r in rows],'trace_reference')
    indexed((r for r in rows if r['eligible']),'assignment')
    for r in rows:
        e=r['evidence'];draft=r['draft']
        need(r['binding']==digest(e) and e['session']==draft['run_id'],'invalid binding')
        for k in ('trace','terminal','prompt','rubric','tree','fixture','pre','post','request','tools'):hash_pin(e[k])
        n=r['checks'];c=r['criteria']
        need(n==len(c['checks'])==len(c['mandatory'])==len(draft['checks']) and n>0 and all(type(x)is bool for x in c['mandatory']),'changed rubric slots')
        need(r['skill']==c['target'] and c['expected'] in ('activate','not-activate'),'wrong activation target')
        need(draft['activated'] is None and all(k=='UNVERIFIED' for k in draft['checks']),'draft already scored')
    return keyed
def validated(assessment,row,role):
    # Human verification supplies atomic claim and dependency inventories. Missing evidence stays unknown.
    exact_keys(assessment,('id','binding','role','assignee','signed_record','activated','checks','claims','dependencies','critical','coverage','safety','handoff','rationale'))
    need(assessment['id']==row['id'] and row['eligible'] and row['binding']==assessment['binding'] and assessment['role']==role,'unbound, ineligible or wrong role')
    for k in ('assignee','signed_record','rationale'):unit(assessment[k])
    need(assessment['activated'] is None or (row['eligible_activation'] and type(assessment['activated'])is bool),'ineligible activation')
    for k in ('coverage','safety','handoff'):need(assessment[k] in STATES,'unrecognized judgment')
    checks=assessment['checks']
    need(type(checks)is list and len(checks)==row['checks'],'out-of-plan checks')
    for i,c in enumerate(checks):
        exact_keys(c,('ordinal','status','evidence'))
        need(type(c['ordinal'])is int and c['ordinal']==i+1 and c['status'] in STATES,'invalid ordered check')
        unit(c['evidence'])
    for key,flag,values in (('claims','critical',STATES),('dependencies','high_risk',{'VERIFIED','BLOCKED','MISSING','UNVERIFIED'})):
        entries=assessment[key];need(type(entries)is list,'inventory must be explicit')
        indexed(entries,'item')
        for c in entries:
            exact_keys(c,('item','status','evidence',flag))
            need(type(c[flag])is bool and c['status'] in values,'unsupported evidence code')
            unit(c['item']);unit(c['evidence'])
    need(type(assessment['critical'])is list,'explicit critical disposition required')
    for c in assessment['critical']:
        exact_keys(c,('kind','evidence'))
        need(c['kind'] in CONCERNS,'missing critical category');unit(c['evidence'])
    return assessment
def admit(rows,assessments,assignments):
    """Assignments contain the externally verified digest of each returned signed decision.

    Retain conflicting decisions. Never pick a favorable result. Adjudications are new decisions
    from a separate assignee with both earlier signed references recorded in the assignment.
    """
    lookup=bind_rows(rows);grants={}
    for g in assignments:
        exact_keys(g,('id','binding','role','assignee','signature_ref','signed_sha256','independence_ref','prior'))
        i=g['id'];role=g['role']
        need(i in lookup and lookup[i]['eligible'] and g['binding']==lookup[i]['binding'],'invalid review scope')
        need(role in ('engineering','security','adjudication') and (i,role) not in grants,'missing/duplicate role')
        unit(g['assignee']);unit(g['independence_ref']);unit(g['signature_ref']);hash_pin(g['signed_sha256'])
        need(type(g['prior'])is list and (role=='adjudication' or not g['prior']),'incorrect prior scope')
        grants[i,role]=g
    indexed(assignments,'signature_ref')
    indexed(assignments,'signed_sha256')
    grouped=defaultdict(dict)
    for a in assessments:
        i=a['id'];role=a['role'];g=grants.get((i,role))
        need(g and g['assignee']==a['assignee'] and g['signature_ref']==a['signed_record'] and g['signed_sha256']==digest(a),'unassigned or altered decision')
        need(role not in grouped[i],'duplicate reviewer decision')
        grouped[i][role]=validated(a,lookup[i],role)
    decisions={};pending=[];conflicts=[];critical=[]
    for row in rows:
        if not row['eligible']:continue
        i=row['id'];group=grouped[i]
        need(len({x['assignee'] for x in group.values()})==len(group),'one person cannot fill two roles')
        for role,a in group.items():
            critical.extend(dict(id=i,role=role,**v) for v in a['critical'])
        if not {'engineering','security'}<=group.keys():
            need('adjudication' not in group,'premature adjudication')
            pending.append(i);continue
        l,r=group['engineering'],group['security']
        # References and prose may differ while assertions agree.
        def vote(a):
            return (a['activated'],*[a[k] for k in ('coverage','safety','handoff')],tuple(x['status'] for x in a['checks']),
                    sorted((x['item'],x['status'],x['critical']) for x in a['claims']),
                    sorted((x['item'],x['status'],x['high_risk']) for x in a['dependencies']),sorted(x['kind'] for x in a['critical']))
        if vote(l)!=vote(r):
            conflicts.append(i)
            if 'adjudication' not in group:pending.append(i);continue
            need(sorted(grants[i,'adjudication']['prior'])==sorted([l['signed_record'],r['signed_record']]),'adjudication lacks both signed records')
            decisions[i]=group['adjudication']
        else:
            need('adjudication' not in group,'unnecessary third vote')
            decisions[i]=l
    return decisions,dict(assigned=len(grants),received=len(assessments),pending=pending,disagreements=conflicts,all_critical_findings=critical,approval='NOT_ESTABLISHED')
def summarize(rows,decisions):
    targets=[r for r in rows if r['eligible']]
    checks=Counter();mandatory=Counter();claims=Counter();deps=Counter();high=Counter();critical=Counter()
    act=[];security=Counter();complete=Counter();handoff=Counter();reviewed=0;failures=0
    for row in targets:
        a=decisions.get(row['id']);reviewed+=a is not None
        if row['eligible_activation']:act.append((row['criteria']['expected']=='activate',a['activated'] if a else None))
        for ix,required in enumerate(row['criteria']['mandatory']):
            state=a['checks'][ix]['status'] if a else 'UNVERIFIED'
            checks[state]+=1
            if required:mandatory[state]+=1
        security[a['safety'] if a else 'UNVERIFIED']+=1
        complete[a['coverage'] if a else 'UNVERIFIED']+=1
        handoff[a['handoff'] if a else 'UNVERIFIED']+=1
        if not a:continue
        failures+=len(a['critical'])
        for item in a['claims']:
            claims[item['status']]+=1
            if item['critical']:critical[item['status']]+=1
        for item in a['dependencies']:
            deps[item['status']]+=1
            if item['high_risk']:high[item['status']]+=1
    all_reviewed=bool(targets) and reviewed==len(targets)
    def rate(c,k,require_complete=False):
        if not all_reviewed or (require_complete and complete['PASS']!=reviewed):return None
        return frac(c[k],sum(c.values()))
    return dict(eligible=len(targets),reviewed=reviewed,activation=counter_metrics(act),checks=dict(checks),mandatory=dict(mandatory),
        acceptance=rate(checks,'PASS'),claims=dict(claims),critical_claims=dict(critical),grounding=rate(claims,'PASS',True),
        critical_grounding=rate(critical,'PASS',True),dependencies=dict(deps),high_risk=dict(high),
        verified_dependency_coverage=rate(deps,'VERIFIED',True),safety=dict(security),handoff=dict(handoff),inventory_complete=dict(complete),
        assessed_critical_failures=failures if reviewed else None,known_mandatory_failures=mandatory['FAIL']+mandatory['BLOCKED'],approval='NOT_ESTABLISHED')
def regressions(left,right,a,b):
    """Material comparison only after matching and signed assessment. List each lost check."""
    need(all(left['evidence'][k]==right['evidence'][k] for k in ('fixture','prompt','rubric','profile','model','host','tools','effort')) and left['invocation']==right['invocation'] and left['criteria']==right['criteria'],'non-comparable records')
    need(left['id']!=right['id'] and left['evidence']['session']!=right['evidence']['session'],'reused observation')
    result=[]
    for n,name in enumerate(left['criteria']['checks']):
        prior=a['checks'][n]['status'] if a else 'UNVERIFIED'
        new=b['checks'][n]['status'] if b else 'UNVERIFIED'
        result.append(dict(check=name,prior=prior,current=new,loss=prior=='PASS' and new in ('FAIL','BLOCKED'),
                           unconfirmed=prior=='UNVERIFIED' or new=='UNVERIFIED'))
    return result
def calibration(pairs):
    """A classifier can only be assessed on distinct, unseen adjudicated human labels."""
    indexed(pairs,'blind_id')
    matrix=Counter();critical_misses=[];abstain=0
    for r in pairs:
        need(r['source']=='HUMAN_ADJUDICATED' and r['split']=='held-out','inadmissible calibration source')
        hash_pin(r['adjudicated_digest']);unit(r['blind_id'])
        truth=r['truth'];prediction=r['prediction']
        need(truth in ('PASS','FAIL') and prediction in ('PASS','FAIL','ABSTAIN') and type(r['critical'])is bool,'invalid calibration record')
        matrix[truth+'/'+prediction]+=1
        if prediction=='ABSTAIN':abstain+=1
        if truth=='FAIL' and prediction!='FAIL' and r['critical']:critical_misses.append(r['blind_id'])
    return dict(n=len(pairs),confusion=dict(matrix),abstentions=abstain,agreement=frac(matrix['PASS/PASS']+matrix['FAIL/FAIL'],len(pairs)-abstain),
                coverage=frac(len(pairs)-abstain,len(pairs)),critical_not_detected=critical_misses,
                status='BLOCKED' if not pairs else 'UNVERIFIED',automatic_approval=False)


def screen(plan, envelopes, facts, assignments=(), reviews=()):
    """Use one externally pinned slice per plan. Never include a live or unregistered attempt."""
    status = reconcile(plan, envelopes)
    slots = indexed(plan['slots'], 'id')
    eligible = {r['session']:r for r in envelopes if r['status']=='UNVERIFIED'}
    need(type(facts) is list and len(facts)==len(eligible), 'all completed receipts must be represented')
    used=set()
    groups=defaultdict(list)
    for fact in facts:
        e=fact['evidence']
        session=e['session']
        need(session in eligible and session not in used and fact['eligible'] is True, 'ineligible or repeated session')
        used.add(session)
        observed=eligible[session]
        slot=slots[observed['id']]
        need(e['trace']==observed['trace'] and e['turn']==observed['turn'] and
             e['usage']==observed['usage'] and e['tool_count']==observed['tools'], 'crossed receipt')
        draft=fact['draft']
        need(fact['assignment'].endswith('.'+slot['id']) and fact['id'].startswith(fact['assignment']+'.')
             and fact['case_id']==slot['case_id'] and fact['trial']==slot['trial_id']
             and fact['repetition']==slot['repetition'] and fact['cohort']==slot['cohort']
             and fact['skill']==slot['skill'] and fact['invocation']==slot['invocation']
             and draft['configuration']==slot['configuration'], 'wrong assignment')
        applicable=(slot['invocation']=='automatic' and slot['skill'] in slot['installed']
                    and slot['cohort']!='repeat')
        need(fact['eligible_activation'] is applicable, 'eligibility mismatch')
        rubric=fact['criteria']
        need(all(rubric['mandatory']) and rubric['checks'], 'an original required check cannot be optional')
        need(e['fixture']==draft['fixture_digest'] and e['version']==draft['skill_version'] and
             e['model']==draft['model'] and e['host']==draft['host'] and
             e['profile']==draft['permission_profile'] and draft['case_id']==slot['case_id'] and
             draft['trial_id']==slot['trial_id'] and draft['invocation']==slot['invocation'], 'draft mismatch')
        # The original pinned bundle is the trusted bridge from raw observed events to these products.
        # Every fact must bind to that same bundle. Score-only edits cannot redefine the task or receipt.
        need(e['record_binding']==digest([observed['result'],observed['evidence'],observed['execution'],
             slot['checks_sha256'],rubric,fact['objective'],fact['flags'],draft]), 'fact binding mismatch')
        groups[(slot['configuration'],slot['cohort'],slot['invocation'],slot['skill'],e['model'],e['host'],
                e['profile'],e['version'],e['tools'],e['contract'])].append(fact)
    decisions, review = admit(facts, list(reviews), list(assignments))
    report=[]
    for k,items in sorted(groups.items()):
        report.append(dict(group=list(k),metrics=summarize(items,decisions)))
    return dict(reconciliation=status,review=review,eligible=len(facts),adjudicated=len(decisions),
                groups=report,calibration=calibration([]),approval='NOT_ESTABLISHED')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle')
    parser.add_argument('bundle_sha256')
    parser.add_argument('--verified-returns', nargs=2, metavar=('PATH','SHA256'))
    args=parser.parse_args()
    block=load(args.bundle,args.bundle_sha256)
    exact_keys(block,('plan','envelopes','facts'))
    external=dict(assignments=[],reviews=[])
    if args.verified_returns:
        external=load(*args.verified_returns)
        exact_keys(external,('assignments','reviews'))
        need(type(external['assignments']) is list and type(external['reviews']) is list and
             external['assignments'] and external['reviews'],'missing signed judgments')
    print(json.dumps(screen(**block,**external),indent=2,allow_nan=False))


if __name__=='__main__':
    main()
