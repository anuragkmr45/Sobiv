"""Sobiv offline change selection and plan reconciliation. Never launches sessions or approves a release."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

REQUIRED = frozenset(('model','provider','agent','host','effort','runtime','permission',
                      'tools','instructions','fixture','prompt','contract','catalog',
                      'dependencies','recording'))
KINDS = REQUIRED | {'skill','resource','helper','context','memory','profile','workflow','policy','budget'}
SLOT = frozenset(('id','case_id','skill','repetition','trial_id','configuration','cohort','invocation',
                  'installed','needs','checks_sha256','grader_sha256','analysis_sha256'))
RECEIPT = frozenset(('id','execution','status','submitted','session','turn','trace','result','evidence','tools','usage'))
METERS = frozenset(('inputTokens','outputTokens','totalTokens','cachedInputTokens','reasoningOutputTokens',
                    'cacheWriteInputTokens'))


def need(ok, why):
    if not ok:
        raise ValueError(why)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(encoded(value))


def hashed(pin):
    need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin), 'invalid SHA-256')


def label(name):
    need(type(name) is str and re.fullmatch('[A-Za-z0-9][A-Za-z0-9./_+-]{0,239}',name)
         and '..' not in name and '//' not in name, 'invalid identifier')


def mapping(value, keys):
    need(type(value) is dict and set(value)==set(keys), 'missing or unexpected field')


def labels(value):
    need(type(value) is list and len(value)<=4096, 'invalid dependency list')
    for name in value:
        label(name)
    need(len(set(value))==len(value), 'duplicate link')


def pairs(entries):
    result = {}
    for name, value in entries:
        need(name not in result,'duplicate JSON property')
        result[name] = value
    return result


def finite(token):
    n = float(token)
    need(math.isfinite(n),'nonfinite number')
    return n


def load(path, pin):
    """The host must obtain pins independently. No path is taken from a submitted row."""
    hashed(pin)
    p = Path(path).absolute()
    need(p.resolve(strict=True)==p, 'linked input')
    before = p.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=64_000_000, 'invalid input')
    fd = os.open(p, os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0) | getattr(os,'O_BINARY',0))
    with os.fdopen(fd,'rb') as f:
        st = os.fstat(f.fileno())
        need(os.path.samestat(st,before) and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'input changed')
        raw = f.read(64_000_001)
    need(len(raw)==before.st_size and sha(raw)==pin,'input digest mismatch')
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=finite,parse_float=finite)
    except RecursionError as exc:
        raise ValueError('input nesting limit') from exc


def fingerprints(plan):
    """Resolve the transitive contract per slot. Unknowns stop reuse."""
    mapping(plan,('format','components','slots'))
    components,slots = plan['components'],plan['slots']
    need(type(plan['format']) is int and plan['format']==1 and type(components) is dict
         and 1<=len(components)<=20000 and type(slots) is list and 1<=len(slots)<=20000,
         'unknown or empty contract')
    for name,node in components.items():
        label(name)
        mapping(node,('kind','sha256','requires'))
        need(type(node['kind']) is str and node['kind'] in KINDS,'unknown component')
        hashed(node['sha256'])
        labels(node['requires'])
    used=set()
    issued={}
    visits=0
    def expand(name,current,stack):
        nonlocal visits
        visits+=1
        need(visits<=2_000_000 and len(stack)<80,'dependency bound')
        need(name in components and name not in stack,'unresolved or cyclic prerequisite')
        if name in current:
            return
        item=components[name]
        current[name]=digest([item['kind'],item['sha256'],sorted(item['requires'])])
        used.add(name)
        for child in item['requires']:
            expand(child,current,stack+(name,))
    for slot in slots:
        mapping(slot,SLOT)
        for k in ('id','case_id','skill','trial_id','cohort','invocation','configuration'):
            label(slot[k])
        key=slot['id']
        need(key not in issued and type(slot['repetition']) is int and slot['repetition']>0,'duplicate slot or invalid repetition')
        need(slot['configuration'] in ('none','v2','v3') and slot['invocation'] in ('automatic','explicit'),'unknown profile')
        labels(slot['installed'])
        labels(slot['needs'])
        need((slot['configuration']=='none')==(not slot['installed']),'inconsistent installation')
        if slot['invocation']=='explicit':
            need(slot['skill'] in slot['installed'],'missing explicitly requested package')
        for k in ('checks_sha256','grader_sha256','analysis_sha256'):
            hashed(slot[k])
        closure={}
        for name in slot['needs']:
            expand(name,closure,())
        kinds=Counter(components[n]['kind'] for n in closure)
        need(REQUIRED<=kinds.keys() and kinds['skill']==len(slot['installed']),'incomplete execution contract')
        identity={k:slot[k] for k in ('id','case_id','skill','trial_id','repetition','configuration','cohort','invocation')}
        identity['installed']=sorted(slot['installed'])
        issued[key]=dict(execution=digest([identity,closure]),components=closure,identity=digest(identity),
                         grade=digest([slot['checks_sha256'],slot['grader_sha256']]),analysis=slot['analysis_sha256'])
    need(used==components.keys(),'unmapped component')
    return issued


def impact(before, after):
    """Reuse is a candidate only. The original eligible receipt and matching decision are still required."""
    a,b=fingerprints(before),fingerprints(after)
    out=dict(new_exposure=[],regrade=[],reanalyze=[],unchanged=[],retired=sorted(a.keys()-b.keys()),
             why={},launch_authorized=False,fresh_observations=0)
    for key,right in b.items():
        left=a.get(key)
        why=[]
        if not left:
            why.append('new slot')
        elif left['execution']!=right['execution']:
            if left['identity']!=right['identity']:
                why.append('slot identity')
            l,r=left['components'],right['components']
            why.extend(sorted(n for n in l.keys()|r.keys() if l.get(n)!=r.get(n)))
        if why:
            out['new_exposure'].append(key)
        else:
            if left['grade']!=right['grade']:
                out['regrade'].append(key)
                why.append('grading')
            if left['analysis']!=right['analysis'] or left['grade']!=right['grade']:
                out['reanalyze'].append(key)
                why.append('analysis')
            if not why:
                out['unchanged'].append(key)
        out['why'][key]=why
    return out


def meter(usage):
    if usage is None:
        return
    need(type(usage) is dict and {'inputTokens','outputTokens','totalTokens'}<=usage.keys()<=METERS
         and all(type(v) is int and v>=0 for v in usage.values()),'invalid meter')
    need(usage['inputTokens']+usage['outputTokens']==usage['totalTokens'],'usage addition')
    for subset,parent in [('cachedInputTokens','inputTokens'),('cacheWriteInputTokens','inputTokens'),
                          ('reasoningOutputTokens','outputTokens')]:
        need(usage.get(subset,0)<=usage[parent],'subset exceeds usage')


def reconcile(plan, receipts):
    """Check custody of already validated envelopes. No automatic inference of a task pass."""
    declared=fingerprints(plan)
    need(type(receipts) is list and len(receipts)<=len(declared),'extra observations')
    ids={k:set() for k in ('session','turn','trace','result','evidence')}
    status={k:'NOT_RUN' for k in declared}
    missing=[]
    for r in receipts:
        mapping(r,RECEIPT)
        key=r['id']
        label(key)
        need(key in declared and status[key]=='NOT_RUN','wrong or duplicate slot')
        need(r['execution']==declared[key]['execution'],'exposure drift')
        need(type(r['submitted']) is bool and r['status'] in ('UNVERIFIED','BLOCKED','FAIL','INVALID'),'unknown or self-approved status')
        complete=r['status']=='UNVERIFIED'
        need(not complete or r['submitted'],'completion without submission')
        need(r['submitted'] or (r['turn'] is None and r['usage'] is None and r['tools'] is None),'action before submission')
        for k,seen in ids.items():
            v=r[k]
            if v is None:
                need(not complete and k!='result' and not (r['submitted'] and k=='session'),'missing identity')
                continue
            if k in ('turn','session'):
                label(v)
            else:
                hashed(v)
            need(v not in seen,'duplicate '+k)
            seen.add(v)
        need((not complete and r['tools'] is None) or type(r['tools']) is int and r['tools']>=0,'invalid tool count')
        meter(r['usage'])
        if r['submitted'] and r['usage'] is None:
            missing.append(key)
        status[key]=r['status']
    return dict(slots=status,counts=dict(Counter(status.values())),missing_usage=missing,
                complete=all(k=='UNVERIFIED' for k in status.values()),new_executions=0,
                approval='NOT_ESTABLISHED',limitations=['Completeness describes captured slots only. Verify original artifacts, signatures, eligibility and semantics independently.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('impact','reconcile'))
    for name in ('plan','plan_sha256','second','second_sha256'):
        parser.add_argument(name)
    args=parser.parse_args()
    first=load(args.plan,args.plan_sha256)
    other=load(args.second,args.second_sha256)
    result=(impact if args.operation=='impact' else reconcile)(first,other)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
