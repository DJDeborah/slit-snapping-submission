from source_geometry import *
from postprocess_uniform import classify
controls=[]
for folder in sorted((ROOT/'Controls').iterdir()):
 if not (folder/'status.json').exists():continue
 p=json.loads((folder/'registration.json').read_text());rr=json.loads((folder/'curve.json').read_text());s=classify(p,rr);controls.append(dict(run=folder.name,parameters=p,status=json.loads((folder/'status.json').read_text()),jump_candidates=s['jump_candidates'],all_positive_definite=all(x['positive_definite'] for x in rr)))
dump(ROOT/'CONTROL_COMPARISON.json',controls)
print([(d['run'],[(r['strain_lo'],r['strain_hi'],r['sites']) for r in d['jump_candidates']]) for d in controls])
# Remove generic regular-strip shape parameters that were never used by this
# source-boundary adapter. Numerical meshes/states remain unchanged.
for path in list((ROOT/'Geometry').glob('N*/registration.json'))+list((ROOT/'Loading').glob('N*/registration.json'))+list((ROOT/'Controls').glob('*/registration.json'))+list((ROOT/'Channels').glob('*/registration.json')):
 d=json.loads(path.read_text());p=d.get('parameters',d)
 p.pop('cut_ratio',None);p.pop('head_ratio',None);dump(path,d)
assets=['BARRIER_SUMMARY.json','LOADING_SUMMARY.json','NUMERICAL_QA.json','CONTROL_COMPARISON.json']
files=[]
for p in ROOT.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.json','.npz','.png','.svg','.pdf','.docx','.html','.txt','.ps1'] and 'QA' not in p.parts and '__pycache__' not in p.parts and p.name!='REPRODUCIBILITY_MANIFEST.json':
  files.append(dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
dump(ROOT/'REPRODUCIBILITY_MANIFEST.json',dict(files=files,scope='Original source core geometry; common plane-stress continuum, ideal core clamps, reference and refined loading paths, five local stationary channels. Not a rerun of the smooth-family 39-case design map; not an exhaustive saddle network.',limitations='Late N4 transition is mesh-sensitive. Source fixture/dynamic protocol and native-solver comparison are not inherited. Raw old smooth geometry data remain separate.'))
