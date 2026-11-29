from regular_continuum import *
import regular_continuum as rc
from curved_geometry import UniformModel,baseline
ROOT=Path(__file__).resolve().parent;rc.Model=UniformModel
manifest=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text());new=[]
for site,word,zvalues in [(0,'LRR',[.25,.35,.4]),(2,'RRL',[.75,.65,.6])]:
    for z in zvalues:
        p=baseline();p['sides']=word;p['positions'][site]=z;cid='UNI_'+hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()[:10]
        axis=dict(case_id=cid,axis=f'selector_S{site+1}_position',value=z)
        if axis not in manifest['axes']:manifest['axes'].append(axis)
        if cid not in manifest['cases']:manifest['cases'][cid]=p;new.append((cid,p))
(ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').write_text(json.dumps(manifest,indent=2));status={}
for cid,p in new:
    folder=ROOT/'Uniform_Campaign'/cid
    try:
        rc.run_case(p,folder,steps=60);status[cid]=json.loads((folder/'status.json').read_text())
    except Exception as exc:status[cid]=dict(completed=False,error=repr(exc))
    (ROOT/'POSITION_SELECTOR_STATUS.json').write_text(json.dumps(status,indent=2))
