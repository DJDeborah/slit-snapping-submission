from pathlib import Path
import sys,json,csv,hashlib,math
import numpy as np
sys.path.insert(0,'H:/OneDriveTemp/D2/Research/slide6/2026-9-8/three_slit_CC_extension/inventory')
from build_inventory import parse_inp
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'FEM_N4';OUT.mkdir(exist_ok=True)
SRC=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/abaqus_four_slit_6orbit_3bc_partial_clamp_20260823')
CAT=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-2/RL_whole_unit_symmetry_STL_MTS_W8_stem7x20_20260802/02_RL_whole_unit_16_STL_manifest.json')
catalog={x['case_id']:x['slits'] for x in json.loads(CAT.read_text(encoding='utf-8-sig'))['files']}
with (SRC/'BUILD_AND_STATIC_AUDIT.csv').open(encoding='utf-8-sig',newline='') as f: audit=list(csv.DictReader(f))
records=[]
for row in audit:
    job=row['job'];inp=SRC/'runs'/job/(job+'.inp');nodes,elements,sets,blocks,duplicates,edges,bnodes=parse_inp(inp)
    assert all(d['part_equals_assembly'] for d in duplicates)
    ids=sorted(set(bnodes));xy=np.array([nodes[n] for n in ids]);slits=[]
    for sid,slit in enumerate(sorted(catalog[row['case_id']],key=lambda x:x['y_mm']),1):
        xm=float(slit['mouth_x_mm']);ys=float(slit['y_mm']);headx=float(slit['head_center_mm'][0]);selected=[]
        for sign in [-1,1]:
            target=np.array([xm,ys+sign*.15]);dist=np.linalg.norm(xy-target,axis=1);k=int(np.argmin(dist));label=int(ids[k]);
            assert dist[k]<.08,(job,sid,sign,dist[k]); selected.append(dict(node=label,xy=nodes[label],target_xy=target.tolist(),target_error_mm=float(dist[k])))
        lower,upper=selected;vec=np.array(upper['xy'])-np.array(lower['xy']);gap=float(np.linalg.norm(vec));assert .27<gap<.33,(job,sid,gap)
        lips=[]
        for sign in [-1,1]:
            keep=(abs(xy[:,1]-(ys+sign*.15))<.011)&((xy[:,0]-headx)*(xm-headx)>0)&(abs(xy[:,0]-headx)>.90)&(abs(xy[:,0]-headx)<=abs(xm-headx)+.04)
            labels=[int(n) for n in np.array(ids)[keep]]
            assert len(labels)>=2,(job,sid,sign,labels)
            lips.append(labels)
        slits.append(dict(sid=sid,chirality=slit['chirality'],head_center_mm=slit['head_center_mm'],mouth_lower=lower,mouth_upper=upper,initial_pair_distance_mm=gap,initial_pair_normal=(vec/gap).tolist(),lower_lip_nodes=lips[0],upper_lip_nodes=lips[1]))
    raw=int(row['experiment_order']);cid='4slit_'+('15-2' if raw==15 else str(raw))
    records.append(dict(case_id=cid,job=job,orbit=row['orbit'],bc=row['bc_code'],catalog_id=row['case_id'],inp=str(inp),inp_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),odb=str(inp.with_suffix('.odb')),sta_complete='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in inp.with_suffix('.sta').read_text(errors='replace').upper(),nodes=len(nodes),slits=slits,top_nodes=sets['GRIP_TOP_PARTIAL'],bottom_nodes=sets['GRIP_BOTTOM_PARTIAL'],source_registration='Archive-declared source only; correspondence to mounted video requires independent initial-image verification'))
assert len(records)==18 and all(x['sta_complete'] and Path(x['odb']).exists() for x in records)
(OUT/'N4_NATIVE_NODE_REGISTRATION.json').write_text(json.dumps(dict(cases=records,catalog=str(CAT),catalog_sha256=hashlib.sha256(CAT.read_bytes()).hexdigest(),selector='Boundary mesh nodes closest to source-catalog mouth x,y±0.15; straight lip boundary nodes beyond 0.90mm from source head center; all selectors checked'),indent=2),encoding='utf-8')
print(json.dumps(dict(cases=len(records),max_mouth_target_error_mm=max(z[k]['target_error_mm'] for r in records for z in r['slits'] for k in ['mouth_lower','mouth_upper']),initial_distance_range=[min(z['initial_pair_distance_mm'] for r in records for z in r['slits']),max(z['initial_pair_distance_mm'] for r in records for z in r['slits'])])))
