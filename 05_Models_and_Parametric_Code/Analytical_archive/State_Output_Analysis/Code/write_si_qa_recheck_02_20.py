"""Record completed full-resolution visual inspection; this script does not perform visual QA."""
from pathlib import Path
import datetime
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'Manuscripts/State_Based_Supporting_Information_20261021.docx'
QA = ROOT / 'QA/State_Based_Supporting_Information_20261021'
OLD = ROOT / 'Analysis/SI_QA_pages_01_20.json'
OUT = ROOT / 'Analysis/SI_QA_recheck_02_20.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

prior = json.loads(OLD.read_text(encoding='utf-8-sig'))
old_pages = {p['page']: p for p in prior['pages']}
notes = {
 2: 'Notation and cohort register readable; the previously blue Heading3 labels now render black.',
 3: 'Equations S1-S5 and symbol register complete; whitespace before the next figure is intentional.',
 4: 'Figure S1, terminal geometry and Equations S6-S9 complete; the S10 lead-in no longer strands at the page bottom.',
 5: 'Equation S10 lead-in is kept with its equation; S10-S17 show all operands, subscripts and equation numbers.',
 6: 'Equations S18-S23, critical cone and bordered matrix complete; headings render black.',
 7: 'Equations S24-S29 and both inline derivative expressions complete; Schur assumptions and contact distinctions remain explicit.',
 8: 'Figure S2 and full caption readable; Equation S30 complete; headings black.',
 9: 'Equations S31-S36 complete; conditional relaxation, output transmission and the continuum distinction remain explicit.',
10: 'Equations S37-S46 complete, including plane-stress condensation, penalty tangent and continuation system; no clipping.',
11: 'Equations S47-S48 and energy-channel definitions complete. Blank lower region precedes a full figure block; no missing content.',
12: 'Figure S3, full caption and Equations S49-S50 complete; continuation text reaches the page bottom normally.',
13: 'Figure S4, full caption and Equations S51-S52 complete; black subsection heading and matrix entries are readable.',
14: 'Equation S53 and released-facet certificate readable. Stable-source versus post-release source distinction preserved.',
15: 'Figure S5, all four panels and complete caption readable; no panel-label, legend or caption overlap.',
16: 'Complete nine-panel Figure S6 and full caption retained; following S4 headings have body text on the same page.',
17: 'Figure S7, both aperture plots and caption readable; text continues normally to page 18.',
18: 'Parameter and fixed-geometry intervention text complete. Lower whitespace precedes the full-page Figure S8 block.',
19: 'Figure S8, all four panels, numerical annotations and complete caption readable; no overlap or clipping.',
20: 'Complete Figure S9, caption and S5 opening text visible; no clipped configurations or parameter values.',
}
records = []
for n in range(1, 21):
    path = QA / f'page-{n:02d}.png'
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    size = list(struct.unpack('>II', data[16:24]))
    record = {
        'page': n, 'path': str(path), 'sha256': digest,
        'pixel_dimensions': size,
        'prior_sha256': old_pages[n]['sha256'],
        'pixels_unchanged_from_initial_qa': digest == old_pages[n]['sha256'],
        'status': 'pass',
    }
    if n == 1:
        assert record['pixels_unchanged_from_initial_qa'], 'Page 1 requires a new visual inspection.'
        record.update(viewed='Inherited prior individual original-resolution inspection after SHA256 equality check.',
                      notes=old_pages[n]['notes'])
    else:
        record.update(viewed='tools.view_image detail=original; individual complete page re-inspected.', notes=notes[n])
    records.append(record)

result = {
    'reviewed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'reviewer': 'local_theory',
    'scope': 'Final rerender: nineteen individual full-resolution pages 2-20 re-inspected; page 1 inherited only after exact PNG hash equality. No DOCX edits or Word/COM used.',
    'document_path': str(DOC), 'document_sha256_at_log_time': sha(DOC),
    'render_directory': str(QA), 'total_rendered_pages': len(list(QA.glob('page-*.png'))),
    'prior_qa_path': str(OLD), 'prior_qa_sha256': sha(OLD),
    'pages_reinspected': list(range(2, 21)), 'pages_inherited_unchanged': [1],
    'native_equations_visually_reinspected': 'S1-S53, including the two inline derivative objects on page 7',
    'figures_visually_reinspected': 'S1-S9; all panels and full captions',
    'tables_in_this_page_range': 0,
    'overall_status': 'PASS: original two reported issues resolved; no new layout or equation-rendering defect detected.',
    'resolved_issues': [
        {'prior_id': 'SI01', 'pages': [2,6,8,9,13], 'resolution_verified': 'Previously blue Heading3 text is black in the final render.'},
        {'prior_id': 'SI02', 'pages': [4,5], 'resolution_verified': 'Short chord-rotation lead-in moved with Equation S10 to page 5.'},
    ],
    'remaining_issues': [],
    'negative_findings': [
        'No blank equation operands or missing glyphs detected.',
        'No clipped figure, equation number, caption or text detected.',
        'No overlapping labels or stranded short equation lead-ins detected in this page range.',
        'No new scientific cross-reference mismatch detected in inspected displayed references; this is not an exhaustive literature-fact audit.',
    ],
    'pages': records,
}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'output': str(OUT), 'document_sha256': result['document_sha256_at_log_time'],
                  'pages_reinspected': result['pages_reinspected'], 'page_1_hash_inheritance': True,
                  'status': 'PASS'}, ensure_ascii=False))
