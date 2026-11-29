from pathlib import Path
import json,time,hashlib
ROOT=Path(__file__).resolve().parents[1]
RUN=Path('F:/codex-home%/abaqus-runs/parametric_complete_20261011')
rows=[]
for p in RUN.glob('*/P*/REGISTRATION.json'):
    j=json.loads(p.read_text());folder=p.parent;sta=folder/(j['job']+'.sta');log=folder/'LAUNCHER.log'
    success=sta.exists() and 'COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace').upper()
    s=log.read_text(errors='replace').lower() if log.exists() else ''
    failure=None
    if not success and 'analysis exited with errors' in s:
        if 'failed to obtain memory' in s or 'memory allocation' in s:failure='infrastructure_memory_failure'
        elif 'os error code' in s or 'unhandled exception' in s:failure='infrastructure_runtime_exception'
        elif "can't parse" in s:failure='infrastructure_launcher_failure'
        else:failure='unresolved_solver_failure'
    rows.append({'case_id':j['case_id'],'job':j['job'],'directory':str(folder),'input_sha256':j['input_sha256'],'completed_successfully':success,'failure_class':failure,'log':str(log),'lck_exists':(folder/(j['job']+'.lck')).exists()})
d={'updated_unix':time.time(),'attempts':rows,'scope':'All isolated job attempts, including archived infrastructure failures; completed primary result metadata takes precedence over earlier failed attempts. Numerical/solver failures are not physical no-event observations.'}
p=ROOT/'FEM_Backend/ATTEMPT_AUDIT.json';q=p.with_suffix('.tmp');q.write_text(json.dumps(d,indent=2),encoding='utf-8');q.replace(p)
print('Audited attempts',len(rows),'completed',sum(r['completed_successfully'] for r in rows),'failed',sum(r['failure_class'] is not None for r in rows))
