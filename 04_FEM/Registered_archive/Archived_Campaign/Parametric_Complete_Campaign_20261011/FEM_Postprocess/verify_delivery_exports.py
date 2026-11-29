"""Bind all exported figures to current fields, metrics and full state selection."""
from pathlib import Path
import argparse,csv,hashlib,json
P=Path(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def run(require_all=False):
    selection=read(P/'Data/FINAL_SEQUENCE_SELECTION.json')
    classes=read(P/'Data/COMPLETE_SEQUENCE_CLASSES.json')
    aggregate=P/'Data/FEM_OBSERVABLES_ALL_100.json'
    binding=read(P/'Data/MAP_SNAPSHOT_MANIFEST.json')
    maps_ok=len(binding['figures'])==10 and binding['aggregate_data_sha256']==sha(aggregate)
    mapfiles=[]
    for sheet in binding['figures']:
        for f in sheet['files']:
            ok=Path(f['path']).exists() and sha(f['path'])==f['sha256'];maps_ok=maps_ok and ok
            mapfiles.append(dict(path=f['path'],pass_hash=ok))
    renderer_sha=hashlib.sha256((P/'render_selected_fields.py').read_bytes()+(P/'process_completed_fields.py').read_bytes()).hexdigest()
    checks=[]
    for cid in selection['selected_cases']:
        folder=P/'Cases'/cid;mp=folder/'SELECTED_FIGURE_MANIFEST.json'
        if not mp.exists():checks.append(dict(case_id=cid,status='not_exported'));continue
        m=read(mp);r=read(folder/'metrics.json');states=read(folder/'SHAPE_STATES.json')
        checks_data=dict(renderer_current=m['renderer_sha256']==renderer_sha,
            metrics_current=m.get('metrics_file_sha256')==sha(folder/'metrics.json'),
            fields_current=m['fields_npz_sha256']==r['fields_npz_sha256'],
            all_files_exist_and_hash=all(Path(f['path']).exists() and sha(f['path'])==f['sha256'] for f in m['files']),
            state_manifest_same_frames=states['actual_frame_indices']==m['actual_frame_indices'],
            chronological_unique_indices=states['actual_frame_indices']==sorted(set(states['actual_frame_indices'])),
            actual_unit_displacement=m['displacement_magnification']==1.0 and states['displacement_magnification']==1.0)
        with (folder/'response.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        force_key='F_native_N'
        maximum=max(range(len(rows)),key=lambda i:float(rows[i][force_key]))
        needed={0,len(rows)-1,maximum}
        for e in r['coupled_aperture_candidates']:needed.update([e['peak_frame'],e['landing_window_minimum_frame']])
        for threshold in r['opening_thresholds']:
            for k in threshold['first_sustained_frame_by_slit']:
                if k is not None:needed.update([max(0,k-1),k])
        checks_data['all_opening_candidate_initial_final_force_peak_frames']=needed.issubset(set(states['actual_frame_indices']))
        checks.append(dict(case_id=cid,status='verified' if all(checks_data.values()) else 'stale_or_invalid',checks=checks_data,
            actual_frame_indices=states['actual_frame_indices'],required_frame_indices=sorted(needed),LE_available=m['LE_output_available'],
            LE_requested=m['include_LE'],files=m['files']))
    lookup={r['case_id']:r for r in checks}
    all_representatives=all(lookup[r['representative_case_id']]['status']=='verified' for r in classes['classes'])
    all_selected=all(r['status']=='verified' for r in checks)
    result=dict(status='pass' if maps_ok and all_selected and all_representatives else 'in_progress_or_failed',
        completed_grid_observables=classes['completed_cells'],sequence_classes=len(classes['classes']),
        selected_cases=len(checks),verified_selected=sum(r['status']=='verified' for r in checks),
        map_sheets=10,all_maps_bound=maps_ok,all_sequence_representatives_verified=all_representatives,
        aggregate_sha256=sha(aggregate),renderer_sha256=renderer_sha,map_files=mapfiles,cases=checks,
        scope='Hash and full-selection audit of actual saved scientific figures. Layout is inspected separately. Missing FEM grid cells remain missing; no static fold or snap-back certificate asserted.')
    (P/'QA/DELIVERY_EXPORT_VERIFICATION.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['cases','map_files']},indent=2))
    if require_all and result['status']!='pass':raise SystemExit('Delivery is not fully exported and verified')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--require-all',action='store_true');x=a.parse_args();run(x.require_all)
