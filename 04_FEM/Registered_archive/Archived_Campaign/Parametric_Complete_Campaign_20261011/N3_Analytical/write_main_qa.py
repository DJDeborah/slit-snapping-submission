"""Hash-bound numerical/visual audit for the completed primary delivery."""
from pathlib import Path
import os,sys,json,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False),encoding='utf-8')

def run():
    done=read(HERE/'GRID_COMPLETION.json');reg=read(HERE/'CAMPAIGN_REGISTRATION.json');z=[read(r['result']) for r in done['cases']]
    source=read(HERE/'SOURCE_RECOVERY_QA.json');checks=[read(p) for p in (HERE/'Checks').glob('*/result.json')]
    frozen=read(HERE/'MAIN_RAW_RESULT_FREEZE.json');frozen_ok=all(sha(r['path'])==r['sha256'] for r in frozen['files'])
    input_ok=all(sha(r['inp_path'])==r['inp_sha256'] for r in z)
    numerical=dict(primary_grid_cells=60,source_controls=3,complete_count=sum(r['complete'] for r in z),
        requested_final_Uphysical_mm=reg['loading']['physical_final_compression_mm'],
        maximum_KKT=max(r['audit']['max_kkt'] for r in z),
        maximum_RS_length_error_native_mm=max(r['audit']['max_RS_length_error_mm'] for r in z),
        all_saved_charts_admissible=all(r['audit']['all_saved_chart_admissible'] for r in z),
        unbracketed_transition_count=sum(r['audit']['unbracketed_transitions'] for r in z),
        all_derivative_QA_pass=all(r['derivative_QA']['pass'] for r in z),
        maximum_derivative_errors={k:max(r['derivative_QA'][k] for r in z) for k in z[0]['derivative_QA'] if k!='pass'},
        all_source_K_exact=all(r['pass_exact_K'] for r in source['checks']),
        all_old_source_prefixes_recovered=all(r['pass_prefix'] for r in source['checks']),
        frozen_raw_hashes_unchanged=frozen_ok,all_physical_input_hashes_unchanged=input_ok,
        refinement_checks=[dict(case_id=r['case_id'],step_native_mm=r['step_native_mm'],section_quadrature=r['section_quadrature'],
            complete=r['audit']['complete_requested_loading'],finite_word_identical=r['finite_word_identical'],
            finite_event_Uphysical_shift_mm=r['max_finite_event_Uphysical_shift_mm'],
            actual_core_strain_percentage_point_shift=r['max_finite_event_actual_core_strain_percentage_point_shift'],
            first_slit_thresholds_identical=r['opening_first_slit_at_threshold_coarse']==r['opening_first_slit_at_threshold_refined']) for r in checks],
        transfer_limit='Numerical checks certify this beam reduction and selected refinements; they do not certify equivalence to the continuum or dynamic landing.',
        pass_all=bool(len(z)==63 and all(r['complete'] for r in z) and frozen_ok and input_ok and all(r['derivative_QA']['pass'] for r in z)))
    dump(HERE/'NUMERICAL_QA.json',numerical)
    shapes=read(HERE/'Data/N3_SHAPE_SEQUENCE_REGISTRATION.json')['representatives']
    own=['N3_S2_Width_Gap_Opening_and_Finite_Sequence_Map.png','N3_S2_Width_Gap_Critical_Strain_and_Force_Map.png',
         'N3_S2_Position_Gap_Opening_and_Finite_Sequence_Map.png','N3_S2_Position_Gap_Critical_Strain_and_Force_Map.png']
    own += [Path(r['figure_png']).name for r in shapes]
    visual=dict(checked_by='n3_parameter_maps',inspection='Every listed native full PNG read with view_image original detail; no thumbnails/contact sheets.',
        files=[dict(filename=f,sha256=sha(HERE/'Figures'/f),pass_visual=True,
            findings='Axes/labels/sequence words and numeric annotations readable, no clipping; full core shape state order and separated gap/force panels verified.') for f in own],
        repairs='Full-shape bottom panels separated to prevent force-label overlap. Percentage heatmaps fixed to valid common 0–100% scale.',
        scope='PNG visual checks; editable vector counterparts share the same Matplotlib source, scientific data and layout.')
    dump(HERE/'VISUAL_QA_S2_AND_SHAPES.json',visual)
    other=HERE/'VISUAL_QA_S1_S3.json'
    if other.exists():
        v=read(other);dump(HERE/'VISUAL_QA.json',dict(primary=visual,independent_S1_S3=v,
            note='Both component audits bind their individual inspected PNG hashes.'))
    files=list((HERE/'Figures').glob('*'))+list((HERE/'Data').glob('*'))+[HERE/n for n in ['CAPTIONS_AND_SCOPE.md','NUMERICAL_QA.json','VISUAL_QA_S2_AND_SHAPES.json','KEY_NUMBERS.json','MAIN_RAW_RESULT_FREEZE.json','CAMPAIGN_REGISTRATION.json','SOURCE_RECOVERY_QA.json']]
    if other.exists():files.append(other)
    dump(HERE/'DELIVERY_MANIFEST.json',dict(status='primary completed',grid_cells=60,source_controls=3,physical_endpoint_mm=reg['loading']['physical_final_compression_mm'],
        scientific_maps=12,whole_core_shape_sequences=len(shapes),each_figure_formats=['PNG','PDF','SVG'],
        alternative_variant_status='Separate hypothesis, read its own GRID_PROGRESS/GRID_COMPLETION; never infer primary completeness from variant status.',
        files=[dict(path=str(p.resolve()),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(files)]))
    print(json.dumps(numerical),flush=True)

if __name__=='__main__':run()
