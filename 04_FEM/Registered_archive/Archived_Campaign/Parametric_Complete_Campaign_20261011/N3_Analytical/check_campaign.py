"""Meaningful exact-source recovery, temporal and section-quadrature checks."""
from pathlib import Path
import os,sys,time
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
from physical_carrier_adapter import build_model,ms
from adaptive_active_path_nslit import run_adaptive
import numpy as np,pandas as pd

def source_check():
    result=[];reg=ms.read(HERE/'CAMPAIGN_REGISTRATION.json')
    for target in [2,1,3]:
        row=next(z for z in reg['cases'] if z['case_id']==f'N3_S{target}_SOURCE_CONTROL')
        m,z=build_model(target,row['inp_path'],row['boundary_json'],row['source_CAD_head_centers_native_mm'],row['W_native_mm'])
        oldm=ms.model(target,Path(row['inp_path']),row['boundary_json'],'CAD')
        kerr=float(np.max(abs(m.K-oldm.K)))
        oldp=ROOT/f'Single_Slit_Configuration_Search_20261009/reduced/S{target}_baseline_matched/ports_CAD/branch.csv'
        newp=HERE/'Branches'/row['case_id']/'branch.csv'
        if oldp.exists() and newp.exists():
            a=pd.read_csv(oldp);b=pd.read_csv(newp);b=b[b.U<=a.U.max()+1e-9].reset_index(drop=True)
            same_shape=a.shape==b[a.columns].shape
            cols=['U','reaction_model','energy','strain_core_actual']+[f'S{i}_mouth_increment_physical_mm' for i in (1,2,3)]
            errors={c:float(np.max(abs(a[c]-b[c]))) for c in cols} if same_shape else {}
            chart=same_shape and a.chart.tolist()==b.chart.tolist()
        else:same_shape=False;errors={};chart=False
        result.append(dict(family=row['family'],exact_source_material_K_inf_error=kerr,
            old_completed_path=str(oldp),new_full_protocol_path=str(newp),prefix_array_shape_identical=same_shape,
            prefix_scalar_errors=errors,prefix_chart_word_identical=chart,
            pass_exact_K=kerr==0.,pass_prefix=bool(chart and max(errors.values(),default=float('inf'))<1e-9)))
    ms.dump(HERE/'SOURCE_RECOVERY_QA.json',dict(checks=result,scope='Exact old section-law and geometry recovery, full completed old prefix; no fit or alignment.'))
    return result

def refined_case(case_id,step=.05,quad=32):
    reg=ms.read(HERE/'CAMPAIGN_REGISTRATION.json');row=next(z for z in reg['cases'] if z['case_id']==case_id)
    base=ms.read(HERE/'Branches'/case_id/'result.json');folder=HERE/'Checks'/f'{case_id}_step{step}_quad{quad}';folder.mkdir(parents=True,exist_ok=True)
    m,z=build_model(row['target_slit'],row['inp_path'],row['boundary_json'],row['source_CAD_head_centers_native_mm'],row['W_native_mm'],section_quadrature=quad)
    d,cert,audit=run_adaptive(m,step=step,umax=reg['loading']['native_final_compression_mm'],allow_unbracketed=False)
    d['U_physical_mm']=.8*d.U;metrics=ms.strict_metrics(m,d,row['target_slit']);d.to_csv(folder/'branch.csv',index=False,encoding='utf-8-sig')
    ca=[c for c in base['certificates'] if c['mechanical_snap']];cb=[c for c in cert if c['mechanical_snap']]
    match=[c['event'] for c in ca]==[c['event'] for c in cb]
    result=dict(case_id=case_id,step_native_mm=step,section_quadrature=quad,audit=audit,metrics=metrics,certificates=cert,registration=z,
        baseline_step_native_mm=base['step_native_mm'],baseline_section_quadrature=32,
        finite_word_coarse=[c['event'] for c in ca],finite_word_refined=[c['event'] for c in cb],finite_word_identical=match,
        max_finite_event_Uphysical_shift_mm=None if not match else max([.8*abs(a['U_event_mm']-b['U_event_mm']) for a,b in zip(ca,cb)],default=0.),
        max_finite_event_actual_core_strain_percentage_point_shift=None if not match else max([100*abs(a['before']['strain_core_actual']-b['before']['strain_core_actual']) for a,b in zip(ca,cb)],default=0.),
        opening_first_slit_at_threshold_coarse=[c['first_slit'] for c in base['metrics']['threshold_competition']],
        opening_first_slit_at_threshold_refined=[c['first_slit'] for c in metrics['threshold_competition']],
        scope='Full registered loading, chosen actual physical cell; threshold U uses saved samples and is not a continuously polished crossing.')
    ms.dump(folder/'result.json',result);print('CHECK',case_id,step,quad,audit['complete_requested_loading'],result['max_finite_event_Uphysical_shift_mm'],flush=True)
    return result

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--case');ap.add_argument('--step',type=float,default=.05);ap.add_argument('--quad',type=int,default=32);a=ap.parse_args()
    if a.case:refined_case(a.case,a.step,a.quad)
    else:print(source_check())
