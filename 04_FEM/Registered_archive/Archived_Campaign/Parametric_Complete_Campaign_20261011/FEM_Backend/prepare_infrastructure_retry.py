"""Retry only the current infrastructure failures without changing input bytes."""
from pathlib import Path
import argparse, copy, hashlib, json, shutil
ROOT=Path(__file__).resolve().parents[1]
BACK=ROOT/'FEM_Backend'
ap=argparse.ArgumentParser()
ap.add_argument('--prefix',required=True)
ap.add_argument('--run-root',required=True)
ap.add_argument('--scratch',required=True)
ap.add_argument('--memory',default=None)
ap.add_argument('--mp-mode',choices=['threads','mpi'],default=None)
args=ap.parse_args()
mp=BACK/'JOBS_SAFE_MANIFEST.json'
manifest=json.loads(mp.read_text())
state=json.loads((BACK/'QUEUE_SAFE_PROGRESS.json').read_text())
targets={cid for cid,r in state['jobs'].items() if r['status']=='solver_failed' and r.get('failure_class','').startswith('infrastructure_')}
if not targets:raise RuntimeError('No registered infrastructure failures')
snapshot=BACK/('QUEUE_BEFORE_'+args.prefix+'_SNAPSHOT.json')
if snapshot.exists():raise RuntimeError('Retry snapshot already exists')
shutil.copy2(BACK/'QUEUE_SAFE_PROGRESS.json',snapshot)
shutil.copy2(mp,BACK/('JOBS_BEFORE_'+args.prefix+'_SNAPSHOT.json'))
audit=[]
for i,old in enumerate(manifest['jobs']):
    if old['case_id'] not in targets:continue
    data=Path(old['input']).read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    assert sha==old['input_sha256']
    new=copy.deepcopy(old)
    new['job']=args.prefix+'_'+old['case_id']
    folder=Path(args.run_root)/new['job']
    if folder.exists():raise RuntimeError('Retry directory exists')
    folder.mkdir(parents=True)
    new['directory']=str(folder)
    for key,suffix in [('input','.inp'),('sta','.sta'),('odb','.odb')]:new[key]=str(folder/(new['job']+suffix))
    new['scratch']=str(Path(args.scratch).resolve())
    if args.memory:new['memory']=args.memory
    if args.mp_mode:new['mp_mode']=args.mp_mode
    new['previous_infrastructure_attempt']=old['directory']
    new['retry_definition']='Identical input SHA, physics, geometry and protocol; isolated directory and explicit local scratch; resource-gated single CPU.'
    Path(new['input']).write_bytes(data)
    (folder/'REGISTRATION.json').write_text(json.dumps(new,indent=2),encoding='utf-8')
    manifest['jobs'][i]=new
    audit.append({'case_id':new['case_id'],'directory':str(folder),'scratch':new['scratch'],'input_sha256':sha,'previous_attempt':old['directory']})
manifest['current_infrastructure_retry']=audit
tmp=mp.with_suffix('.tmp');tmp.write_text(json.dumps(manifest,indent=2),encoding='utf-8');tmp.replace(mp)
(BACK/(args.prefix+'_RETRY_REGISTRATION.json')).write_text(json.dumps(audit,indent=2),encoding='utf-8')
print(json.dumps(audit,indent=2))
