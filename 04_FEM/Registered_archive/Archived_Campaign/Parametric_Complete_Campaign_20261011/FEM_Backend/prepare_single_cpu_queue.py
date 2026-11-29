from pathlib import Path
import json,copy,hashlib,shutil

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'FEM_Backend/JOBS_SAFE_MANIFEST.json'
old=json.loads(path.read_text())
archive=ROOT/'FEM_Backend/JOBS_SAFE_2CPU_ARCHIVE.json'
if not archive.exists():shutil.copyfile(path,archive)
run=Path('F:/codex-home%/abaqus-runs/parametric_complete_20261011/GRID_SINGLE_CPU')
jobs=[]
for previous in old['jobs']:
    j=copy.deepcopy(previous)
    if j['control']:
        g=j['geometry'];g['g0_native_mm']=g['g0_physical_mm']/g['physical_scale']
        # A source control is the archived source mesh, not a morphed grid mesh.
        g['model_path']=None;g['model_sha256']=None
        g['geometry_control_registration']='Byte-identical archived source_native.inp; no grid morph'
        meta=Path(j['result_dir'])/'metadata.json'
        if meta.exists():
            m=json.loads(meta.read_text());m['geometry_registration']=g
            # The full registration uses the same field name as the extractor.
            if 'geometry' in m:m['geometry']=g
            meta.write_text(json.dumps(m,indent=2),encoding='utf-8')
    meta=Path(j['result_dir'])/'metadata.json'
    completed=False
    if meta.exists():
        m=json.loads(meta.read_text());completed=m.get('status')=='completed_and_extracted' and m.get('input_sha256')==j['input_sha256']
    if not completed:
        name='P1_'+j['case_id'];folder=run/name;folder.mkdir(parents=True,exist_ok=True)
        inp=folder/(name+'.inp')
        shutil.copyfile(previous['input'],inp)
        assert hashlib.sha256(inp.read_bytes()).hexdigest()==j['input_sha256']
        j.update(job=name,input=str(inp),directory=str(folder),odb=str(folder/(name+'.odb')),sta=str(folder/(name+'.sta')),
                 cpus=1,memory='400mb',previous_infrastructure_attempt=previous['directory'])
        (folder/'REGISTRATION.json').write_text(json.dumps(j,indent=2),encoding='utf-8')
    jobs.append(j)
safe=dict(old,jobs=jobs,run_root=str(run),resource_policy='At most two global Standard solvers; one CPU per new campaign solver; memory=400mb; serialized preprocessor launch; 1800MB free RAM gate. Completed runs retained.')
path.write_text(json.dumps(safe,indent=2),encoding='utf-8')
print('Prepared single-CPU safe queue',len(jobs),'jobs, completed retained',sum((Path(j['result_dir'])/'metadata.json').exists() for j in jobs))
