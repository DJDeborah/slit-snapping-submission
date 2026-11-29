from pathlib import Path
from html.parser import HTMLParser
import json,re,hashlib
from docx import Document
from docx.shared import Pt
from lxml import etree
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
cap=json.loads((O/'Data/final_main_captions.json').read_text('utf-8'))
a='(m,n) At the circled designs, model and FEM both show transfer to the upper slit in RR and sustained lower opening in RL, with differing aperture magnitudes.'
b='(m,n) Aperture histories at the circled designs. Solid curves denote the model; open circles and squares denote lower- and upper-slit FEM results. Both show upper-slit transfer in RR and sustained lower opening in RL, with differing aperture magnitudes.'
assert a in cap['3'] or b in cap['3'];cap['3']=cap['3'].replace(a,b)
class Markup(HTMLParser):
 def __init__(self,p):super().__init__();self.p=p;self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
 def handle_endtag(self,t):
  if t in self.tags:self.tags.remove(t)
 def handle_data(self,t):
  r=self.p.add_run(t);r.font.name='Times New Roman';r.font.size=Pt(9.5);r.bold='b' in self.tags;r.italic='i' in self.tags;r.font.subscript='sub' in self.tags;r.font.superscript='super' in self.tags or 'sup' in self.tags
p=O/'02_Main_Synchronized.docx';d=Document(p)
def maths(d):return [hashlib.sha256(etree.tostring(x,method='c14n')).hexdigest() for x in d.element.xpath('.//m:oMath')]
original=maths(d)
for p in d.paragraphs:
 if p.text.startswith('Figure 3.'):
  el=p._p.getprevious()
  while el is not None and not el.xpath('.//w:drawing'):el=el.getprevious()
  rid=el.xpath('.//a:blip/@r:embed')[0];d.part.related_parts[rid]._blob=(O/'Figures/Main/Figure_3.png').read_bytes()
  p.clear();Markup(p).feed(cap['3'])
assert len(d.inline_shapes)==6 and original==maths(d)
d.save(O/'02_Main_Synchronized.docx')
(O/'_tmp/02_Main_Synchronized_text.txt').write_text('\n'.join(p.text for p in d.paragraphs),encoding='utf-8')
(O/'Data/final_main_captions.json').write_text(json.dumps(cap,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Main_Captions.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:17px/1.55 Georgia;max-width:1000px;margin:40px auto}p{margin-bottom:30px}</style>'+''.join('<p>'+t+'</p>' for t in cap.values()),encoding='utf-8')
(O/'Main_Captions.txt').write_text('\n\n'.join(re.sub('<[^>]*>','',t) for t in cap.values()),encoding='utf-8')
print('Main Figure 3 and caption synchronized; all native math preserved')
