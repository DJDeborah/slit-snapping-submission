"""Read-only joined campaign evidence for a new manuscript review folder."""
from pathlib import Path
from collections import Counter
import csv, hashlib, json

P=Path(__file__).resolve().parent;ROOT=P.parents[1];C=ROOT/'Parametric_Complete_Campaign_20261011'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def csvrows(p):return {r['case_id']:r for r in csv.DictReader(Path(p).open(encoding='utf-8-sig'))}

def run():
    paths={'FEM':C/'FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json',
        'geometry':C/'Geometry/GRID_MANIFEST.json',
        'N2_fixed':C/'N2_Analytical/N2_40_CELL_MAP_METRICS.csv',
        'N2_W3':C/'N2_Analytical/RootLaw_W3/N2_40_CELL_MAP_METRICS.csv',
        'N3_fixed':C/'N3_Analytical/Data/N3_PHYSICAL_PARAMETER_MAP.csv',
        'N3_W3':C/'N3_Analytical/Geometry_Scaled_Root_Law/Data/N3_PHYSICAL_PARAMETER_MAP.csv'}
    fdata=read(paths['FEM']);f={r['case_id']:r for r in fdata['grid_cells']};g={r['case_id']:r for r in read(paths['geometry'])['cases']}
    ds={k:csvrows(p) for k,p in paths.items() if k not in ['FEM','geometry']};joins=[]
    for cid,fr in f.items():
        prefix='N2' if cid.startswith('N2') else 'N3';a=ds[prefix+'_fixed'][cid];b=ds[prefix+'_W3'][cid]
        input_key='inp_sha256' if prefix=='N2' else 'input_sha256'
        allowed={g[cid]['inp_sha256'],g[cid]['model_sha256']}
        proof=a[input_key] in allowed and b[input_key] in allowed and a[input_key]==b[input_key]
        meta=read(C/'FEM_Results'/cid/'metadata.json');fg=meta['geometry_registration']
        proof=proof and fg['inp_sha256']==g[cid]['inp_sha256']
        assert proof,'Physical input registration is not shared: '+cid
        joins.append(dict(case_id=cid,family=fr['family'],W_mm=fr['W_physical_mm'],g0_mm=fr['g0_physical_mm'],position_mm=fr['position_physical_mm'],
            fixed_opening_0p10=a['opening_word_0p10mm'],W3_opening_0p10=b['opening_word_0p10mm'],FEM_opening_0p10=fr.get('opening_word_0p10'),
            fixed_opening_0p25=a['opening_word_0p25mm'],W3_opening_0p25=b['opening_word_0p25mm'],FEM_opening_0p25=fr.get('opening_word_0p25'),
            fixed_opening_0p50=a['opening_word_0p50mm'],W3_opening_0p50=b['opening_word_0p50mm'],FEM_opening_0p50=fr.get('opening_word_0p50'),
            fixed_finite_word=a.get('finite_trigger_word',a.get('finite_event_word')),W3_finite_word=b.get('finite_trigger_word',b.get('finite_event_word')),
            FEM_coupled_candidate_word=fr.get('candidate_response_word'),FEM_coupled_window_count=fr.get('coupled_aperture_candidate_count'),
            FEM_pre_candidate_core_strain=fr.get('first_candidate_actual_core_strain'),FEM_loss_over_own_path_peak=fr.get('max_candidate_force_drop_fraction_of_path_peak'),
            fixed_pre_finite_core_strain=float(a['first_finite_core_actual_strain_before']) if prefix=='N2' and a['first_finite_core_actual_strain_before'] else (float(a['first_finite_actual_core_strain_percent'])/100 if prefix=='N3' and a['first_finite_actual_core_strain_percent'] else None),
            W3_pre_finite_core_strain=float(b['first_finite_core_actual_strain_before']) if prefix=='N2' and b['first_finite_core_actual_strain_before'] else (float(b['first_finite_actual_core_strain_percent'])/100 if prefix=='N3' and b['first_finite_actual_core_strain_percent'] else None),
            shared_geometry_input_registration=True,physical_native_input_sha256=g[cid]['inp_sha256'],
            FEM_metadata_sha256=sha(C/'FEM_Results'/cid/'metadata.json'),FEM_metrics_sha256=sha(C/'FEM_Postprocess/Cases'/cid/'metrics.json'),
            FEM_fields_npz_sha256=fr.get('fields_npz_sha256'),FEM_status=fr['status']))
    assert len(joins)==100
    selected=['N2_RL_W12_G0p12_P0','N3_S2_W10_G0p12_P0','N3_S3_W10_G0p03_P0','N2_RR_W10_G0p03_Pm10']
    summary=dict(coverage=fdata['status_counts'],registered_cell_count=len(joins),physical_input_binding_pass=True,
        source_files=[dict(id=k,path=str(p),sha256=sha(p)) for k,p in paths.items()],
        comparison_definition='Common actual Euclidean mouth-distance increment .25mm; beam first saved crossing and FEM three-frame persistence differ. Stable same-U finite event and driven force/aperture window are distinct evidence types.',
        no_fit_or_amplitude_shift=True,no_static_FEM_grid_certificate=True,
        selected_contrasts=[r for r in joins if r['case_id'] in selected],all_registered_cells=joins)
    dump(P/'SAME_GEOMETRY_MODEL_CONTRASTS.json',summary)
    with (P/'SAME_GEOMETRY_MODEL_CONTRASTS.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(joins[0]));w.writeheader();w.writerows(joins)
    examples=[
      dict(id='T1_width_exchange',cases=['N3_S1_W8_G0p03_P0','N3_S1_W10_G0p03_P0','N3_S1_W12_G0p03_P0'],finding='At fixed gap .03mm and position0, the .50mm opening changes from S1 to S3 as nominal physical W reaches12mm; the coupled growth/reduction participant pair changes sign.'),
      dict(id='T2_gap_selectivity',cases=['N3_S2_W10_G0p03_P0','N3_S2_W10_G0p06_P0','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p24_P0'],finding='At W10/p0, small-opening words change with gap while all .25/.50mm words remain S2; force-loss magnitude and candidate windows differ.'),
      dict(id='T3_position_secondary',cases=['N3_S2_W10_G0p12_Pm8','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p12_P8'],finding='At W10/g.12, position−8mm produces secondary S1 opening at .50mm; zero/+8mm do not, with distinct normalized force losses.'),
      dict(id='T4_RL_invariant_word',cases=[cid for cid,r in f.items() if r['family']=='N2_RL'],finding='All20 RL geometries retain S1→S2 at all3 physical opening increments, despite0–14 coupled windows and10 observation signatures.'),
      dict(id='T5_width_minor_vs_major',cases=['N3_S3_W10_G0p06_P0','N3_S3_W12_G0p06_P0'],finding='Width changes the .10mm word from S3→S2 to S1→S3→S2, while both .25/.50mm words remain S3.'),
      dict(id='T6_local_law_contrast',cases=['N2_RL_W12_G0p12_P0'],finding='At .25mm, frozen-root prediction and FEM both report S1→S2; W3 reports S1. Static finite counts/words and11 driven windows remain distinct.'),
      dict(id='T7_middle_contrast',cases=['N3_S2_W10_G0p12_P0'],finding='At .25mm, frozen-root reports S3→S2, W3 reports S3→S2→S1, FEM reports S2; shared physical geometry does not remove reduced-model transfer error.'),
      dict(id='T8_same_opening_different_event',cases=['N3_S3_W10_G0p03_P0'],finding='All3 models report S3 at .25mm, while neither beam finds a finite event and FEM contains an S3+ force/aperture window.'),
    ]
    selected_data=[]
    for e in examples:
        e['registered_cases']=[next(r for r in joins if r['case_id']==cid) for cid in e['cases']]
        if e['id']=='T4_RL_invariant_word':
            rs=[f[cid] for cid in e['cases']];e['window_count_range']=[min(r['coupled_aperture_candidate_count'] for r in rs),max(r['coupled_aperture_candidate_count'] for r in rs)]
            e['exact_words_by_threshold']={k:dict(Counter(r[k] for r in rs)) for k in ['opening_word_0p10','opening_word_0p25','opening_word_0p50']}
        selected_data.append(e)
    dump(P/'STRONG_NUMERICAL_EXAMPLES.json',dict(source_files=summary['source_files'],examples=selected_data))
    print(json.dumps(dict(joined100=True,input_registration_pass=True,example_groups=len(examples),selected_contrasts=[r['case_id'] for r in summary['selected_contrasts']]),ensure_ascii=True))

if __name__=='__main__':run()
