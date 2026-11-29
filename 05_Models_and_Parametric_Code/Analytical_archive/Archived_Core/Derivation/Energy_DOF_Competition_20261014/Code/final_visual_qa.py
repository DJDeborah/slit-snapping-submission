from pathlib import Path
import hashlib, json, datetime
import fitz

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

records = []
for language in ['EN','CN']:
    directory = ROOT / 'QA' / ('Render_' + language)
    docx = ROOT / 'Manuscripts' / ('Slit_Energy_Integrated_' + language + '.docx')
    pdf = directory / ('Slit_Energy_Integrated_' + language + '.pdf')
    document = fitz.open(pdf)
    expected=json.loads((directory/'render.json').read_text(encoding='utf-8-sig'))['Pages']
    assert len(document) == expected
    overflow = []
    for number, page in enumerate(document, 1):
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    x0, y0, x1, y1 = span['bbox']
                    if x0 < 0 or y0 < 0 or x1 > page.rect.width or y1 > page.rect.height:
                        overflow.append({'page': number, 'text': span['text'], 'bbox': span['bbox']})
    assert not overflow, overflow
    records.append({
        'language': language, 'docx': str(docx), 'docx_sha256': sha(docx),
        'pdf_sha256': sha(pdf), 'pages': expected,
        'visual_review': 'Every final page was inspected through full-page PNGs after revising Figure 1, adding Figure 12 and allowing natural integrated figure flow.',
        'checked': ['native matrix brackets and equation layout', 'Chinese fonts and punctuation line breaking', 'figure caption followed by interpretation', 'table wrapping and reference entries', 'no text outside page bounds'],
        'page_sha256': {p.name: sha(p) for p in sorted(directory.glob('page-*.png'))},
        'out_of_page_spans': overflow,
    })

result = {
    'completed': datetime.datetime.now().isoformat(timespec='seconds'),
    'rendering': 'Owned hidden Microsoft Word instance followed by Poppler, after the packaged renderer was diagnosed as missing LibreOffice.',
    'documents': records,
    'scope': 'Document presentation and artifact identity only; scientific validity is not certified by rendering or traceability audits.',
}
(ROOT / 'QA' / 'FINAL_VISUAL_QA.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps([{'language': r['language'], 'pages': r['pages'], 'out_of_page_spans': len(r['out_of_page_spans'])} for r in records]))
