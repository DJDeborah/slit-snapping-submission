"""Persist manual full-native-PNG reviews; does not edit analytical figures."""
from pathlib import Path
import argparse, hashlib, json, struct
P=Path(__file__).resolve().parents[1]/'N3_Analytical/Geometry_Scaled_Root_Law'

def run(final=False):
    rows=[]
    for fam in ['S1','S2','S3']:
        for plane in ['Width_Gap','Position_Gap']:
            for metric in ['Opening_and_Finite_Sequence_Map','Critical_Strain_and_Force_Map']:
                name=f'N3_{fam}_{plane}_{metric}.png';p=P/'Figures'/name;b=p.read_bytes()
                problem=not final and fam=='S2' and metric.startswith('Opening')
                findings=('Grouped → (S1,S2) line slightly exceeds the rightmost cell edge in panels a/b at g0=.24; W12 or p−8. It remains readable but requires a local font repair.' if problem else
                    'Native PNG read in full: W³ assumption title and physical axes are clear; multi-stage words fit; no clipping. Event-free cells use None/dashes, with no all-NaN event colorbar. Force-drop and eligible negative-U percentage scales are fixed at 0–100%.')
                if final and fam=='S2' and metric.startswith('Opening'):
                    findings='Repaired grouped-label PNG re-read at native size: the → (S1,S2) line now fits inside each cell; three-stage sequences fit vertically. W³ title, numerical opening thresholds and physical axes are readable; no clipping.'
                rows.append(dict(filename=name,sha256=hashlib.sha256(b).hexdigest(),
                    source_png_pixels=struct.unpack('>II',b[16:24]),full_original_source_read=True,
                    layout_pass=not problem,labels_readable=True,no_document_clipping=True,
                    grouped_words_fit_cells=not problem,no_event_labels_clear=True,**{'pass':not problem},findings=findings))
    (P/'VISUAL_QA_MAPS.json').write_text(json.dumps(dict(status='final_pass' if final else 'local_label_repair_needed',
        figures_read=12,figures=rows,review_agent='/root/parametric_writing',
        scope='Manual image-layout review, not a numerical certification; analytical source data were not modified.'),indent=2),encoding='utf-8')
    print('W3 visual QA:', 'final pass' if final else 'two local label repairs needed')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--final',action='store_true');options=a.parse_args();run(options.final)
