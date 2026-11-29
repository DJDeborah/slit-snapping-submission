from pathlib import Path
import json,hashlib,numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parent;data=json.loads((ROOT/'UNIFORM_RESULTS.json').read_text());out=[]
for cid,d in data['cases'].items():
    folder=ROOT/d['source_directory'];mesh=np.load(folder/'mesh.npz');X,C=mesh['X'],mesh['C'];states=np.load(folder/'states.npz')['U'];rows=d['curve'];ii={0,len(states)-1}
    for j in d['summary']['jump_candidates']:ii.update([max(0,j['frame']-1),j['frame']])
    overlaps=[]
    for k in sorted(ii):
        xx=X+states[k];polys=[Polygon(xx[c]) for c in C];area=sum(p.area for p in polys);overlap=max(0,area-unary_union(polys).area);overlaps.append(dict(frame=k,strain=rows[k]['strain'],area_mm2=area,overlap_mm2=overlap,overlap_fraction=overlap/area))
    valid=rows[:d['summary']['frames']];out.append(dict(case_id=cid,complete=d['summary']['completed'],free_residual_max=max(r['residual'] for r in valid),minimum_detF=min(r['min_detF'] for r in valid),contact_energy_fraction_max=max(r['contact_energy']/max(r['energy'],1e-20) for r in valid),overlap_checks=overlaps))
summary=dict(cases=out,all_complete=all(r['complete'] for r in out),max_residual=max(r['free_residual_max'] for r in out),minimum_detF=min(r['minimum_detF'] for r in out),maximum_overlap_fraction=max(s['overlap_fraction'] for r in out for s in r['overlap_checks']))
(ROOT/'CAMPAIGN_VERIFICATION.json').write_text(json.dumps(summary,indent=2));print({k:v for k,v in summary.items() if k!='cases'})
