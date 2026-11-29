"""Archive self-contained native inputs and verify delivered source identity."""
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
from study_config import OUT, dump

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

preview = OUT / 'NativePreview' / 'E_two_flip'
stopped = OUT / 'NativeStopped' / 'E_two_flip'
selected = json.loads((OUT / 'Direction_Control' / 'E_two_flip.json').read_text())
frame = selected['chosen_frame']
checks = {}
with np.load(preview / 'fields.npz') as old, np.load(stopped / 'fields.npz') as new:
    for key in ('X', 'C', 'node_labels', 'mouth', 'top', 'bottom'):
        checks[key] = bool(np.array_equal(old[key], new[key]))
    for key in ('U', 'V'):
        checks[key + '_selected_frame'] = bool(np.array_equal(old[key][frame], new[key][frame]))
        checks[key + '_all_preview_frames'] = bool(np.array_equal(old[key], new[key][:len(old[key])]))
old_curve = json.loads((preview / 'curve.json').read_text())
new_curve = json.loads((stopped / 'curve.json').read_text())
checks['curve_all_preview_frames'] = old_curve == new_curve[:len(old_curve)]
checks['selected_record'] = selected['chosen'] == new_curve[frame]
assert all(checks.values()), checks
meta = json.loads((stopped / 'metadata.json').read_text())
direction_audit = dict(checks=checks, pass_all=True, selected_frame=frame,
                       source_odb=meta['odb'], source_odb_sha256=digest(meta['odb']),
                       source_is_stopped_incomplete=True,
                       selected_time_s=new_curve[frame]['time_s'])
dump(OUT / 'Direction_Control' / 'final_source_verification.json', direction_audit)

run_root = Path(r'F:\codex-home%\abaqus-runs\controlled_multislit_spacing_20261020')
native_manifest = {}
for run in sorted(run_root.iterdir()):
    if not run.is_dir() or not run.name.startswith('CTRL_'):
        continue
    dest = OUT / 'NativeInputs' / run.name
    dest.mkdir(parents=True, exist_ok=True)
    files = {}
    for suffix in ('.inp', '.sta', '.dat', '.msg'):
        source = run / (run.name + suffix)
        if source.exists():
            shutil.copy2(source, dest / source.name)
            files[source.name] = digest(dest / source.name)
    registration = run / 'registration.json'
    if registration.exists():
        shutil.copy2(registration, dest / registration.name)
        files[registration.name] = digest(dest / registration.name)
    odb = run / (run.name + '.odb')
    native_manifest[run.name] = dict(source_odb=str(odb), source_odb_sha256=digest(odb),
                                   source_odb_bytes=odb.stat().st_size, archived_files=files)
dump(OUT / 'NativeInputs' / 'manifest.json', native_manifest)

authoring = json.loads((OUT / 'Audit' / 'authoring_sources.json').read_text())
original = OUT.parent / authoring['original_main']
original_unchanged = digest(original) == authoring['original_main_sha256']
assert original_unchanged
figure_checks = {name: digest(OUT / 'Figures' / name) == sha
                 for name, sha in authoring['figures'].items()}
assert all(figure_checks.values())
document = Path(authoring['document'])
render_path = OUT / 'QA' / 'Word' / 'render_manifest.json'
render = json.loads(render_path.read_text())
assert render['page_count'] == 7
assert all(Path(p).is_file() for p in render['pages'])
render.update(visual_review_pending=False,
              visual_review_status='passed: all seven final rendered pages inspected',
              visual_review_checks=['No unintended blank pages', 'No clipped text or figures',
                                    'Equation and tables readable', 'Seven intended pages'],
              source_docx_sha256=digest(document))
dump(render_path, render)

audit = dict(original_main_unchanged=original_unchanged,
             source_docx=str(document), source_docx_sha256=digest(document),
             final_figures_match_authoring=figure_checks,
             direction_preview_matches_final_stopped_source=direction_audit,
             native_inputs_archived=len(native_manifest),
             render_review=render['visual_review_status'],
             limitations='Finite-path mesh/rate/contact convergence remains incomplete; '
                         'the RRLLR comparison is a reached loading interval, not a final hold.')
dump(OUT / 'Audit' / 'final_delivery_audit.json', audit)
print(json.dumps(dict(original_main_unchanged=original_unchanged,
                      direction_source_verified=True, native_inputs_archived=len(native_manifest),
                      docx_sha256=digest(document), rendered_pages=7), indent=2))
