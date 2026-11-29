from pathlib import Path
import json,re,hashlib,copy
from prepare_continuum_backend import prepare

ROOT=Path(__file__).resolve().parents[1]
RUN=Path('F:/codex-home%/abaqus-runs/parametric_complete_20261011/GRID')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def n2_input(c,dest,control=False):
    src=Path(c['inp_path']);text=src.read_text(encoding='utf-8-sig')
    if not control:
        text=re.sub(r'(\*Dynamic[^\n]*\n)([^\n]+)',lambda m:m.group(1)+', '.join(m.group(2).split(',')[:3])+', 0.08',text,flags=re.I)
        text=re.sub(r'\*Output,\s*field[^\n]*','*Output, field, frequency=1',text,flags=re.I)
    dest.write_text(text,encoding='utf-8')
    return {'solver':'Abaqus Standard source transient fidelity alpha=-0.05','duration_s':15.,'max_dt_s':.02 if control else .08,'final_U_native_mm':24.2,
      'field_output':'every accepted increment; no output timestep restriction',
      'material_geometry_contact_source_loading_unchanged':True,
      'adaptive_increment_change':'Grid max_dt=.08s vs source .02s; source controls unchanged; selected cells will be refined if unresolved event brackets require it'}

d=json.loads((ROOT/'Geometry/GRID_MANIFEST.json').read_text())
cases=list(d['cases'])
for src in d['source_controls']:
    c=copy.deepcopy(next(v for v in cases if v['family']==src['family']))
    c.update(src);c['case_id']=src['family']+'_SOURCE_CTRL';c['group_membership']=['source_control'];c['position_physical_mm']=0.;c['g0_physical_mm']=src['g0_physical_nominal_mm'];cases.append(c)
jobs=[]
for c in cases:
    job='PC_'+c['case_id'];folder=RUN/job;folder.mkdir(parents=True,exist_ok=True);dest=folder/(job+'.inp')
    control='source_control' in c['group_membership']
    if c['family'].startswith('N3'):
        br=prepare(c['inp_path'],dest,scale=c['physical_scale'],duration=6.,max_dt=.10,contact='global')
    else:br=n2_input(c,dest,control)
    j={'job':job,'case_id':c['case_id'],'family':c['family'],'source_geometry_input':c['inp_path'],'source_geometry_sha256':sha(c['inp_path']),
        'input':str(dest),'input_sha256':sha(dest),'directory':str(folder),'odb':str(folder/(job+'.odb')),'sta':str(folder/(job+'.sta')),
        'result_dir':str(ROOT/'FEM_Results'/c['case_id']),'geometry':c,'backend':br,'cpus':1,'memory':'1200mb','control':control}
    (folder/'REGISTRATION.json').write_text(json.dumps(j,indent=2),encoding='utf-8');jobs.append(j)
# Controls first, followed by interleaved families, so every map develops together.
ordered=[j for j in jobs if j['control']]
grid=[j for j in jobs if not j['control']]
families=d['families'];by={f:[j for j in grid if j['family']==f] for f in families}
for i in range(max(map(len,by.values()))):
    ordered.extend(by[f][i] for f in families if i<len(by[f]))
manifest={'jobs':ordered,'grid_count':100,'controls':5,'run_root':str(RUN),'geometry_manifest_sha256':sha(ROOT/'Geometry/GRID_MANIFEST.json')}
(ROOT/'FEM_Backend/JOBS_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('PREPARED',len(jobs),'registered whole-domain 2D jobs')
