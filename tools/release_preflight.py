#!/usr/bin/env python3
"""Sobiv read-only candidate preflight. Optional explicit, previously reviewed skills-ref executable only."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path
import agentkit as a

ROOT=Path(__file__).resolve().parents[1]
NAMES=('bootstrap-project-context','explore-codebase','trace-flow','plan-change','review-change','verify-change','refresh-context')

PROFILE='portable-seven/1'
RESOURCES={'bootstrap-project-context':'assets/guide.md','explore-codebase':'references/discovery.md',
           'plan-change':'references/risk.md','verify-change':'assets/verification.md'}


def exact_directory(directory, names):
    if not directory.is_dir():
        return False
    found=set()
    for p in directory.iterdir():
        if p.name not in names or a.link_boundary(p):
            return False
        found.add(p.name)
    return found==names


def registry_errors(root):
    """Check identity against the release inventory before any integration runs."""
    errors=[]
    try:
        root=a.rootpath(root)
        version=a.read(root,'VERSION').strip()
        registry=a.read_json(root,'governance/registry.json')
        if set(registry)!={'release','profile','production_approved','skills'} or registry['profile']!=PROFILE:
            return ['unexpected release profile']
        rows=registry['skills']
        if version!=a.VERSION or registry['release']!=version:
            errors.append('tool, VERSION and registry release differ')
        if '-rc' in version and (registry.get('production_approved') is not False
                                or any(item.get('status')!='CANDIDATE_ONLY' for item in rows)):
            errors.append('candidate registry must explicitly withhold production approval')
        names=[item['id'] for item in rows]
        if sorted(names)!=sorted(NAMES):
            return errors+['registry must contain each release skill once']
        directory=a.safe(root,'skills')
        if not exact_directory(directory,set(NAMES)):
            return errors+['unexpected skills directory entries']
        for item in rows:
            name=item['id']
            folder=a.safe(root,'skills/'+name)
            expected=item['file_sha256']
            resource=RESOURCES.get(name)
            keys={'SKILL.md'}
            members={'SKILL.md'}
            if resource:
                keys.add(resource)
                below,leaf=resource.split('/')
                members.add(below)
            if (not isinstance(expected,dict) or set(expected)!=keys or not exact_directory(folder,members)
                    or resource and not exact_directory(a.safe(folder,below),{leaf})):
                errors.append(name+' member list mismatch')
                continue
            for key in sorted(keys):
                data=a.read_bytes(root,'skills/'+name+'/'+key)
                if hashlib.sha256(data).hexdigest()!=expected[key]:
                    errors.append(name+' member digest mismatch: '+key)
            meta,_=a.yaml_header(a.read(root,'skills/'+name+'/SKILL.md'))
            if meta.get('name')!=name:
                errors.append(name+' identity mismatch')
            if item['version']!=version or meta.get('metadata',{}).get('version')!=version:
                errors.append(name+' version mismatch')
    except (AttributeError,KeyError,ValueError,OSError,TypeError,RecursionError):
        errors.append('invalid or inaccessible release metadata')
    return errors

def preflight(validator=None):
    integrity=registry_errors(ROOT)
    skillroot=ROOT/'skills'
    # Never treat a rejected skills directory as a fresh trusted scan root.
    inventory=None if integrity else a.inventory(skillroot,force_fs=True)
    if inventory is None or not inventory['complete']:
        reason='release integrity check failed' if integrity else 'skill inventory incomplete'
        profile=a.result('validate-guidance',skills=[],scanned=[],inventory_complete=False,
                         errors=[{'path':'skills','reason':reason}],warnings=[],
                         limitations=['Document validation was withheld.'])
    else:
        profile=a.check_docs(skillroot,inventory,[n+'/SKILL.md' for n in NAMES])
        found={Path(p).parent.name for p in profile['skills']}
        if found!=set(NAMES):profile['errors'].append({'path':'skills','reason':'unexpected or missing skill names'})
    official={'status':'NOT_RUN','reason':'supply explicit reviewed official executable using --skills-ref','results':[]}
    if integrity or profile['errors']:
        official['reason']='resolve integrity and local validation errors before invoking external tools'
    elif validator is not None:
        path=Path(validator)
        if not path.is_absolute() or not path.is_file():raise ValueError('validator must be an existing absolute executable path')
        env={k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','HOME','USERPROFILE','LANG','LC_ALL','TMP','TEMP','TMPDIR','PATHEXT'}}
        # Operator must separately verify source/provenance and run in a restricted environment.
        for n in NAMES:
            try:
                q=subprocess.run([str(path),'validate',str(skillroot/n)],stdin=subprocess.DEVNULL,capture_output=True,timeout=30,env=env,check=False)
                official['results'].append({'skill':n,'exit_code':q.returncode,'stdout':q.stdout[:16000].decode('utf-8','replace'),'stderr':q.stderr[:16000].decode('utf-8','replace')})
            except (OSError,subprocess.TimeoutExpired) as e:official['results'].append({'skill':n,'error':type(e).__name__})
        official['status']='EXECUTED_ALL_ZERO' if all(x.get('exit_code')==0 for x in official['results']) else 'FAILED_OR_INCOMPLETE'
        official['reason']='Execution result only; operator must establish executable provenance. Reference validator is not a production security certification.'
    return {'registry_errors':integrity,'release':a.VERSION,'os':platform.system(),'python':platform.python_version(),'platform':platform.platform(),'available_commands':{n:bool(shutil.which(n)) for n in ('git','node','codex','claude','copilot','gh','skills-ref')},'local_profile':profile,'official_reference_validator':official,'production_approval':False,'limitations':['PATH detection only, not version, login, runtime or host behavior verification. No agent commands or credentials accessed.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--skills-ref',help='absolute path to pre-reviewed official skills-ref executable; never downloaded automatically');args=p.parse_args()
    try:
        out=preflight(args.skills_ref);print(json.dumps(out,indent=2,ensure_ascii=True));return 1 if out['registry_errors'] or out['local_profile']['errors'] or out['official_reference_validator']['status']=='FAILED_OR_INCOMPLETE' else 0
    except (ValueError,OSError,ImportError) as e:print(json.dumps({'error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
