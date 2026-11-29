from pathlib import Path
import json,hashlib,copy,shutil
ROOT=Path(__file__).resolve().parents[1]
old=json.loads((ROOT/'FEM_Backend/JOBS_MANIFEST.json').read_text())
current=json.loads((ROOT/'Geometry/GRID_MANIFEST.json').read_text())
by={c['case_id']:c for c in current['cases']}
run=Path('F:/codex-home%/abaqus-runs/parametric_complete_20261011/GRID_SAFE')
jobs=[]
for previous in old['jobs']:
    j=copy.deepcopy(previous);name='PS_'+j['case_id'];folder=run/name;folder.mkdir(parents=True,exist_ok=True);inp=folder/(name+'.inp')
    shutil.copyfile(previous['input'],inp)
    if j['case_id'] in by:j['geometry']=by[j['case_id']]
    j.update(job=name,input=str(inp),directory=str(folder),odb=str(folder/(name+'.odb')),sta=str(folder/(name+'.sta')),cpus=2,memory='400mb',
        previous_infrastructure_attempt=previous['directory'])
    assert hashlib.sha256(inp.read_bytes()).hexdigest()==previous['input_sha256']
    (folder/'REGISTRATION.json').write_text(json.dumps(j,indent=2),encoding='utf-8');jobs.append(j)
safe=dict(old,jobs=jobs,run_root=str(run),geometry_manifest_sha256=hashlib.sha256((ROOT/'Geometry/GRID_MANIFEST.json').read_bytes()).hexdigest(),
    resource_policy='One Standard solver at a time, cpus=2 mp_mode=threads memory=400mb; preserve all failed infrastructure attempts')
(ROOT/'FEM_Backend/JOBS_SAFE_MANIFEST.json').write_text(json.dumps(safe,indent=2),encoding='utf-8')
print('Prepared safe isolated retry folders',len(jobs))
