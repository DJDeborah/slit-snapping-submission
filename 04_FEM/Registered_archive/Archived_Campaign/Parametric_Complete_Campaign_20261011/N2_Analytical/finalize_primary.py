"""Refresh explicit metric operators and freeze completed branches; no solves."""
from pathlib import Path
import registered_beam as b
import run_campaign as rc
import pandas as pd,numpy as np
HERE=b.HERE
regs=[r for r in b.read(HERE.parent/'Geometry/GRID_MANIFEST.json')['cases'] if r['family'].startswith('N2_')]
paths=[HERE/'Results'/r['case_id']/'h0.2_q16/result.json' for r in regs]
assert len(paths)==40 and all(b.read(p)['status']=='complete' for p in paths)
allpaths=list((HERE/'Results').glob('*/h*/result.json'))
for p in allpaths:
    z=b.read(p)
    if z['status']=='complete' and z.get('branch_path'):
        z['metrics']=rc.metrics(pd.read_csv(z['branch_path']),z['certificates'])
        z['postprocessing_operator_version']='20261011_aperture_reduction_and_recontact_after_A005'
        z['postprocessing_source_sha256']=b.sha(HERE/'run_campaign.py')
        b.dump(p,z)
control=[b.read(HERE/'Results'/f'N2_{f}_SOURCE_CONTROL/h0.2_q16/result.json') for f in ('RR','RL')]
assert all(z['status']=='complete' for z in control)
numerical=b.read(HERE/'NUMERICAL_CONVERGENCE_QA.json')
assert all(z['status']=='pass' for z in numerical['checks'])
raw=[b.read(p) for p in paths]
derivmax=max(v for z in raw+control for sample in z['derivative_QA'] for k,v in sample.items() if k!='sample')
assert derivmax<1e-7
sourcechecks=[dict(case_id=z['case_id'],byte_identical_control=bool(z['registration']['byte_identical_source']),
    max_array_error=max(z['model_registration_QA']['source_baseline_max_array_error'].values()),
    archived_states=z['model_registration_QA']['archived_states'],energy_replay_error=z['model_registration_QA']['archived_energy_replay_max_error'],
    closure_replay_error=z['model_registration_QA']['archived_closure_replay_max_error']) for z in control]
qa=dict(status='pass_with_explicit_rod_field_limitations',primary_grid_cells=40,complete=40,source_controls=sourcechecks,numerical_checks=numerical['checks'],
    maximum_derivative_QA_error=derivmax,maximum_KKT_residual=max(z['metrics']['max_kkt'] for z in raw),
    every_saved_state_admissible=all(z['metrics']['all_admissible'] for z in raw),
    unbracketed_transition_count=sum(z['audit']['unbracketed_transitions'] for z in raw),
    strict_material_field_registration_failures=sum(not z['model_registration_QA']['strict_material_map_registration_pass'] for z in raw),
    no_refit=True,parameters_changed_for_variant=False,
    scientific_limit='40 complete projected rod branches; strict spatial-field registration fails and is retained. Shared physical features, ports, BC and gauges are registered. Whole 2D FEM is the independent fallback; no analytical/FEM match claim is made.',
    original_construction_attempts='Previous_Attempts stores earlier numerical construction failures; transformed integration knots repair the quadrature issue. These are distinct from the retained physical rigid-section field mismatch.',
    frozen_model_kernel_path=str(HERE/'registered_beam.py'),frozen_model_kernel_sha256=b.sha(HERE/'registered_beam.py'),
    frozen_postprocessing_sha256=b.sha(HERE/'run_campaign.py'))
b.dump(HERE/'PRIMARY_FROZEN_QA.json',qa)
b.dump(HERE/'CAMPAIGN_h0.2_q16_GRID.json',raw)
print(b.json.dumps(b.clean(qa),indent=2))
