"""Fresh process per scientific sheet/sequence, with bounded resource waits."""
from pathlib import Path
import json,os,subprocess,sys,time
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'FEM_Backend'))
from resource_guard import memory_headroom
state={'status':'running','pid':os.getpid(),'started_unix':time.time(),'completed':[],'failures':[]}
state_path=P/'QA/DELIVERY_EXPORT_PROGRESS.json'
def save():
    state['updated_unix']=time.time();state_path.parent.mkdir(exist_ok=True)
    tmp=state_path.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2));tmp.replace(state_path)
def command(label,args):
    for attempt in range(2):
        while True:
            h=memory_headroom()
            if h['free_physical_mb']>=850 and (h['free_commit_mb'] is None or h['free_commit_mb']>=1200):break
            state.update(active=label,resource_headroom=h);save();time.sleep(3)
        state.update(active=label,attempt=attempt+1,resource_headroom=h);save()
        env=os.environ.copy();env.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        result=subprocess.run([sys.executable,*args],cwd=str(P),env=env)
        if result.returncode==0:
            state['completed'].append(label);save();print('EXPORT_DONE',label,flush=True);return
        if attempt==0:time.sleep(3)
    state['failures'].append(label);save();raise SystemExit('Export failed: '+label)
save()
for family in ['N2_RR','N2_RL','N3_S1','N3_S2','N3_S3']:
    for plane in ['Width_Gap','Position_Gap']:
        command(family+'_'+plane,[str(P/'render_current_maps.py'),'--family',family,'--plane',plane])
command('map_snapshot',[str(P/'record_map_snapshot.py')])
selection=json.loads((P/'Data/FINAL_SEQUENCE_SELECTION.json').read_text())
for cid in selection['selected_cases']:
    args=[str(P/'render_selected_fields.py'),'--case',cid]
    if cid not in selection['LE_cases']:args.append('--no-le')
    command(cid,args)
command('summary_writing',[str(P/'build_results_summary.py')])
state.update(status='complete',ended_unix=time.time(),active=None);save()
print('Scientific delivery export complete',len(state['completed']),flush=True)
