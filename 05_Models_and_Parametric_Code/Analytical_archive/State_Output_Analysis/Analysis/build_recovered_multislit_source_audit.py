from pathlib import Path
import csv, hashlib, json

A=Path(__file__).resolve().parent
B=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-27 multi slits\Slit_Mechanics_Complete_Revision_2026-09-28')
N=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-23\Multislit_Calibration_Matching_2026-09-25\N3_Printed')
U=B/'Unified_Eigenmode_and_Path_Explanation_2026-09-28'
C=B/'Coupled_Energy_Complete_Revision_2026-09-28'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def src(p,role):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),role=role)
source_paths=[
 (N/'README_N3_MATCHING.md','final seven-coordinate x/y calibration and model/experimental separation'),
 (N/'Results/ALL_CASE_METRICS.csv','all8 numerical mouth/angle/force residuals'),
 (N/'Audit/FIT_PLAN.json','initial four-x-coordinate plan, superseded in scope'),
 (N/'Audit/FIT_PLAN_XY_AMENDMENT.json','adds shared y-coordinate calibration'),
 (N/'Audit/FIT_PLAN_FULL_RANGE_AMENDMENT.json','final seven-coordinate, full-input-range selection; earlier heldout inspected'),
 (N/'Results/Calibrated/PG3_RRR_TcBr_S43D10_manifest.json','final actual coordinate vector, frozen energy, normalized material and physical observers'),
 (U/'Data/N3_compact_evidence.json','8 threshold order comparisons and refined release values'),
 (U/'Source_Inputs/Linked_comparison/N3_FROZEN_EVENT_AUDIT.json','full registered release states, modes and normalization'),
 (U/'Source_Inputs/Linked_comparison/N3_INDEPENDENT_SECOND_VARIATION.json','24-state projected energy/second-variation checks'),
 (U/'Source_Inputs/Linked_comparison/N3_GEOMETRY_AND_FROZEN_LAW_AUDIT.json','unchanged physical R/S/internal vectors and local coefficients'),
 (C/'Source_Inputs/O3/N4_REVISED_PHYSICAL_MODES.json','O3 release state and original model-manifest locator'),
 (C/'Source_Inputs/O3/O3_CONNECTED_DESCENT_eps005.json','sampled fixed-input connected descent and complete energy partition'),
 (C/'Source_Inputs/O3/nodal_model.py','finite-chord nodal model implementation'),
 (C/'Source_Inputs/Requested_Source/SI_S5_Energy_to_Path_Full_Revised_2026-09-28.md','equation map S5.1–S5.6, S5.10, S5.17 and numerical interpretation'),
]
sources=[src(p,role) for p,role in source_paths]
manifest=load(source_paths[5][0]); mm=manifest['metadata']; cal=mm['configuration_calibration']
metrics=list(csv.DictReader((N/'Results/ALL_CASE_METRICS.csv').open(encoding='utf-8-sig')))
events=load(U/'Data/N3_compact_evidence.json')
o3=next(x for x in load(C/'Source_Inputs/O3/N4_REVISED_PHYSICAL_MODES.json') if x['case']=='F4_O3_CC')
route=load(C/'Source_Inputs/O3/O3_CONNECTED_DESCENT_eps005.json')
o3manifest=Path(o3['source_manifest'])
sources.append(src(o3manifest,'actual O3 identified reference geometry and energy/terminal metadata'))
audit={
 'scope':'Read-only recovery of original source files; no equilibrium solve, no refit and no new FEM. These are separate finite-chord nodal calculations, not the director-model experimental head comparison.',
 'source_files':sources,
 'N3':{
   'model_lineage':mm['model_lineage'],'physical_limit':mm['physical_limit'],
   'material_normalization':mm['material_normalization'],
   'parameter_names':cal['parameter_names'],'parameters_mm':cal['parameters_mm'],
   'parameter_count':len(cal['parameter_names']),
   'important_correction':'Final selected results use seven shared x/y coordinates. The initial four-x-coordinate fit and its gauge note do not describe the final x/y calibration. Physical slit coordinates remain fixed, but effective carrier attachment y coordinates change.',
   'training_cases':[r['case'] for r in metrics if r['role']=='calibration'],
   'held_out_terminal_cases':[r['case'] for r in metrics if r['role']!='calibration'],
   'holdout_limit':'All four slit words occur in training. The full-range amendment states that earlier held-out results had already been inspected, while its selection objective remained restricted to TcBr mouth-x; do not describe this as a pristine prospectively untouched validation set.',
   'all_metrics':metrics,
   'all4_training_displacement_errors_improve':all(float(r['x_after_mm'])<float(r['x_before_mm']) for r in metrics if r['role']=='calibration'),
   'all4_heldout_displacement_errors_worsen':all(float(r['x_after_mm'])>float(r['x_before_mm']) for r in metrics if r['role']!='calibration'),
   'all8_unfitted_force_errors_worsen':all(float(r['force_unfitted_after_N'])>float(r['force_unfitted_before_N']) for r in metrics),
   'events':events,
   'terminal_scope':[{'port':t['port'],'law':t['law']} for t in manifest['terminals']],
   'not_a_W8_to_W10_holdout':'N3 nominal W8 registered geometry receives a transferred two-slit local law plus shared effective-coordinate identification. The inspected sources do not establish a frozen W8-to-W10 width-prediction test.'},
 'O3':{
   'case':o3['case'],'U_mm':o3['U_mm'],'weak_site':o3['weak_site'],
   'source_chart':o3['source_chart'],'released_chart':o3['released_chart'],
   'kappa_old_N_per_mm':o3['kappa_old_N_per_mm'],'kappa_feasible_N_per_mm':o3['kappa_feasible_N_per_mm'],
   'delta_Pi_Nmm':route['delta_Pi_Nmm'],'components_Nmm':route['components_Nmm'],
   'component_sum_error_Nmm':route['component_sum_error_Nmm'],
   'perturbation_RMS_mm':route['perturbation_RMS_mm'],'steps':route['steps'],
   'segment_checks':route['segment_checks'],'destination_chart':route['endpoint_polish']['chart'],
   'endpoint_stable':route['endpoint_polish']['stable'],'endpoint_admissible':route['endpoint_polish']['admissible'],
   'scope':route['scope'],
   'not_barrier_height':'The -0.0320652 N mm quantity is the source-to-endpoint energy difference at fixed U, not an escape-barrier height. Barrier disappearance is separately analyzed in the source prose but was not independently recomputed here.'},
 'critical_checks':{'seven_final_parameters':len(cal['parameter_names'])==7,
     'nonzero_effective_y_correction':any(abs(v)>1e-10 for v in cal['parameters_mm'][4:]),
     'energy_partition_closes_at_file_precision':abs(sum(route['components_Nmm'].values())-route['delta_Pi_Nmm'])<1e-12}}
(A/'Recovered_N3_O3_Source_Audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')

paragraphs=[
 'A separate finite-chord nodal calculation tests multislit assembly; it does not reuse the integrated-director discretization of the repeated-cell control. Each carrier node has two translations and an independent rotation, and each slit has mean lip rotation and oriented relative opening. Shared interface coordinates occur once. A five-vector rigid slit chain enforces compatibility and reconstructs the mean of the same two physical mouth points. The angular contact margin is the opening angle minus its registered closure angle; it is distinct from a physical-distance aperture.',
 'Its carrier energy is quadratic in chord extension and the two endpoint rotations relative to chord rotation, with axial coefficient EA/L and bending block (EI/L)[[4,2],[2,4]]. Alignment, direct opening, inherited enrichment and objectively rotated condensed-terminal energies are added before differentiation. The terminal matrices are registered to the native partial +x shoulder selector. The consistent tangent follows the same chain rule for stored energy and constraints, but the finite-deformation kinematics are different from the integrated-director law. For N3, every energy coefficient is normalized to the native S43 material setting E0=33.539877 MPa and unit depth; this is neither an independently measured printed modulus nor an identity with the native finite-strain Neo-Hookean model.',
 'The final N3 comparison identifies seven shared effective attachment coordinates in x and y using four TcBr mouth-displacement histories. Physical mouth/head locations, internal slit vectors, manufactured dimensions and local, carrier and terminal energy coefficients are held fixed. All four slit words occur in identification; the four TrBc cases test a changed terminal arrangement, not unseen architectures. The selected correction improves all four fitted displacement errors but increases all four excluded-terminal displacement errors and all eight unfitted reaction errors. A threshold-defined opening order agrees in eight cases, including a case with no persistent crossing, and is not an exact release-time or snap-count comparison. These numerical comparisons are distinct from the experimental painted-head residuals elsewhere in this supplement.',
 'Nevertheless, the assembled stability calculation discriminates retained contact from released motion. In RRR–TrBc and RLR–TrBc, releasing S2 and S3 changes the positive retained-chart minimum stiffnesses, 0.25037 and 0.53760 N/mm, to feasible negative values of −0.24774 and −0.19645 N/mm at U=1.77294 and 2.58716 mm. The stiffness normalization is a one-millimeter graph-RMS displacement metric, not mass. These are model-local instability results, not native FEM eigenmode validation. In the separately identified four-slit O3 model, S3 release at U=2.738126 mm changes 0.0029071 N/mm to −0.0058082 N/mm. A recorded fixed-input descent initiated by a 0.05 mm graph-RMS perturbation reaches an admissible stable OCOO endpoint: total energy decreases by 0.0320652 N mm while diagonal opening storage increases by 0.0396248 N mm. Distributed axial, bending, terminal and alignment relaxation supplies that increase. The difference is a source-to-endpoint energy release, not a barrier height; the sampled route does not identify a unique inertial or native FEM landing.'
]
main_bridge='A separately registered nodal model tests whether assembling the local kinematics and energy also captures multislit motion. It uses finite-chord carriers and condensed terminals, so its results are distinguished from the integrated-director calculation. Shared effective attachment coordinates fitted to four three-slit TcBr histories improve their mouth-displacement agreement while leaving the local energy coefficients fixed. The corresponding TrBc errors increase, despite agreement in the threshold-defined opening order; this transfer test therefore exposes a limit of displacement calibration rather than general predictive accuracy. Within that registered model, allowing the releasing slit to open produces negative admissible stiffness although the retained-contact chart remains positive. The four-slit O3 calculation further connects release to a sampled fixed-input descending route: total energy falls while local opening storage rises. These results locate the work supplied by the surrounding structure, while preserving the distinction between a model instability, a feasible finite route and the landing selected by a dynamic experiment (Section S6).'
payload={'heading':'Registered finite-chord multislit comparison and transfer limits',
 'paragraphs':paragraphs,'sources':sources,'main_bridge':main_bridge,
 'equation_source_map':{'S5.1':'nodal coordinates and prescribed/free map','S5.2-S5.3':'five-vector compatibility, angular contact margin and fixed mouth mean','S5.4-S5.6':'assembled stored energy, corotational carrier and objective condensed terminal law','S5.10':'compatibility/contact KKT problem','S5.17':'graph-RMS normalized critical-cone stiffness'},
 'do_not_import':['four-parameter final calibration','effective attachment y coordinates unchanged','general improvement in excluded-terminal predictions','frozen W8-to-W10 width validation','O3 total energy drop called a barrier height','O3 fixed-input descent called a unique inertial landing'],
 'editorial_note':'The 4-paragraph SI insertion is evidence-bounded. If shortening, retain model-family distinction and all4/all8 failure statement. Equations may be cross-referenced or imported from their actual source; do not silently substitute this kinematics into the existing director derivation.',
 'independent_audit_path':str(A/'Recovered_N3_O3_Source_Audit.json')}
(A/'recovered_multislit_si_insertions.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print('Written recovered source audit and SI/Main insertion; no new solve.')
