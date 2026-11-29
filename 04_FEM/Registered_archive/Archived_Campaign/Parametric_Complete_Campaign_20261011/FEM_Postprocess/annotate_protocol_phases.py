"""Annotate existing observed events without changing force-candidate v1.

Only small cached response/velocity CSVs are read. No NPZ, solver or detector
is changed. Event frames, force drops and threshold brackets are preserved.
"""
from pathlib import Path
import csv, hashlib, json, time

P = Path(__file__).resolve().parent
CONTRACT = dict(
    version='observed_protocol_phase_annotation_v1',
    actual_grip_increment_tolerance_physical_mm=1e-6,
    classification='All positive increments above tolerance: increasing_grip; all increments at or below tolerance: fixed_grip_hold; a mixture: mixed_load_to_hold.',
    velocity_role='Cached actual saved grip velocity minimum/maximum is supplementary; phase is classified from actual grip displacement increments.',
    opening_support='Previous frame through the first hit and its two confirmation frames; the previous/hit onset bracket is retained separately.',
    candidate_strain='Actual core strain at the median-force peak frame before the observed force-loss window; not a certified critical static strain.',
    qualification='Annotations do not change candidate v1, force/drop thresholds, aperture thresholds, event frames or words. Opening words cover the whole submitted protocol, including fixed-grip hold.')

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, x):
    Path(p).write_text(json.dumps(x, indent=2, allow_nan=False), encoding='utf-8')

def csv_rows(p):
    with Path(p).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def finite_float(v):
    try:
        x = float(v)
        return x if x == x and abs(x) != float('inf') else None
    except (ValueError, TypeError):
        return None

def detector_signature(r):
    keys = ['peak_frame', 'landing_window_minimum_frame', 'force_drop_native_N',
            'force_drop_fraction_of_path_peak', 'force_drop_fraction_of_before',
            'aperture_changes_physical_mm', 'response_participants',
            'coupled_aperture_candidate']
    return [[e[k] for k in keys] for e in r['force_drop_candidates']]

def annotate(folder):
    mp = folder/'metrics.json'
    r = read(mp)
    response = csv_rows(folder/'response.csv')
    U = [float(x['U_grip_physical_mm']) for x in response]
    T = [float(x['time_s']) for x in response]
    eps = [float(x['epsilon_core_actual']) for x in response]
    vr = csv_rows(folder/'kinematic_signals.csv') if (folder/'kinematic_signals.csv').exists() else []
    V = [finite_float(x['grip_rate_physical_mm_s']) for x in vr] if len(vr) == len(U) else []
    original = detector_signature(r)

    def phase(i, j):
        i, j = max(0, int(i)), min(len(U)-1, int(j))
        increments = [U[k+1]-U[k] for k in range(i, j)]
        increasing = [d > CONTRACT['actual_grip_increment_tolerance_physical_mm'] for d in increments]
        label = ('increasing_grip' if all(increasing) and increasing else
                 'fixed_grip_hold' if not any(increasing) else 'mixed_load_to_hold')
        speeds = [v for v in V[i:j+1] if v is not None] if V else []
        return dict(phase=label, first_frame=i, last_frame=j, time_start_s=T[i], time_end_s=T[j],
                    U_start_physical_mm=U[i], U_end_physical_mm=U[j],
                    actual_grip_increment_physical_mm=U[j]-U[i],
                    increasing_saved_intervals=sum(increasing), fixed_saved_intervals=len(increasing)-sum(increasing),
                    actual_saved_grip_rate_min_physical_mm_s=min(speeds) if speeds else None,
                    actual_saved_grip_rate_max_physical_mm_s=max(speeds) if speeds else None)

    for e in r['force_drop_candidates']:
        p, j = e['peak_frame'], e['landing_window_minimum_frame']
        e['protocol_phase_annotation'] = phase(p, j)
        e['protocol_phase'] = e['protocol_phase_annotation']['phase']
        e['pre_candidate_peak_frame_actual_core_strain'] = eps[p]
        e['pre_candidate_peak_frame'] = p
        e['peak_median_sample_support_frames'] = [max(0,p-1), p, min(len(U)-1,p+1)]
    by_frames = {(e['peak_frame'],e['landing_window_minimum_frame']): e for e in r['force_drop_candidates']}
    r['coupled_aperture_candidates'] = [by_frames[(e['peak_frame'],e['landing_window_minimum_frame'])]
                                      for e in r['coupled_aperture_candidates']]
    for th in r['opening_thresholds']:
        annotations = []
        for slit, k in enumerate(th['first_sustained_frame_by_slit']):
            if k is None:
                annotations.append(None)
                continue
            a = phase(max(0,k-1), min(len(U)-1,k+2))
            a.update(slit=slit+1, first_hit_frame=k, confirmation_frames=list(range(k,min(len(U),k+3))),
                     first_hit_actual_core_strain=eps[k], previous_frame_actual_core_strain=eps[max(0,k-1)],
                     last_confirmation_actual_core_strain=eps[min(len(U)-1,k+2)])
            annotations.append(a)
        th['onset_protocol_phase_by_slit'] = annotations
        first = th['first_frame']
        th['first_onset_protocol_phase'] = None if first is None else next(
            a['phase'] for a in annotations if a is not None and a['first_hit_frame']==first)
    joint = r['coupled_aperture_candidates']
    r['first_candidate_strain_definition'] = CONTRACT['candidate_strain']
    r['first_candidate_pre_event_actual_core_strain'] = None if not joint else joint[0]['pre_candidate_peak_frame_actual_core_strain']
    r['first_candidate_protocol_phase'] = None if not joint else joint[0]['protocol_phase']
    r['candidate_protocol_phase_counts'] = {k:sum(e['protocol_phase']==k for e in joint)
        for k in ['increasing_grip','fixed_grip_hold','mixed_load_to_hold']}
    r['first_opening_protocol_phase'] = r['opening_thresholds'][0]['first_onset_protocol_phase']
    r['protocol_phase_annotation_operator'] = CONTRACT
    r['protocol_phase_annotation_script_sha256'] = sha(__file__)
    assert original == detector_signature(r), 'Annotation changed candidate v1 numerical results'
    dump(mp,r)
    ce = read(folder/'candidate_events.json')
    ce['candidates'] = r['force_drop_candidates']
    ce['phase_annotation_operator'] = CONTRACT
    dump(folder/'candidate_events.json',ce)
    minimal = dict(case_id=r['case_id'],fields_npz_sha256=r['fields_npz_sha256'],
        metrics_file_sha256=sha(mp), response_csv_sha256=sha(folder/'response.csv'),
        force_candidate_v1_numerical_signature_unchanged=True,
        opening_thresholds=r['opening_thresholds'], candidate_events=r['force_drop_candidates'],
        first_candidate_protocol_phase=r['first_candidate_protocol_phase'],
        first_opening_protocol_phase=r['first_opening_protocol_phase'],
        candidate_protocol_phase_counts=r['candidate_protocol_phase_counts'])
    dump(folder/'protocol_phase_annotations.json',minimal)
    return r, minimal

def run():
    records, annotated, errors = {}, [], {}
    for folder in sorted((P/'Cases').iterdir()):
        if not (folder/'metrics.json').exists() or not (folder/'response.csv').exists():
            continue
        try:
            r, m = annotate(folder)
            records[r['case_id']] = r
            annotated.append(m)
        except Exception as e:
            errors[folder.name] = str(e)
    sp = P/'Data/FEM_OBSERVABLES_ALL_100.json'
    s = read(sp)
    for row in s['grid_cells']:
        if row['case_id'] in records:
            row.update({k:v for k,v in records[row['case_id']].items() if k != 'parameters'})
    s['controls'] = [records.get(r['case_id'],r) for r in s['controls']]
    s['phase_annotation_operator'] = CONTRACT
    s['phase_annotation_errors'] = errors
    dump(sp,s)
    with (P/'Data/FEM_OBSERVABLES_ALL_100.csv').open('w',newline='',encoding='utf-8-sig') as f:
        names=['case_id','family','W_physical_mm','g0_physical_mm','position_physical_mm','status',
               'opening_word_0p10','candidate_response_word','first_opening_actual_core_strain',
               'first_candidate_actual_core_strain','max_candidate_force_drop_fraction_of_path_peak',
               'regular_negative_driven_span_fraction','energy_qualified_driven_span_fraction',
               'first_opening_protocol_phase','first_candidate_protocol_phase',
               'first_candidate_pre_event_actual_core_strain','failure_class']
        wr=csv.DictWriter(f,fieldnames=names);wr.writeheader()
        wr.writerows({k:r.get(k) for k in names} for r in s['grid_cells'])
    dump(P/'Data/FEM_PROTOCOL_PHASE_ANNOTATIONS.json',dict(updated_unix=time.time(),operator=CONTRACT,
         cases=annotated,annotation_errors=errors,script_sha256=sha(__file__)))
    print('PHASE_ANNOTATIONS',len(annotated),'errors',json.dumps(errors),flush=True)
    for cid in ['N2_RR_SOURCE_CTRL','N2_RL_SOURCE_CTRL']:
        r=records.get(cid)
        if r:
            print(cid, r['candidate_protocol_phase_counts'],
                  'first opening',r['first_opening_protocol_phase'],flush=True)

if __name__ == '__main__':
    run()
