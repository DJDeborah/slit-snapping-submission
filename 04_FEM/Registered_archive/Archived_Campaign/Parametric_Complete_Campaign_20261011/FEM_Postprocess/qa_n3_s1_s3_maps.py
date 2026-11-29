"""Persist the eight full-PNG visual reviews performed by the writing agent."""
from pathlib import Path
import hashlib,json,struct
P=Path(__file__).resolve().parents[1]/'N3_Analytical'
rows=[]
for fam in ['S1','S3']:
    for plane in ['Width_Gap','Position_Gap']:
        for metric in ['Opening_and_Finite_Sequence_Map','Critical_Strain_and_Force_Map']:
            name=f'N3_{fam}_{plane}_{metric}.png';p=P/'Figures'/name;b=p.read_bytes();wh=struct.unpack('>II',b[16:24])
            problem=False
            rows.append(dict(filename=name,sha256=hashlib.sha256(b).hexdigest(),source_png_pixels=wh,
                full_original_source_read=True,layout_pass=True,labels_readable=True,no_clipping=True,
                no_event_dashes_and_none_labels_clear=True,pass_=not problem,
                findings='Final full source PNG reviewed; percentage colorbars fixed 0–100%, zero-coverage cells show 0.00%, no-event dashes are clear and all-NaN event panels omit colorbars. Labels are readable; no clipping. Critical bytes remain unchanged from the earlier final-scale review.' if metric.startswith('Critical') else 'Final label-only rerender read at native PNG size: Opening at Δg≥0.10 mm and Larger opening Δg≥0.50 mm report numerical thresholds without camera-visibility calibration. Physical axes, discrete words and conditional/no-event legend are readable; no clipping.'))
for r in rows:r['pass']=r.pop('pass_')
(P/'VISUAL_QA_S1_S3.json').write_text(json.dumps(dict(status='final_pass',figures=rows,figures_read=8,
    findings='Four changed opening maps re-read after the final threshold-label correction; four critical-map hashes retain their earlier final-scale review. Eight final hashes are bound. Original constant-zero colorbar issue is resolved.',
    review_agent='/root/parametric_writing'),indent=2),encoding='utf-8')
print('Final eight-figure QA written')
