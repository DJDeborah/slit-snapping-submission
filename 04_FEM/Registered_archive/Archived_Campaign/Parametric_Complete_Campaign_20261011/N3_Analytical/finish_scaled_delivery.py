"""Serial W^3 source/step checks, maps, shapes, and non-fit hypothesis ledger."""
from pathlib import Path
import os,sys,json,time,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;OUT=HERE/'Geometry_Scaled_Root_Law'
from physical_carrier_adapter import ms
from geometry_scaled_root_adapter import build_scaled_model

def run():
    done=ms.read(OUT/'GRID_COMPLETION.json');assert done['expected']==63 and done['completed_paths']==63
    import check_campaign as check
    check.HERE=OUT;check.build_model=build_scaled_model
    check.source_check();check.refined_case('N3_S2_W10_G0p03_P8',step=.05,quad=32)
    sys.argv=['export_maps.py','Geometry_Scaled_Root_Law']
    import export_maps as export
    export.plots(export.collect())
    sys.argv=['build_shape_sequences.py','Geometry_Scaled_Root_Law']
    import build_shape_sequences as shapes
    shapes.run()
    results=[ms.read(r['result']) for r in done['cases']];main={r['case_id']:ms.read(r['result']) for r in ms.read(HERE/'GRID_COMPLETION.json')['cases']}
    checks=[]
    for r in results:
        a=main[r['case_id']];reg=r['registration'];src=reg['frozen_source_local_parameters'];local=reg['local_law_parameters'];f=reg['local_width_factor']
        same_carrier=reg['carrier_section_delta_matrix_sha256']==a['registration']['carrier_section_delta_matrix_sha256']
        same_fixture=r['boundary_matrices']==a['boundary_matrices']
        same_geometry=all(reg[k]==a['registration'][k] for k in ['actual_mouths_native_mm','neutral_CAD_ports_native_mm','actual_RS_lengths_native_mm','contact_angle_bounds_rad','physical_root_ports_native_mm'])
        scaled=all(abs(x-f*y)<1e-12 for key in ['k','alpha'] for x,y in zip(local[key],src[key]))
        checks.append(dict(case_id=r['case_id'],source_input_sha256=r['inp_sha256'],same_physical_input=r['inp_sha256']==a['inp_sha256'],
            same_carrier_section_delta=same_carrier,same_fixture_matrices=same_fixture,same_ports_roots_contact_reference=same_geometry,
            local_k_alpha_scaled_once=scaled,rho_and_profiles_frozen=local['rho']==src['rho'] and local['w']==src['w'] and local['b']==src['b'],
            local_width_factor=f,separation_inf_error=reg['carrier_plus_fixture_separation_inf_error']))
    source=ms.read(OUT/'SOURCE_RECOVERY_QA.json');step=ms.read(OUT/'Checks/N3_S2_W10_G0p03_P8_step0.05_quad32/result.json')
    qa=dict(complete_count=63,grid_cells=60,source_controls=3,maximum_KKT=max(r['audit']['max_kkt'] for r in results),
        maximum_RS_length_error_native_mm=max(r['audit']['max_RS_length_error_mm'] for r in results),
        all_saved_charts_admissible=all(r['audit']['all_saved_chart_admissible'] for r in results),
        unbracketed_transition_count=sum(r['audit']['unbracketed_transitions'] for r in results),
        all_derivative_QA_pass=all(r['derivative_QA']['pass'] for r in results),
        local_block_checks=checks,all_local_blocks_separated_and_only_once_scaled=all(all(r[k] for k in ['same_physical_input','same_carrier_section_delta','same_fixture_matrices','same_ports_roots_contact_reference','local_k_alpha_scaled_once','rho_and_profiles_frozen']) for r in checks),
        maximum_carrier_fixture_separation_inf_error=max(r['separation_inf_error'] for r in checks),
        exact_source_controls=source,step_halving=dict(case_id=step['case_id'],finite_word_identical=step['finite_word_identical'],
            max_finite_Uphysical_shift_mm=step['max_finite_event_Uphysical_shift_mm'],max_actual_core_strain_percentage_point_shift=step['max_finite_event_actual_core_strain_percentage_point_shift'],
            first_slit_thresholds_identical=step['opening_first_slit_at_threshold_coarse']==step['opening_first_slit_at_threshold_refined'],complete=step['audit']['complete_requested_loading']),
        limitation='Numerical and block-separation audit for an independent transfer hypothesis; no continuum comparison or refit.')
    qa['pass_all']=all(r['complete'] for r in results) and qa['all_local_blocks_separated_and_only_once_scaled'] and all(r['pass_exact_K'] and r['pass_prefix'] for r in source['checks']) and step['finite_word_identical']
    ms.dump(OUT/'NUMERICAL_QA.json',qa)
    import pandas as pd
    a=pd.read_csv(HERE/'Data/N3_PHYSICAL_PARAMETER_MAP.csv',keep_default_na=False);b=pd.read_csv(OUT/'Data/N3_PHYSICAL_PARAMETER_MAP.csv',keep_default_na=False)
    a=a[~a.source_control];b=b[~b.source_control];joined=a.merge(b,on='case_id',suffixes=('_dimensional','_cubic'))
    keep=['case_id','family_dimensional','W_physical_mm_dimensional','g0_physical_mm_dimensional','position_physical_mm_dimensional','opening_word_0p10mm_dimensional','opening_word_0p10mm_cubic','opening_word_0p50mm_dimensional','opening_word_0p50mm_cubic','finite_event_word_dimensional','finite_event_word_cubic','first_finite_actual_core_strain_percent_dimensional','first_finite_actual_core_strain_percent_cubic','complete_dimensional','complete_cubic']
    joined[keep].to_csv(OUT/'Data/N3_ROOT_LAW_HYPOTHESIS_LEDGER.csv',index=False,encoding='utf-8-sig')
    ms.dump(OUT/'HYPOTHESIS_FACTS.json',dict(cells=60,both_complete=bool(joined.complete_dimensional.all() and joined.complete_cubic.all()),
        changed_visible_word_count=int((joined.opening_word_0p10mm_dimensional!=joined.opening_word_0p10mm_cubic).sum()),
        changed_major_word_count=int((joined.opening_word_0p50mm_dimensional!=joined.opening_word_0p50mm_cubic).sum()),
        changed_finite_word_count=int((joined.finite_event_word_dimensional!=joined.finite_event_word_cubic).sum()),
        no_refit=True,scope='Within-beam hypothesis sensitivity only, not FEM matching or model selection.'))
    files=list((OUT/'Figures').glob('*'))+list((OUT/'Data').glob('*'))+[OUT/p for p in ['CAMPAIGN_REGISTRATION.json','GRID_COMPLETION.json','SOURCE_RECOVERY_QA.json','NUMERICAL_QA.json','KEY_NUMBERS.json','HYPOTHESIS_FACTS.json']]
    for row in done['cases']:files.extend([Path(row['result']),Path(row['result']).parent/'branch.csv'])
    ms.dump(OUT/'DELIVERY_MANIFEST.json',dict(status='numerically completed; visual QA pending',grid_cells=60,source_controls=3,
        hypothesis='Cubic local-root stiffness transfer with fixed effective vertical flexural length',formats=['PNG','PDF','SVG'],
        files=[dict(path=str(p.resolve()),sha256=ms.sha(p)) for p in sorted(files)]))
    print('SCALED_DELIVERY_COMPLETE',qa['pass_all'],flush=True)

if __name__=='__main__':run()
