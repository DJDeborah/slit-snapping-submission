from pathlib import Path
import json,copy
ROOT=Path(__file__).resolve().parents[1]
by={c['family']:c for c in json.loads((ROOT/'Geometry/SOURCE_CONTROL_PURE_REGISTRATIONS.json').read_text())['cases']}
def save(p,d):
    q=p.with_suffix(p.suffix+'.sync.tmp');q.write_text(json.dumps(d,indent=2),encoding='utf-8');q.replace(p)
for p in (ROOT/'FEM_Backend').glob('JOBS*MANIFEST.json'):
    d=json.loads(p.read_text());changed=False
    for j in d.get('jobs',[]):
        if j.get('control'):
            g=copy.deepcopy(by[j['family']]);g['case_id']=j['case_id'];j['geometry']=g
            reg=Path(j['directory'])/'REGISTRATION.json'
            if reg.exists():r=json.loads(reg.read_text());r['geometry']=g;save(reg,r)
            changed=True
    if changed:save(p,d)
for p in (ROOT/'FEM_Results').glob('*/metadata.json'):
    d=json.loads(p.read_text());g=d.get('geometry_registration',{})
    if 'source_control' not in g.get('group_membership',[]):continue
    new=copy.deepcopy(by[d['family']]);new['case_id']=d['case_id'];d['geometry_registration']=new;save(p,d)
for p in (ROOT/'FEM_Backend/Archived_Controls').glob('*EXPLICIT.json'):
    j=json.loads(p.read_text());g=copy.deepcopy(by[j['family']]);g['case_id']=j['case_id'];j['geometry']=g;save(p,j)
print('Synchronized pure source geometry registrations; solver inputs and raw NPZ unchanged')
