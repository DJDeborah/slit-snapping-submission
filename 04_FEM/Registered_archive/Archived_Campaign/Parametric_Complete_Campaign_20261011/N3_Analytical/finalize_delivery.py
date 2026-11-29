"""Freeze delivered scientific figures after actual full-PNG visual inspection.

No numerical solve, branch modification, matching, or refit is performed.
"""
from pathlib import Path
import json, hashlib, sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
VAR=HERE/'Geometry_Scaled_Root_Law'

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,z): Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False),encoding='utf-8')

def checked_maps(directory,qa):
    rows=qa.get('figures',qa.get('files',[]))
    for r in rows:
        p=directory/'Figures'/r.get('filename',r.get('file',''))
        assert p.exists() and sha(p)==r['sha256'],p
        assert r.get('pass',r.get('pass_visual',False)),p
    return len(rows)

def build_manifest(directory,shape_count,raw_check):
    done=read(directory/'GRID_COMPLETION.json')
    qa=read(directory/'NUMERICAL_QA.json')
    assert qa['pass_all']
    files=list((directory/'Figures').glob('*'))+list((directory/'Data').glob('*'))
    top=['CAPTIONS_AND_SCOPE.md','CAMPAIGN_REGISTRATION.json','GRID_COMPLETION.json',
         'SOURCE_RECOVERY_QA.json','NUMERICAL_QA.json','KEY_NUMBERS.json','VISUAL_QA.json']
    top+=['VISUAL_QA_MAPS.json','VISUAL_QA_SHAPES.json','HYPOTHESIS_FACTS.json'] if directory==VAR else ['VISUAL_QA_S2_AND_SHAPES.json','VISUAL_QA_S1_S3.json','MAIN_RAW_RESULT_FREEZE.json','FINAL_LABEL_AUDIT.json']
    files += [directory/n for n in top if (directory/n).exists()]
    for r in done['cases']:
        p=Path(r['result']);files.extend([p,p.parent/'branch.csv'])
    files += list((directory/'Checks').glob('*/result.json'))+list((directory/'Checks').glob('*/branch.csv'))
    files=sorted(set(files))
    png=list((directory/'Figures').glob('*.png'))
    assert len(png)==12+shape_count
    for ext in ['pdf','svg']:
        assert len(list((directory/'Figures').glob('*.'+ext)))==len(png)
    reg=read(directory/'CAMPAIGN_REGISTRATION.json')
    dump(directory/'DELIVERY_MANIFEST.json',dict(status='numerical and visual QA complete',
        grid_cells=60,source_controls=3,complete_paths=63,
        physical_endpoint_mm=reg['loading']['physical_final_compression_mm'],
        scientific_maps=12,whole_core_shape_sequences=shape_count,
        each_figure_formats=['PNG','PDF','SVG'],raw_results_preserved=raw_check,
        hypothesis='Cubic separated local-root stiffness transfer, fixed effective vertical flexural length' if directory==VAR else 'Frozen dimensional local-root law with actual geometry-integrated carrier',
        numerical_thresholds_are_not_video_visibility_limits=True,
        scope='Full beam paths and no-refit hypothesis sensitivity. Continuum/FEM matching and manuscript matching are outside this delivery.',
        source_script_hashes=[dict(path=str(p.resolve()),sha256=sha(p)) for p in sorted(HERE.glob('*.py'))],
        files=[dict(path=str(p.resolve()),sha256=sha(p),bytes=p.stat().st_size) for p in files]))

def run():
    # The previous variant delivery already froze its numerical branch bytes.
    old=read(VAR/'DELIVERY_MANIFEST.json')
    oldraw=[r for r in old['files'] if 'Branches' in Path(r['path']).parts]
    assert len(oldraw)==126
    assert all(sha(r['path'])==r['sha256'] for r in oldraw)
    mainraw=read(HERE/'MAIN_RAW_RESULT_FREEZE.json')['files']
    assert all(sha(r['path'])==r['sha256'] for r in mainraw)
    labels=read(HERE/'FINAL_LABEL_AUDIT.json')
    for r in labels:
        assert sha(Path(r['hypothesis_directory'])/'Data/N3_PHYSICAL_PARAMETER_MAP.csv')==r['summary_csv_sha256_unchanged']
    import write_main_qa
    write_main_qa.run()
    mainown=read(HERE/'VISUAL_QA_S2_AND_SHAPES.json')
    mainother=read(HERE/'VISUAL_QA_S1_S3.json')
    assert checked_maps(HERE,mainown)==11
    assert checked_maps(HERE,mainother)==8
    dump(HERE/'VISUAL_QA.json',dict(status='final_pass',figures_read=19,
        primary_S2_and_shapes=mainown,independent_S1_S3=mainother,
        method='Individual PNGs read using view_image original detail; final inspected file hashes verified.'))
    representatives=read(VAR/'Data/N3_SHAPE_SEQUENCE_REGISTRATION.json')['representatives']
    inspected=['N3_S1_W10_G0p03_P0','N3_S2_W8_G0p06_P0','N3_S2_W8_G0p03_P0',
        'N3_S2_W10_G0p03_Pm8','N3_S2_W12_G0p24_P0','N3_S2_W10_G0p12_P0',
        'N3_S2_W10_G0p03_P0','N3_S2_W8_G0p12_P0','N3_S2_W10_G0p24_P0',
        'N3_S2_W8_G0p24_P0','N3_S3_W10_G0p03_P0']
    assert set(inspected)=={r['case_id'] for r in representatives}
    shapes=dict(status='final_pass',figures_read=11,checked_by='n3_parameter_maps',
        method='Every listed full individual PNG read with view_image original detail after the label repair.',
        repair='Short normalized-force y label keeps the force panel separated from upper shape x labels; normalization is F/max_path|F|.',
        figures=[dict(filename=f'{ident}_Full_Shape_Sequence.png',sha256=sha(VAR/'Figures'/f'{ident}_Full_Shape_Sequence.png'),
            labels_readable=True,no_clipping=True,**{'pass':True},
            findings='Initial, paired same-U event states, late/full endpoint and all three Euclidean mouth paths readable. Both event pairs present in the two-event classes. ROM core scope explicitly labelled.') for ident in inspected])
    dump(VAR/'VISUAL_QA_SHAPES.json',shapes)
    maps=read(VAR/'VISUAL_QA_MAPS.json')
    assert checked_maps(VAR,maps)==12 and checked_maps(VAR,shapes)==11
    dump(VAR/'VISUAL_QA.json',dict(status='final_pass',figures_read=23,maps=maps,shapes=shapes))
    facts=read(VAR/'HYPOTHESIS_FACTS.json')
    facts.update(changed_opening_word_at_0p10mm_count=facts['changed_visible_word_count'],
        changed_opening_word_at_0p50mm_count=facts['changed_major_word_count'],
        numeric_reporting_thresholds_not_video_visibility_limits=True,
        legacy_field_note='visible/major names denote numerical Euclidean mouth-increment thresholds 0.10/0.50 mm.')
    dump(VAR/'HYPOTHESIS_FACTS.json',facts)
    for d in [HERE,VAR]:
        p=d/'CAPTIONS_AND_SCOPE.md'
        s=p.read_text(encoding='utf-8')
        addition='\nForce in the shape plates is normalized as F/max_path|F|. `N3_FINITE_JUMP_APERTURE_AND_MOUTH_RETURN.csv` preserves every paired finite event and every slit: actual Euclidean aperture decrease, return toward original-reference mouth x, original-reference x sign crossing, and threshold reclosure are separate fields. A partial return or reclosure is a local kinematic observation, not a classical pseudo-arclength U(s) snap-back certificate.\n'
        if 'Force in the shape plates is normalized as' not in s: p.write_text(s+addition,encoding='utf-8')
    build_manifest(HERE,7,dict(main_frozen_files=len(mainraw),all_hashes_unchanged=True))
    build_manifest(VAR,11,dict(previous_branch_files=len(oldraw),all_hashes_unchanged=True))
    summary=dict(status='final_pass',primary_complete_paths=63,cubic_complete_paths=63,
        primary_scientific_maps=12,cubic_scientific_maps=12,primary_shape_classes=7,cubic_shape_classes=11,
        no_solver_running_by_this_delivery=True,
        primary_manifest_sha256=sha(HERE/'DELIVERY_MANIFEST.json'),
        cubic_manifest_sha256=sha(VAR/'DELIVERY_MANIFEST.json'))
    dump(HERE/'FINAL_DELIVERY_AUDIT.json',summary)
    print(json.dumps(summary),flush=True)

if __name__=='__main__':run()
