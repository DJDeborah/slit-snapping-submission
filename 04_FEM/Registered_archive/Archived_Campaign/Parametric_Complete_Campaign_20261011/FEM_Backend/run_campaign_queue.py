from pathlib import Path
import json,time,subprocess,concurrent.futures,threading,os,hashlib,argparse,psutil,shutil
from resource_guard import memory_headroom

ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--safe',action='store_true');ap.add_argument('--workers',type=int,default=1);ap.add_argument('--global-solver-limit',type=int,default=2);ap.add_argument('--min-free-mb',type=int,default=1800);ap.add_argument('--min-free-commit-mb',type=int,default=1000);args=ap.parse_args()
JOBS=json.loads((ROOT/('FEM_Backend/JOBS_SAFE_MANIFEST.json' if args.safe else 'FEM_Backend/JOBS_MANIFEST.json')).read_text())['jobs']
ABA=Path('D:/Program Files/Dassault Systemes/SIMULIA/Commands/abaqus.bat')
EXTRACT=ROOT/'FEM_Backend/extract_campaign_odb.py'
STATE=ROOT/('FEM_Backend/QUEUE_SAFE_PROGRESS.json' if args.safe else 'FEM_Backend/QUEUE_PROGRESS.json');LOCK=threading.Lock();STARTLOCK=threading.Lock()
state={'started_unix':time.time(),'pid':os.getpid(),'workers':args.workers,'grid_target':100,'source_controls_target':5,'jobs':{j['case_id']:{'status':'queued','family':j['family'],'control':j['control']} for j in JOBS}}
def update(cid,**kw):
    with LOCK:
        state['jobs'][cid].update(kw);state['updated_unix']=time.time()
        counts={}
        for v in state['jobs'].values():counts[v['status']]=counts.get(v['status'],0)+1
        state['counts']=counts;temp=STATE.with_suffix('.tmp');temp.write_text(json.dumps(state,indent=2),encoding='utf-8');temp.replace(STATE)

def classify_failure(folder,j):
    paths=[folder/'LAUNCHER.log',folder/(j['job']+'.msg'),folder/(j['job']+'.dat')]
    s='\n'.join(p.read_text(errors='replace')[-200000:] for p in paths if p.exists()).lower()
    if 'failed to obtain memory' in s or 'memory allocation' in s:return 'infrastructure_memory_failure'
    if 'os error code' in s or 'unhandled exception' in s:return 'infrastructure_runtime_exception'
    if 'license' in s and ('unable' in s or 'failed' in s or "can't parse" in s):return 'infrastructure_license_failure'
    if 'too many attempts' in s or 'time increment required is less' in s:return 'numerical_convergence_failure'
    if 'input file processor' in s and 'analysis exited with errors' in s:return 'unresolved_input_processor_failure'
    return 'unresolved_solver_failure'
def run(j):
    cid=j['case_id'];folder=Path(j['directory']);meta=Path(j['result_dir'])/'metadata.json'
    if meta.exists():
        m=json.loads(meta.read_text());
        if m.get('status')=='completed_and_extracted' and m.get('input_sha256')==j['input_sha256']:
            update(cid,status='completed',reused=True);return
    sta=Path(j['sta']);lockpath=Path(j['odb']).with_suffix('.lck')
    if lockpath.exists():
        update(cid,status='waiting_existing_solver',job=j['job'])
        while lockpath.exists():
            owners=[]
            for p in psutil.process_iter(['name']):
                if (p.info['name'] or '').lower() in ['standard.exe','pre.exe']:
                    try:
                        command=p.cmdline()
                        # Standard's cwd is its temporary scratch directory.
                        # Match the registered job and input/output directory instead.
                        jobmatch=any(str(a).lower()==j['job'].lower() for a in command)
                        foldermatch=any(os.path.normcase(str(a))==os.path.normcase(str(folder)) for a in command)
                        if jobmatch and foldermatch:owners.append(p.pid)
                    except (psutil.AccessDenied,psutil.NoSuchProcess):pass
            if not owners:
                update(cid,status='stale_solver_lock_needs_retry',directory=str(folder));return
            time.sleep(2)
    success=sta.exists() and 'COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace').upper()
    began=time.time();update(cid,status='running',started_unix=began,job=j['job'],directory=j['directory'])
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP) if os.name=='nt' else 0
    if not success:
        with (folder/'LAUNCHER.log').open('w',encoding='utf-8') as f:
            with STARTLOCK:
                while True:
                    headroom=memory_headroom()
                    solver_count=sum((p.info['name'] or '').lower()=='standard.exe' for p in psutil.process_iter(['name']))
                    enough_commit=headroom['free_commit_mb'] is None or headroom['free_commit_mb']>=args.min_free_commit_mb
                    if solver_count<args.global_solver_limit and headroom['free_physical_mb']>=args.min_free_mb and enough_commit:break
                    update(cid,status='waiting_resources',resource_headroom=headroom);time.sleep(2)
                update(cid,status='running',launch_resource_headroom=headroom)
                command=[str(ABA),'job='+j['job'],'input='+j['job']+'.inp','cpus='+str(j['cpus']),'mp_mode='+j.get('mp_mode','threads'),'memory='+j['memory']]
                if j.get('scratch'):
                    Path(j['scratch']).mkdir(parents=True,exist_ok=True)
                    command.append('scratch='+j['scratch'])
                command.append('interactive')
                proc=subprocess.Popen(command,cwd=str(folder),stdout=f,stderr=subprocess.STDOUT,creationflags=flags)
                # Serialize license/preprocessor startup, then allow solver overlap.
                starttime=time.monotonic()
                while proc.poll() is None and time.monotonic()-starttime<100:
                    log=(folder/'LAUNCHER.log').read_text(errors='replace')
                    if 'Run standard.exe' in log:break
                    time.sleep(.5)
            returncode=proc.wait()
        success=sta.exists() and 'COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace').upper()
        if not success:
            update(cid,status='solver_failed',failure_class=classify_failure(folder,j),launcher_exit=returncode,elapsed_s=time.time()-began);print('FAILED',cid,flush=True);return
    update(cid,status='extracting',solver_elapsed_s=time.time()-began)
    while True:
        headroom=memory_headroom()
        if headroom['free_commit_mb'] is None or headroom['free_commit_mb']>=500:break
        update(cid,status='waiting_extraction_resources',resource_headroom=headroom);time.sleep(2)
    with (folder/'EXTRACTION.log').open('w',encoding='utf-8') as f:
        p=subprocess.run([str(ABA),'python',str(EXTRACT),str(folder/'REGISTRATION.json')],cwd=str(folder),stdout=f,stderr=subprocess.STDOUT,creationflags=flags)
    if p.returncode or not meta.exists():update(cid,status='extraction_failed',extract_exit=p.returncode);print('EXTRACTION_FAILED',cid,flush=True);return
    update(cid,status='completed',elapsed_s=time.time()-began,result_dir=j['result_dir']);print('COMPLETED',cid,'%.1fs'%(time.time()-began),flush=True)

update(JOBS[0]['case_id'])
print('Registered queue started',len(JOBS),'jobs,',args.workers,'workers; solver resources registered per job',flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
    futures={pool.submit(run,j):j for j in JOBS}
    for fut in concurrent.futures.as_completed(futures):
        j=futures[fut]
        try:fut.result()
        except Exception as e:update(j['case_id'],status='runner_exception',error=str(e));print('RUNNER_ERROR',j['case_id'],str(e),flush=True)
state['ended_unix']=time.time();update(JOBS[0]['case_id']);print('QUEUE_FINISHED',json.dumps(state['counts']),flush=True)
