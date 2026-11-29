"""Actual core-port translations from saved finite-neck coordinates; no solve.

Uses only the standard library, keeping the host memory footprint small.
For the audited PR2 fixture, ne=8: bottom/top neck strains q0/q7 and chord
rotations q8/q15. Each initial neck is vertical and5mm long. Full saved shape
nodes independently check the recovery formula before hashes are refreshed.
"""
from pathlib import Path
import json,csv,math,hashlib
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,z):Path(p).write_text(json.dumps(z,indent=2,allow_nan=False),encoding='utf8')

def fields(row):
    q=[float(x) for x in row['q'].split(';')]
    assert len(q)==29,'Audited PR2 coordinate dimension changed.'
    u=float(row['U']);l=5.
    db=l*((1+q[0])*math.cos(q[8])-1)
    dt=l*((1+q[7])*math.cos(q[15])-1)
    ub=-l*(1+q[0])*math.sin(q[8]);ut=l*(1+q[7])*math.sin(q[15])
    bottom2=db;top2=-u-dt;short=bottom2-top2
    return dict(core_bottom_U1_mm=ub,core_bottom_U2_mm=bottom2,core_top_U1_mm=ut,core_top_U2_mm=top2,
        core_end_shortening_actual_mm=short,strain_core_actual=short/110.,strain_nominal_core_gauge=u/110.,strain_grip=u/120.)

paths=list((HERE/'Results').glob('*/h*/result.json'))+list((HERE/'RootLaw_W3/Results').glob('*/h*/result.json'))
csvrows={};checked=[];maxerr=0.
for p in paths:
    z=read(p)
    if z['status']!='complete':continue
    csvpath=Path(z['branch_path'])
    if str(csvpath) not in csvrows:
        with csvpath.open(encoding='utf8',newline='') as f:
            rd=csv.DictReader(f);cols=list(rd.fieldnames);rows=list(rd)
        for row in rows:row.update(fields(row))
        for key in fields(rows[0]):
            if key not in cols:cols.append(key)
        with csvpath.open('w',encoding='utf8',newline='') as f:
            wr=csv.DictWriter(f,fieldnames=cols);wr.writeheader();wr.writerows(rows)
        csvrows[str(csvpath)]=rows
    rows=csvrows[str(csvpath)]
    for e in z.get('certificates',[]):
        for role in ('before','after'):
            if role in e:e[role].update(fields(e[role]))
    first=z['metrics'].get('first_finite_U_mm')
    if first is not None:
        e=next(e for e in z['certificates'] if abs(e['U_event_mm']-first)<1e-8 and e['delta_q_norm']>1e-6)
        z['metrics']['first_finite_core_actual_strain_before']=e['before']['strain_core_actual']
        z['metrics']['first_finite_core_actual_strain_after']=e['after']['strain_core_actual']
        z['metrics']['first_finite_core_actual_shortening_before_mm']=e['before']['core_end_shortening_actual_mm']
    z['actual_core_strain_definition']='(P1_U2-P3_U2)/110 from finite necks and prescribed top grip displacement; compression positive. Distinct from nominal Ugrip/110.'
    z['actual_core_postprocessing_sha256']=sha(Path(__file__))
    z['branch_sha256_after_core_fields']=sha(csvpath)
    if z.get('solution_reuse'):
        z['solution_reuse']['primary_result_sha256']=sha(z['solution_reuse']['primary_result_path'])
    dump(p,z)
    # Check saved whole model shapes; exact grip closure links the top port
    # recovered from the top neck to the core point obtained through the chain.
    shapedata=read(z['shape_path'])
    reg=z['registration'];base=Path(reg.get('inp_path',reg.get('source_path',''))).parent/'geometry.json'
    if not base.exists():base=Path(reg['source_path']).parent/'geometry.json'
    geom=read(base);geom=geom.get('geometry',geom);ends=geom['ends']
    localerr=0.
    for s in shapedata['states']:
        ff=fields(rows[s['index']]);n=s['nodes_mm']
        for which,j in (('bottom',0),('top',1)):
            key='P1' if j==0 else 'P3'
            for k in (1,2):localerr=max(localerr,abs((n[key][k-1]-ends[j][k-1])-ff[f'core_{which}_U{k}_mm']))
    maxerr=max(maxerr,localerr);checked.append(dict(case_id=z['case_id'],path=str(p),max_shape_translation_recovery_error_mm=localerr))
assert maxerr<1e-7,maxerr
qa=dict(status='pass',result_files=len(checked),unique_branch_CSVs=len(csvrows),max_saved_shape_translation_recovery_error_mm=maxerr,
    neck_coordinate_indices=dict(bottom_strain=0,top_strain=7,bottom_chord_angle=8,top_chord_angle=15),neck_lengths_mm=[5.,5.],
    definition='strain_core_actual=(core_bottom_U2_mm-core_top_U2_mm)/110; strain_nominal remains Ugrip/110 and strain_grip is Ugrip/120.',
    critical_event_definition='Before/after core actual strain separately recorded because the finite landing at the same gripU can change actual core shortening.',checks=checked)
dump(HERE/'ACTUAL_CORE_STRAIN_QA.json',qa)
print(json.dumps({k:v for k,v in qa.items() if k!='checks'},indent=2))
