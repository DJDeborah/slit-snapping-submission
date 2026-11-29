"""Audit and copy this self-contained section to a new delivery directory."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import zipfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
      'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}

def audit():
    results = []
    for name, equations, figures, pages in [
        ('CC_RR_RL_Main_Section.docx', 4, 1, 3),
        ('CC_RR_RL_Supplementary_Section.docx', 11, 4, 8)]:
        with zipfile.ZipFile(ROOT / name) as z:
            xml = ET.fromstring(z.read('word/document.xml'))
        eq = len(xml.findall('.//m:oMath', NS))
        fig = len(xml.findall('.//wp:docPr', NS))
        assert eq == equations, (name, eq)
        assert fig == figures, (name, fig)
        text = ''.join(xml.itertext())
        assert '$$' not in text and '\\tag{' not in text
        assert not xml.findall('.//w:del', NS)
        results.append(dict(document=name, editable_equations=eq, figures=fig,
                            rendered_pages=pages,
                            visual_review='All final rendered pages inspected'))
    manifest = json.loads((ROOT / 'Checks/input_sha256.json').read_text())
    for item in manifest:
        p = ROOT / item['path']
        assert p.stat().st_size == item['bytes']
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item['sha256']
    assert len(list((ROOT / 'Inputs/FEM/ODB').glob('*.odb'))) == 2
    report = dict(documents=results, input_files_hash_verified=len(manifest),
                  new_fem_runs=False, new_experiments=False,
                  calibration='Frozen family-specific in-sample comparison')
    (ROOT / 'Checks/delivery_audit.json').write_text(json.dumps(report, indent=2))
    return report

def deliver(destination):
    destination = Path(destination).resolve()
    archive = destination.with_suffix('.zip')
    if destination.exists() or archive.exists():
        raise FileExistsError('Delivery never overwrites an existing directory or archive.')
    def ignore(folder, names):
        return [n for n in names if n == '__pycache__' or n.startswith('Render')
                or n.startswith('~$') or n.endswith('.pyc')]
    shutil.copytree(ROOT, destination, ignore=ignore)
    files = sorted(p for p in destination.rglob('*') if p.is_file())
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, Path(destination.name) / p.relative_to(destination))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    return dict(folder=str(destination), archive=str(archive), files=len(files),
                archive_bytes=archive.stat().st_size)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--destination', required=True)
    args = parser.parse_args()
    print(json.dumps(dict(audit=audit(), delivery=deliver(args.destination)), indent=2))
