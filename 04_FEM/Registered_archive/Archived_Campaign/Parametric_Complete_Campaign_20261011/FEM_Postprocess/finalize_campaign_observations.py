"""Lightweight final coverage, key numbers and complete sequence selection.

Reads registered JSON/CSV evidence. Does not run a solver, change a detector,
fit an analytical law or start figure rendering. Incomplete coverage remains
explicit. Optional full NPZ hashing is streamed with bounded memory.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, csv, datetime, hashlib, json, math

P=Path(__file__).resolve().parent
ROOT=P.parent

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def dump(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')

def counts(items):
    return dict(sorted(Counter(items).items()))

def bounds(rows,key,mul=1.):
    vals=[(r[key]*mul,r['case_id']) for r in rows if r.get(key) is not None]
    if not vals:return dict(count=0,minimum=None,maximum=None)
    return dict(count=len(vals),minimum=min(vals)[0],minimum_case=min(vals)[1],maximum=max(vals)[0],maximum_case=max(vals)[1])

def numerical_signature(r):
    """Exclude annotations only; preserve every detected numerical event."""
    eventkeys=['peak_frame','landing_window_minimum_frame','time_start_s','time_end_s','U_start_physical_mm','U_end_physical_mm',
        'epsilon_core_start','force_before_median_native_N','force_after_median_native_N','force_drop_native_N',
        'force_drop_fraction_of_path_peak','force_drop_fraction_of_before','aperture_changes_physical_mm','response_participants','coupled_aperture_candidate']
    thresholdkeys=['threshold_physical_mm','opening_word','first_sustained_frame_by_slit','first_crossing_U_physical_mm_by_slit',
        'first_crossing_actual_core_strain_by_slit','first_frame','first_actual_core_strain','first_U_physical_mm','bracket_by_slit']
    keys=['fields_npz_sha256','detector_config_sha256','opening_word_0p10','opening_word_0p25','opening_word_0p50',
        'candidate_response_word','force_drop_candidate_count','coupled_aperture_candidate_count','first_candidate_actual_core_strain',
        'max_candidate_force_drop_fraction_of_path_peak','regular_negative_driven_span_fraction','energy_qualified_driven_span_fraction',
        'regular_negative_fraction_within_qualified_domain','minimum_energy_qualified_regular_force_secant_per_physical_mm',
        'near_initial_aperture_return_by_slit','near_zero_mouth_gap_after_visible_by_slit',
        'maximum_aperture_reduction_physical_mm_by_slit','lateral_mouth_tip_horizontal_reference_crossing_by_slit']
    obj={k:r.get(k) for k in keys}
    obj['opening_thresholds']=[{k:t.get(k) for k in thresholdkeys} for t in r['opening_thresholds']]
    obj['force_drop_candidates']=[{k:e.get(k) for k in eventkeys} for e in r['force_drop_candidates']]
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest()

def sequence_signature(r):
    return (r['family'],r['opening_word_0p10'],r['opening_word_0p25'],r['opening_word_0p50'],r['candidate_response_word'],
        tuple(e.get('protocol_phase') for e in r['coupled_aperture_candidates']),
        tuple(r['near_initial_aperture_return_by_slit']),tuple(r['near_zero_mouth_gap_after_visible_by_slit']),
        tuple(r['lateral_mouth_tip_horizontal_reference_crossing_by_slit']))

def describe(rows,expected):
    done=[r for r in rows if r['status']=='completed_observables']
    phases=Counter(e.get('protocol_phase','unannotated') for r in done for e in r['coupled_aperture_candidates'])
    opens=Counter(t.get('first_onset_protocol_phase','unannotated') for r in done for t in r['opening_thresholds'] if t['first_frame'] is not None)
    return dict(expected_unique_cells=expected,completed_cells=len(done),status_counts=counts(r['status'] for r in rows),
        opening_word_counts={f'{v:.2f}_mm':counts(r[k] for r in done) for v,k in [(.10,'opening_word_0p10'),(.25,'opening_word_0p25'),(.50,'opening_word_0p50')]},
        exact_coupled_candidate_word_counts=counts(r['candidate_response_word'] for r in done),
        coupled_candidate_count_distribution=counts(str(r['coupled_aperture_candidate_count']) for r in done),
        observed_force_candidates=sum(r['force_drop_candidate_count'] for r in done),
        observed_coupled_aperture_candidates=sum(r['coupled_aperture_candidate_count'] for r in done),
        cells_without_v1_coupled_candidate=sum(r['coupled_aperture_candidate_count']==0 for r in done),
        coupled_candidate_phase_counts=dict(phases),threshold_first_onset_phase_counts=dict(opens),
        first_opening_actual_core_strain_percent=bounds(done,'first_opening_actual_core_strain',100.),
        first_coupled_candidate_pre_event_actual_core_strain_percent=bounds(done,'first_candidate_actual_core_strain',100.),
        largest_coupled_force_drop_over_own_path_peak_percent=bounds(done,'max_candidate_force_drop_fraction_of_path_peak',100.),
        negative_energy_filtered_span_over_whole_driven_span_percent=bounds(done,'regular_negative_driven_span_fraction',100.),
        eligible_energy_filtered_span_over_whole_driven_span_percent=bounds(done,'energy_qualified_driven_span_fraction',100.),
        cells_with_negative_energy_filtered_driven_span=sum((r.get('regular_negative_driven_span_fraction') or 0)>0 for r in done),
        near_initial_aperture_return_cells=sum(any(r['near_initial_aperture_return_by_slit']) for r in done),
        near_zero_geometric_mouth_distance_cells=sum(any(r['near_zero_mouth_gap_after_visible_by_slit']) for r in done),
        lateral_mouth_tip_reference_crossing_cells=sum(any(r['lateral_mouth_tip_horizontal_reference_crossing_by_slit']) for r in done),
        observed_full_sequence_classes=len({sequence_signature(r) for r in done}))

def run(verify_fields=False,require_complete=False,reference=False):
    aggregate=P/'Data/FEM_OBSERVABLES_ALL_100.json';s=read(aggregate);gm=read(ROOT/'Geometry/GRID_MANIFEST.json')
    rows=s['grid_cells'];done=[r for r in rows if r['status']=='completed_observables'];controls=s['controls']
    ids=[r['case_id'] for r in rows];expected={r['case_id'] for r in gm['cases']}
    if reference:
        dump(P/'Data/NUMERICAL_PRESERVATION_REFERENCE.json',dict(captured_completed_cells=len(done),aggregate_sha256=sha(aggregate),
            intent='Before presentation-only map/plate repairs; all candidate v1 numerical results must remain identical.',
            signatures={r['case_id']:numerical_signature(r) for r in done}))
        print('Saved numerical preservation reference:',len(done));return
    check=[]
    preservation=P/'Data/NUMERICAL_PRESERVATION_REFERENCE.json';ref=read(preservation).get('signatures',{}) if preservation.exists() else {}
    operator_errors=[]
    for row in done+controls:
        cid=row['case_id'];meta_path=ROOT/'FEM_Results'/cid/'metadata.json';metric_path=P/'Cases'/cid/'metrics.json'
        m=read(meta_path);r=read(metric_path);npz=meta_path.parent/'fields.npz'
        qa=r['QA'];errors=[qa[k] for k in ['max_gap_operator_error_mm','max_core_strain_operator_error','max_grip_operator_error_mm','max_force_operator_error_native_N']]
        good=dict(case_id=cid,completed_metadata=m['status']=='completed_and_extracted',
            metadata_file_hash=r['metadata_sha256']==sha(meta_path),metadata_metric_npz_hash_binding=r['fields_npz_sha256']==m['fields_npz_sha256'],
            input_hash_binding=r['input_sha256']==m['input_sha256'],actual_input_hash=sha(m['input'])==m['input_sha256'],
            processor_hash=r['processor_sha256']==sha(P/'process_completed_fields.py'),
            all_observable_operator_replays_below_1e_minus_9=max(errors)<1e-9,
            fields_all_finite=qa['allfinite'],time_strictly_chronological=qa['time_strictly_increasing'],
            static_fold_certificate_not_claimed=r['static_fold_or_bifurcation_certificate'] is False,
            classical_arclength_snapback_not_tested=r['classical_arclength_snapback']=='not_tested',
            first_candidate_pre_event_definition_preserved=r.get('first_candidate_pre_event_actual_core_strain')==r.get('first_candidate_actual_core_strain'),
            numerical_presentation_repair_preservation=(numerical_signature(r)==ref[cid]) if cid in ref else 'new_extraction_outside_reference',
            metadata_sha256=sha(meta_path),metrics_sha256=sha(metric_path),input_sha256=r['input_sha256'],fields_npz_sha256=r['fields_npz_sha256'])
        if verify_fields:good['actual_npz_hash']=sha(npz)==r['fields_npz_sha256']
        failures=[k for k,v in good.items() if v is False]
        good['pass']=not failures;good['failed_checks']=failures;check.append(good);operator_errors.extend(errors)
    complete=len(done)==100 and len(ids)==len(set(ids))==100 and set(ids)==expected and not s.get('validation_errors') and all(r['pass'] for r in check)
    coverage=dict(generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='complete_100_verified' if complete else 'incomplete_or_validation_pending',
        registered_expected_cells=100,completed_grid_observables=len(done),completed_separate_controls=len(controls),
        unique_all100_ids_exactly_match_geometry_manifest=len(ids)==len(set(ids))==100 and set(ids)==expected,
        status_counts=counts(r['status'] for r in rows),incomplete_cells=[{k:r.get(k) for k in ['case_id','status','failure_class']} for r in rows if r['status']!='completed_observables'],
        validation_errors=s.get('validation_errors'),actual_fields_hashed=verify_fields,
        maximum_operator_replay_error_across_all_observables=max(operator_errors,default=None),
        aggregate_sha256=sha(aggregate),geometry_manifest_sha256=sha(ROOT/'Geometry/GRID_MANIFEST.json'),
        processor_sha256=sha(P/'process_completed_fields.py'),detector_config=s['operator'],per_case=check)
    dump(P/'QA/COVERAGE_VERIFICATION.json',coverage)
    key=dict(status=coverage['status'],aggregate_sha256=sha(aggregate),geometry_manifest_sha256=coverage['geometry_manifest_sha256'],
        unique_grid=describe(rows,100),families={},map_planes={},controls_separate_count=len(controls),
        qualification='Opening thresholds are actual Euclidean mouth increments, not camera detection thresholds. Force/aperture windows are sampled driven observations; no independent static folds or arc-length snapback certified. No candidate means only candidate v1 did not meet its registered thresholds.')
    for family in sorted({r['family'] for r in rows}):
        familyrows=[r for r in rows if r['family']==family];key['families'][family]=describe(familyrows,20)
        for plane in ['width_gap','position_gap']:
            selected=[r for r in familyrows if plane in r['group_membership']]
            assert len(selected)==12
            key['map_planes'][family+'_'+plane]=describe(selected,12)
    dump(P/'Data/KEY_NUMBERS.json',key)
    groups=defaultdict(list)
    for r in done:groups[sequence_signature(r)].append(r)
    classes=[];class_counts=Counter()
    for signature,members in sorted(groups.items(),key=lambda x:json.dumps(x[0],ensure_ascii=True)):
        family=signature[0];class_counts[family]+=1
        rep=min(members,key=lambda r:(abs(r['W_physical_mm']-10),abs(r['position_physical_mm']),abs(r['g0_physical_mm']-.12),r['case_id']))
        classes.append(dict(sequence_id=f'FEM_{family}_SEQ{class_counts[family]:02d}',family=family,representative_case_id=rep['case_id'],
            all_case_ids=sorted(r['case_id'] for r in members),opening_words={f'{t:.2f}_mm':rep[k] for t,k in [(.10,'opening_word_0p10'),(.25,'opening_word_0p25'),(.50,'opening_word_0p50')]},
            exact_candidate_word=rep['candidate_response_word'],candidate_protocol_phases=list(signature[5]),
            near_initial_aperture_return_by_slit=list(signature[6]),near_zero_geometric_mouth_distance_by_slit=list(signature[7]),lateral_reference_crossing_by_slit=list(signature[8]),
            fields_npz_sha256=rep['fields_npz_sha256'],metrics_file_sha256=sha(P/'Cases'/rep['case_id']/'metrics.json'),
            figure_path=str(P/'Cases'/rep['case_id']/'Actual_Continuum_Shape_Sequence.png'),response_figure_path=str(P/'Cases'/rep['case_id']/'Continuum_Response.png')))
    sequence_obj=dict(status=coverage['status'],completed_cells=len(done),observation_sequence_classes=len(classes),
        signature_definition='Family + all three opening-threshold words + exact coupled-candidate word + candidate phases + per-slit near-initial/near-zero/lateral-reference return observations.',
        representative_rule='Closest nominal W to10mm, then smallest absolute slit translation, then closest g0 to.12mm, then case ID. Every member retains its full response CSV and saved-field data.',
        caveat='One actual saved deformation path represents each categorical observation signature; equality of the signature does not assert identical continuum deformation fields or eigenmodes.',classes=classes)
    dump(P/'Data/COMPLETE_SEQUENCE_CLASSES.json',sequence_obj)
    with (P/'Data/COMPLETE_SEQUENCE_CLASSES.csv').open('w',newline='',encoding='utf-8-sig') as f:
        names=['sequence_id','family','representative_case_id','all_case_ids','opening_0p10','opening_0p25','opening_0p50','exact_candidate_word','candidate_protocol_phases']
        w=csv.DictWriter(f,fieldnames=names);w.writeheader()
        for r in classes:w.writerow(dict(sequence_id=r['sequence_id'],family=r['family'],representative_case_id=r['representative_case_id'],all_case_ids=';'.join(r['all_case_ids']),
            opening_0p10=r['opening_words']['0.10_mm'],opening_0p25=r['opening_words']['0.25_mm'],opening_0p50=r['opening_words']['0.50_mm'],exact_candidate_word=r['exact_candidate_word'],candidate_protocol_phases=';'.join(r['candidate_protocol_phases'])))
    diagnostic_ids=['N2_RR_W8_G0p03_P0','N2_RL_W8_G0p03_P0','N3_S1_W10_G0p12_P0','N3_S2_W10_G0p03_P0','N3_S3_W10_G0p03_P0']
    selected=sorted({r['representative_case_id'] for r in classes}|{r['case_id'] for r in controls}|set(diagnostic_ids))
    dump(P/'Data/FINAL_SEQUENCE_SELECTION.json',dict(status=coverage['status'],sequence_representatives=[r['representative_case_id'] for r in classes],
        separate_control_cases=[r['case_id'] for r in controls],additional_diagnostic_cases=diagnostic_ids,selected_cases=selected,
        LE_cases=diagnostic_ids+['N3_S2_SOURCE_CTRL','N3_S2_PAIR_BACKEND_CONTROL'],
        constraints='Run render_selected_fields.py once sequentially; no solver, no all100 nodal plotting batch. Every candidate pre/post pair and every opening bracket must remain, without truncation.'))
    print(json.dumps(dict(status=coverage['status'],grid=len(done),controls=len(controls),sequence_classes=len(classes),selected_cases=len(selected),failed_cases=[r['case_id'] for r in check if not r['pass']]),ensure_ascii=True),flush=True)
    if require_complete and not complete:raise SystemExit('Full100 verified coverage is not yet available')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--verify-fields',action='store_true');a.add_argument('--require-complete',action='store_true');a.add_argument('--save-reference',action='store_true')
    x=a.parse_args();run(x.verify_fields,x.require_complete,x.save_reference)
