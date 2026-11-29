"""Finalize the recovered artifacts after independent scientific and page review."""
from pathlib import Path
from zipfile import ZipFile
import datetime
import hashlib
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'QA'
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parity = read(QA / 'BILINGUAL_PARITY.json')
figures = {sha(ROOT / 'Figures' / f'G{i}.png') for i in range(1, 13)}
documents = []
equations = []
for lang in ('EN', 'CN'):
    docx = ROOT / 'Manuscripts' / f'Slit_Energy_Integrated_{lang}.docx'
    review = read(QA / f'Recovery_{lang}_visual_review.json')
    render_dir = QA / f'Render_{lang}'
    page_count = read(render_dir / 'render.json')['Pages']
    assert review['result'] == 'pass', review
    assert sorted(review['reviewed_pages']) == list(range(1, page_count + 1))
    pages = [render_dir / f'page-{i:02d}.png' for i in range(1, page_count + 1)]
    assert all(p.exists() and p.stat().st_size > 10000 for p in pages)
    pdf = render_dir / f'Slit_Energy_Integrated_{lang}.pdf'
    assert pdf.exists() and pdf.stat().st_size > 10000
    expected_hash = next(d['sha256'] for d in parity['documents'] if d['language'] == lang)
    assert sha(docx) == expected_hash, f'{lang} changed after the final render'
    with ZipFile(docx) as z:
        xml = ET.fromstring(z.read('word/document.xml'))
        math = xml.findall('.//m:oMath', NS)
        drawings = xml.findall('.//w:drawing', NS)
        equations.append([''.join(m.itertext()) for m in math])
        media_hashes = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()
                        if n.startswith('word/media/') and n.endswith('.png')}
        assert figures <= media_hashes, f'{lang} external figures differ from embedded media'
    assert len(math) == 49 and len(drawings) == 12
    documents.append({'language': lang, 'path': str(docx), 'sha256': sha(docx),
                      'pages': page_count, 'native_math_objects': len(math),
                      'figures': len(drawings), 'visual_review': review,
                      'pdf_sha256': sha(pdf),
                      'page_sha256': {p.name: sha(p) for p in pages}})
assert equations[0] == equations[1]

manifest = read(ROOT / 'manuscript-map.json')
for evidence in manifest['evidence']:
    assert sha(ROOT / evidence['path']) == evidence['sha256'], evidence['id']
for item in read(QA / 'DOF_COMPETITION.json')['source_hashes']:
    assert sha(Path(item['path'])) == item['sha256'], item['path']
assert read(QA / 'writing-audit.json')['pass']
science_review = read(QA / 'Recovery_scientific_review.json')
assert science_review['result'] == 'pass'

result = {
    'completed': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
    'recovered_from_thread': '01a12ebb-394e-70f0-bf92-86ee501b3ed9',
    'documents': documents,
    'scientific_review': science_review,
    'identical_bilingual_math': True,
    'frozen_evidence_hashes_match': True,
    'figure_correspondence': {
        'G1': 'Reference geometry and retained compatible degrees of freedom',
        'G9': 'Distinct conditional energy branches at identical retained openings',
        'G12': 'Same-state relaxation, participation, directional barriers and inverse conditioning'},
    'scope': 'Recovery, numerical consistency and visual review of preserved artifacts. No new equilibria or dynamic validation were calculated.',
    'remaining_scientific_limits': [
        'No controlled monotonic trend with slit count or snap-back suppression was demonstrated',
        'No same-source competing-slit barrier gap or measured large threshold error was established',
        'The late four-slit event load remains mesh sensitive'],
}
(QA / 'RECOVERY_COMPLETION.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'result': 'pass', 'languages': [d['language'] for d in documents],
                  'pages': [d['pages'] for d in documents],
                  'native_math_objects_per_language': 49,
                  'figures_per_language': 12}, ensure_ascii=False))
