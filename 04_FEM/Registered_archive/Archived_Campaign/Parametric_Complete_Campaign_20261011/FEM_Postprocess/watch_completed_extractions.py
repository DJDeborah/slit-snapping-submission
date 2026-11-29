"""Finite postprocessing worker for the already-authorized 100-cell campaign.

Reads authoritative completed extractions and launches one sequential refresh
at a time. Never edits/launches solver jobs or the backend queue. It stops after
100 processed cells, a STOP_POSTPROCESS file, or its bounded deadline.
"""
from pathlib import Path
import argparse, ctypes, hashlib, json, os, subprocess, sys, time

P=Path(__file__).resolve().parent; ROOT=P.parent

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_state(x):
    path=P/'Data/POSTPROCESS_WORKER_STATE.json'
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
    os.replace(temporary,path)

def free_mb():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),
                  ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
                  ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
                  ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
                  ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
    m=MEMORYSTATUSEX();m.dwLength=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise OSError('Could not read physical memory headroom')
    return m.ullAvailPhys/1024**2

def extraction_state():
    manifest=read(ROOT/'Geometry/GRID_MANIFEST.json')
    grid_ids={c['case_id'] for c in manifest['cases']}
    signatures=[]; completed=[]
    for path in sorted((ROOT/'FEM_Results').glob('*/metadata.json')):
        try:
            m=read(path)
        except (OSError,ValueError):
            continue
        if m.get('status')!='completed_and_extracted' or not (path.parent/'fields.npz').exists():
            continue
        signatures.append((m['case_id'],sha(path),m.get('fields_npz_sha256')))
        if m['case_id'] in grid_ids:completed.append(m['case_id'])
    progress=ROOT/'FEM_Backend/QUEUE_SAFE_PROGRESS.json'
    scripts=['process_completed_fields.py','kinematic_diagnostics.py','annotate_protocol_phases.py','summarize_control_validation.py']
    token=hashlib.sha256(json.dumps(dict(extractions=signatures,queue=sha(progress) if progress.exists() else None,
        scripts=[sha(P/s) for s in scripts]),sort_keys=True).encode()).hexdigest()
    return token,len(set(completed))

def run(min_free_mb=1800.,interval=45.,deadline_hours=12.):
    start=time.time();last=None;cycles=0
    state=dict(worker_pid=os.getpid(),started_unix=start,deadline_unix=start+deadline_hours*3600,
        min_free_physical_MB=min_free_mb,interval_s=interval,
        scope='Finite postprocessing only; no solver launch or backend queue modification.')
    log=P/'Data/POSTPROCESS_WORKER_LOG.txt'
    while time.time()-start<deadline_hours*3600:
        if (P/'STOP_POSTPROCESS').exists():
            write_state(dict(state,status='stopped_by_file',updated_unix=time.time(),refresh_cycles=cycles));return
        try:
            token,count=extraction_state();headroom=free_mb()
            s=read(P/'Data/FEM_OBSERVABLES_ALL_100.json')
            observed=s['completed_grid_observable_count']
            status='waiting_extractions' if token==last else ('waiting_resources' if headroom<min_free_mb else 'refreshing')
            write_state(dict(state,status=status,updated_unix=time.time(),refresh_cycles=cycles,
                authoritative_extracted_grid_cells=count,processed_grid_cells=observed,free_physical_MB=headroom))
            if token!=last and headroom>=min_free_mb:
                with log.open('a',encoding='utf-8') as output:
                    output.write('\nRefresh started '+time.strftime('%Y-%m-%d %H:%M:%S')+'\n');output.flush()
                    result=subprocess.run([sys.executable,str(P/'refresh_incremental.py')],cwd=P,stdout=output,stderr=subprocess.STDOUT)
                if result.returncode:
                    write_state(dict(state,status='refresh_failed',updated_unix=time.time(),exit_code=result.returncode,refresh_cycles=cycles));return
                cycles+=1;last=token
                s=read(P/'Data/FEM_OBSERVABLES_ALL_100.json')
                if s['completed_grid_observable_count']==100 and not s.get('validation_errors'):
                    # All solver fields are complete; only small-JSON map sheets are rendered.
                    with log.open('a',encoding='utf-8') as output:
                        for script in ['render_current_maps.py','record_map_snapshot.py']:
                            result=subprocess.run([sys.executable,str(P/script)],cwd=P,stdout=output,stderr=subprocess.STDOUT)
                            if result.returncode:
                                write_state(dict(state,status='final_map_render_failed',updated_unix=time.time(),script=script,exit_code=result.returncode));return
                    write_state(dict(state,status='complete_100_observations_and_maps',updated_unix=time.time(),
                        processed_grid_cells=100,refresh_cycles=cycles,aggregate_sha256=sha(P/'Data/FEM_OBSERVABLES_ALL_100.json'),
                        map_manifest_sha256=sha(P/'Data/MAP_SNAPSHOT_MANIFEST.json')));return
        except Exception as e:
            write_state(dict(state,status='temporary_read_or_resource_error',updated_unix=time.time(),error=str(e),refresh_cycles=cycles))
        time.sleep(interval)
    write_state(dict(state,status='bounded_deadline_reached',updated_unix=time.time(),refresh_cycles=cycles,
        qualification='The campaign is not marked complete. Existing results and queue are preserved.'))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--min-free-mb',type=float,default=1800.)
    parser.add_argument('--interval-s',type=float,default=45.)
    parser.add_argument('--deadline-hours',type=float,default=12.)
    options=parser.parse_args()
    run(options.min_free_mb,options.interval_s,options.deadline_hours)
