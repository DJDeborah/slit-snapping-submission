from pathlib import Path
from docx import Document
import re
ROOT=Path(__file__).resolve().parents[1];path=ROOT/'Manuscripts/State_Based_Main_20261021.docx'
d=Document(path)
for p in d.paragraphs:
 if p.style.name=='Caption' and '_' in p.text:
  txt=p.text.replace('/d_i is','/d_i0 is');p.clear()
  n=0
  for m in re.finditer(r'([A-Za-z])_([A-Za-z][0-9]?)',txt):
   p.add_run(txt[n:m.start()]);p.add_run(m[1]).italic=True;p.add_run(m[2]).font.subscript=True;n=m.end()
  p.add_run(txt[n:])
  # Restore the figure-number label without altering symbol formatting.
  first=p.runs[0]
  lab,tail=first.text.split('. ',1);first.text=lab+'. ';first.bold=True
  from docx.oxml import OxmlElement
  from docx.text.run import Run
  rr=OxmlElement('w:r');first._r.addnext(rr);Run(rr,p).text=tail
shape=d.inline_shapes[-1];rid=shape._inline.xpath('.//a:blip')[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
d.part.related_parts[rid]._blob=(ROOT/'Figures/Figure_6_Force_and_Signed_Motion.png').read_bytes()
d.save(path)
print('Caption subscripts repaired; final Figure6 replaced at unchanged size.')
