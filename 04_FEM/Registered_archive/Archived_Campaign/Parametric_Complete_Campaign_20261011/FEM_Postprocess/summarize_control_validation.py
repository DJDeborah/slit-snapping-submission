"""Small hash-bound control comparison from completedobservables, withoutNPZload."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def case(n):
    p=P/'Cases'/n/'metrics.json';r=read(p);r['metrics_file']=str(p);r['metrics_file_sha256']=sha(p);return r
pairs=[]
for s in [1,2,3]:
    a,b=case(f'N3_S{s}_ARCHIVED_EXPLICIT'),case(f'N3_S{s}_SOURCE_CTRL')
    pairs.append(dict(pair=[a['case_id'],b['case_id']],same_visible_word=a['opening_word_0p10']==b['opening_word_0p10'],
        visible_word=a['opening_word_0p10'],thresholded_opening_word=a['opening_word_0p10'],frames=[a['frames'],b['frames']],
        first_visible_actual_core_strain=[a['first_opening_actual_core_strain'],b['first_opening_actual_core_strain']],
        first_visible_difference_percentage_points=100*(a['first_opening_actual_core_strain']-b['first_opening_actual_core_strain']),
        first_coupled_force_aperture_candidate_actual_core_strain=[a['first_candidate_actual_core_strain'],b['first_candidate_actual_core_strain']],
        coupled_dynamic_burst_counts=[a['coupled_aperture_candidate_count'],b['coupled_aperture_candidate_count']],
        energy_qualified_driven_span_fraction=[a['energy_qualified_driven_span_fraction'],b['energy_qualified_driven_span_fraction']],
        same_driver_or_sampling=False,static_mode_or_fold_equivalence_claim=False,
        source_files=[dict(case_id=r['case_id'],metrics_file=r['metrics_file'],sha256=r['metrics_file_sha256'],fields_npz_sha256=r['fields_npz_sha256']) for r in [a,b]],
        qualification='Exact rotated geometry registration; different original Explicit mass-scaled driver/source-frame energy and Standard driver/sampling. Thresholded opening-order comparison is bounded; no camera visibility is calibrated. Burst counts are not independent static instabilities.'))
a,b=case('N3_S2_PAIR_BACKEND_CONTROL'),case('N3_S2_SOURCE_CTRL')
prototype=dict(pair=[a['case_id'],b['case_id']],same_visible_word=a['opening_word_0p10']==b['opening_word_0p10'],
    visible_word=a['opening_word_0p10'],coupled_response_words=[a['candidate_response_word'],b['candidate_response_word']],
    frames=[a['frames'],b['frames']],first_visible_actual_core_strain=[a['first_opening_actual_core_strain'],b['first_opening_actual_core_strain']],
    first_candidate_actual_core_strain=[a['first_candidate_actual_core_strain'],b['first_candidate_actual_core_strain']],
    largest_force_loss_fraction_of_own_peak=[a['max_candidate_force_drop_fraction_of_path_peak'],b['max_candidate_force_drop_fraction_of_path_peak']],
    near_initial_aperture_return_by_slit=[a['near_initial_aperture_return_by_slit'],b['near_initial_aperture_return_by_slit']],
    identical_temporal_sampling=False,contact_only_causal_attribution=False,
    qualification='Pair-contactandglobal-all-exteriorcontact observations; adaptivetimestep/fieldsamplingalsodiffer. Theforcedropdifference boundsbackend+samplingsensitivity andcannotbe attributedsolelytocontact.',
    source_files=[dict(case_id=r['case_id'],metrics_file=r['metrics_file'],sha256=r['metrics_file_sha256'],fields_npz_sha256=r['fields_npz_sha256']) for r in [a,b]])
allmetrics=[]
for p in (P/'Cases').glob('*/metrics.json'):
    r=read(p);allmetrics.append(dict(case_id=r['case_id'],fields_npz_sha256=r['fields_npz_sha256'],QA=r['QA']))
summary=dict(archived_explicit_vs_installed_standard=pairs,pair_vs_global_prototype=prototype,
    observable_replay_validation=allmetrics,all_replay_errors_below_1e_minus9=all(max(v for v in r['QA'].values() if isinstance(v,(int,float)) and not isinstance(v,bool))<1e-9 for r in allmetrics),
    force_candidate_operator='observed_continuum_candidates_v1 unchanged',
    qualification='Operator replay verifiesextraction arithmetic, notconstitutivevalidation orstaticstability. No forcecandidate doesnot imply no instability; independentraw-Vdiagnostics areprovided.',
    script_sha256=sha(__file__))
(P/'Data/CONTROL_VALIDATION_SUMMARY.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
print('Controlcomparisons',len(pairs)+1,'operatorreplays',len(allmetrics),'PASS',summary['all_replay_errors_below_1e_minus9'])
