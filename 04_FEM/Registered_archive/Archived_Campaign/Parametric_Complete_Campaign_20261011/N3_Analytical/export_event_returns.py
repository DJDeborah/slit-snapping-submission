"""Physical aperture/mouth return at saved finite events, without new solves."""
from pathlib import Path
import os,sys,json,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
import numpy as np,pandas as pd
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(out):
    done=read(out/'GRID_COMPLETION.json');rows=[];tol=1e-6
    for rc in done['cases']:
        z=read(rc['result']);d=pd.read_csv(z['branch_path']);finite=[c for c in z['certificates'] if c['mechanical_snap']]
        for number,c in enumerate(finite,1):
            q=np.fromstring(c['before']['q'],sep=';');have=np.flatnonzero((abs(d.U-c['U_event_mm'])<1e-6)&(d.sample_role=='event_before'))
            if len(have)==0:raise ValueError(('Missing frozen event row',z['case_id'],c['event']))
            ib=min(have,key=lambda i:np.linalg.norm(np.fromstring(d.iloc[i].q,sep=';')-q));ia=ib+1
            assert d.iloc[ia].sample_role=='event_after'
            for s in [1,2,3]:
                before=float(d.iloc[ib][f'S{s}_mouth_increment_physical_mm']);after=float(d.iloc[ia][f'S{s}_mouth_increment_physical_mm'])
                xb=.8*float(c['before'][f'x{s}']);xa=.8*float(c['after'][f'x{s}'])
                rows.append(dict(case_id=z['case_id'],family=z['family'],source_control='source_control' in z['group_membership'],
                    finite_event_number=number,finite_event=c['event'],Uphysical_mm=.8*c['U_event_mm'],slit=s,
                    mouth_distance_increment_before_mm=before,mouth_distance_increment_after_mm=after,
                    mouth_distance_decrease_mm=before-after,aperture_decreased_at_jump=bool(before-after>tol),
                    reclosed_after_0p10mm_growth_at_jump=bool(before>=.1 and after<.1 and c['chart_after'][s-1]=='C'),
                    original_reference_mouth_x_before_mm=xb,original_reference_mouth_x_after_mm=xa,
                    mouth_x_jump_mm=xa-xb,absolute_mouth_x_return_mm=abs(xb)-abs(xa),
                    returned_toward_original_x=bool(abs(xb)-abs(xa)>tol),
                    original_reference_x_sign_crossing=bool(s in c['mechanical_snap_back_mouth_slits']),
                    chart_before=c['chart_before'],chart_after=c['chart_after'],comparison_tolerance_mm=tol))
    df=pd.DataFrame(rows);p=out/'Data/N3_FINITE_JUMP_APERTURE_AND_MOUTH_RETURN.csv';df.to_csv(p,index=False,encoding='utf-8-sig')
    grid=df[~df.source_control]
    facts=dict(complete_grid_cells=60,finite_event_site_rows=len(grid),
        aperture_decrease_site_count=int(grid.aperture_decreased_at_jump.sum()),
        returned_toward_original_x_site_count=int(grid.returned_toward_original_x.sum()),
        original_reference_x_sign_crossing_site_count=int(grid.original_reference_x_sign_crossing.sum()),
        threshold_reclosure_site_count=int(grid.reclosed_after_0p10mm_growth_at_jump.sum()),
        observable='Actual Euclidean named-mouth increment and original-reference actual mouth-center x displacement at paired frozen same-U event states.',
        scope='Local kinematic return/closure. A nonzero return can occur without crossing original x=0; these flags are not classical U(s) snap-back or independent instability certificates for a passively moving slit.',
        numeric_reporting_threshold_not_camera_limit=True,csv_sha256=sha(p))
    (out/'Data/N3_FINITE_RETURN_FACTS.json').write_text(json.dumps(facts,indent=2),encoding='utf-8')
    print(out.name,facts,flush=True)
if __name__=='__main__':
    for out in [HERE,HERE/'Geometry_Scaled_Root_Law']:run(out)
