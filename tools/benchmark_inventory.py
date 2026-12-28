#!/usr/bin/env python3
"""Sobiv synthetic inventory benchmark. Creates and removes its own disposable directory."""
import argparse, json, pathlib, subprocess, tempfile, time, sys, platform, os
import agentkit as a
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--files',type=int,default=20000);args=p.parse_args()
if not 100<=args.files<=100000:sys.exit('choose 100–100000 files')
with tempfile.TemporaryDirectory(prefix='sobiv-scale-') as t:
    root=pathlib.Path(t);count=80
    for i in range(count):
        d=root/'packages'/f'p{i:02d}'/'build';d.mkdir(parents=True)
        (d.parent/'package.json').write_text(json.dumps({'name':f'p{i:02d}'}))
    for i in range(args.files):
        (root/'packages'/f'p{i%count:02d}'/'build'/f'file-{i:06d}.txt').write_text('synthetic\n')
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
    for cmd in (['init','-q'],['add','-A']):subprocess.run(['git','-c','core.hooksPath='+os.devnull,'-C',t,*cmd],env=env,check=True,capture_output=True,timeout=120)
    before=time.perf_counter();inv=a.inventory(root);elapsed=time.perf_counter()-before
    before=time.perf_counter();mods=a.modules(root,inv);module_elapsed=time.perf_counter()-before
    full_bytes=len(json.dumps(inv,ensure_ascii=True).encode());summary={k:v for k,v in inv.items() if k!='files'};summary['file_records_omitted']=len(inv['files'])
    print(json.dumps({'kind':'synthetic_inventory_benchmark','environment':platform.platform(),'python':platform.python_version(),'synthetic_files':args.files,'manifest_count':count,'expected_paths':args.files+count,'observed_paths':len(inv['files']),'inventory_complete':inv['complete'],'candidate_modules':len(mods['candidates']),'inventory_seconds':round(elapsed,3),'module_discovery_seconds':round(module_elapsed,3),'full_json_bytes_compact':full_bytes,'summary_json_bytes_compact':len(json.dumps(summary,ensure_ascii=True).encode()),'limitations':'One local metadata run, unborn Git index; not agent tokens, model accuracy, semantic code coverage or production performance.'},indent=2))
