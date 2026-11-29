"""Read saved finite-event pairs; quantify actual named-mouth return separately.

No solver, fitted parameter, source branch or event certificate is changed.
Counts are event-site observations in the projected rod, not experiments.
"""
from pathlib import Path
import csv,json,math,hashlib
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def finite(e):
    fold=e['event']=='lambda' and (e.get('critical_point') or {}).get('confirmed',False) and abs(e['released_eigen'])<1e-7
    release=e['event'].startswith('release') and e['released_eigen']<-1e-9
    return (fold or release) and e['landing_eigen']>1e-8 and e['delta_q_norm']>1e-6 and e['energy_drop']>1e-10
def midpoint(nodes,i):
    a,b=nodes[f'R{2*i-1}'],nodes[f'R{2*i}']
    return [(a[j]+b[j])/2 for j in (0,1)]
for folder in (HERE,HERE/'RootLaw_W3'):
    output=[];errors=[]
    for p in folder.glob('Results/*_P*/h0.2_q16/result.json'):
        z=read(p);states=read(z['shape_path'])['states'];n0=states[0]['nodes_mm']
        for ordinal,e in enumerate([e for e in z['certificates'] if finite(e)],1):
            at=[s for s in states if abs(s['U_mm']-e['U_event_mm'])<1e-7]
            before=next(s for s in at if s['sample_role']=='event_before');after=next(s for s in at if s['sample_role']=='event_after')
            for i in (1,2):
                xb=midpoint(before['nodes_mm'],i)[0]-midpoint(n0,i)[0];xa=midpoint(after['nodes_mm'],i)[0]-midpoint(n0,i)[0]
                gb=e['before'][f'S{i}_Euclidean_gap_increment_mm'];ga=e['after'][f'S{i}_Euclidean_gap_increment_mm']
                for s,side in ((before,'before'),(after,'after')):
                    n=s['nodes_mm'];a,b=n[f'R{2*i-1}'],n[f'R{2*i}'];dist=math.dist(a,b)
                    errors.append(abs(dist-e[side][f'S{i}_Euclidean_gap_mm']))
                output.append(dict(case_id=z['case_id'],family=z['registration']['family'],event_ordinal=ordinal,event=e['event'],U_event_mm=e['U_event_mm'],slit=f'S{i}',
                    actual_core_strain_before=e['before']['strain_core_actual'],actual_core_strain_after=e['after']['strain_core_actual'],
                    Euclidean_gap_increment_before_mm=gb,Euclidean_gap_increment_after_mm=ga,finite_gap_change_mm=ga-gb,
                    mouth_center_x_from_initial_before_mm=xb,mouth_center_x_from_initial_after_mm=xa,partial_reference_x_return_mm=max(0.,abs(xb)-abs(xa)),
                    aperture_decrease=ga-gb<-1e-6,returned_toward_original_x=abs(xb)-abs(xa)>1e-6,
                    original_reference_x_sign_crossing=xb*xa<0 and min(abs(xb),abs(xa))>1e-6,
                    threshold_reclosure=gb>=.10 and ga<.10 and e['chart_after'][i-1]=='C'))
    target=folder/'N2_FINITE_JUMP_APERTURE_AND_MOUTH_RETURN.csv'
    with target.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
    qa=dict(complete_grid_cells=40,finite_event_site_rows=len(output),finite_event_count=len(output)//2,
        aperture_decrease_site_count=sum(r['aperture_decrease'] for r in output),returned_toward_original_x_site_count=sum(r['returned_toward_original_x'] for r in output),
        original_reference_x_sign_crossing_site_count=sum(r['original_reference_x_sign_crossing'] for r in output),threshold_reclosure_site_count=sum(r['threshold_reclosure'] for r in output),
        maximum_saved_shape_vs_certificate_mouth_distance_error_mm=max(errors),csv_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        observable='Actual named-mouth R pair Euclidean increment and original-reference mouth-center horizontal displacement at paired saved same-U finite states.',
        scope='Projected rod event-site kinematics. Partial return, threshold reclosure and reference crossing are separate; none establishes classical arclength snap-back or an independent instability certificate for a passive slit.',
        numeric_reporting_threshold_not_camera_limit=True)
    assert qa['maximum_saved_shape_vs_certificate_mouth_distance_error_mm']<1e-8
    (folder/'N2_FINITE_RETURN_FACTS.json').write_text(json.dumps(qa,indent=2),encoding='utf8');print(folder.name,json.dumps(qa))
