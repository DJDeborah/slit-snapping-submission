from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
import json
R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
d=Document(R/'SI_revised.docx')
for p in list(d.paragraphs):
 if p.text.startswith('Figure S22 Full sixteen placement catalogue — enlarged sheet'):
  p.text=p.text.replace('Figure S22 Full sixteen placement catalogue','Figure S21 — five experimental specimens')
  for r in p.runs:r.bold=True;r.font.size=Pt(11)
 if p.text.startswith('All five original specimen photographs, force histories'):
  p.runs[0].text='Figure S21. '+p.runs[0].text
 if p.text.startswith('The original complete photograph and event-window catalogue'):
  p.runs[0].text='Figure S22. '+p.runs[0].text
 if p.text not in {'Figure S21 Full five specimen experimental cohort','Figure S22 Full sixteen placement catalogue'}:continue
 e=p._p;previous=e.getprevious();following=e.getnext()
 print('Removing redundant heading',p.text,flush=True)
 e.getparent().remove(e)
 for candidate in [previous,following]:
  if candidate is None or candidate.tag!=qn('w:p'):continue
  text=''.join(x.text or '' for x in candidate.iter(qn('w:t')))
  if not text.strip() and not list(candidate.iter(qn('a:blip'))) and list(candidate.iter(qn('w:br'))):candidate.getparent().remove(candidate)
d.save(R/'SI_revised.docx')
ledger=R/'data/SI_readability_changes.json'
entries=json.loads(ledger.read_text(encoding='utf-8'))
for entry in entries:
 if entry['source_image']==50:entry['figure']='Figure S21 — five experimental specimens'
ledger.write_text(json.dumps(entries,indent=2),encoding='utf-8')
