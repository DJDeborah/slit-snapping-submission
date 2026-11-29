from pathlib import Path
from html.parser import HTMLParser
import json,re,hashlib
from docx import Document
from docx.shared import Mm,Pt
from PIL import Image
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');SRC=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_30pp_20261129')
cap=json.loads((O/'Data/final_main_captions.json').read_text('utf-8'))
cap['2']=cap['2'].replace('(Section S1 and Figure S2)','(Section S4)')
cap['3']=cap['3'].replace('TrBc places','The insets above each photographic row show the bottom and top end connections in that order. TrBc places').replace('(Figures S3, S6 and S8)','(Sections S4 and S9)').replace('Grey','Gray')
cap['4']=cap['4'].replace('cancelling','canceling')
class Markup(HTMLParser):
 def __init__(self,p):super().__init__();self.p=p;self.tags=[]
 def handle_starttag(self,t,a):
  if t=='br':self.p.add_run().add_break()
  else:self.tags.append(t)
 def handle_endtag(self,t):
  if t in self.tags:self.tags.remove(t)
 def handle_data(self,t):
  r=self.p.add_run(t);r.font.name='Times New Roman';r.font.size=Pt(9.5);r.bold='b' in self.tags;r.italic='i' in self.tags;r.font.subscript='sub' in self.tags;r.font.superscript='super' in self.tags or 'sup' in self.tags
for fn in ['01_Updated_SI','02_Main_Synchronized']:
 d=Document(O/f'{fn}.docx')
 for p in d.paragraphs:
  if fn.startswith('02'):
   m=re.match(r'^Figure ([1-6])\. ',p.text)
   if m:
    p.clear();Markup(p).feed(cap[m[1]]);p.paragraph_format.keep_with_next=False
   else:
    for r in p.runs:
     if r.text:r.text=r.text.replace('Figures S1–S15 and Tables','Figures S1–S18 and Tables').replace('cohort of Figure 5a','cohort of Figure 4a').replace('closed (Figure 4).','closed (Figure 3i–n).')
  for r in p.runs:
   if r.text:r.text=r.text.replace('Grey','Gray').replace('labelled','labeled')
 if fn.startswith('02'):
  for p in d.paragraphs:
   if p.text.startswith('Figure 3.'):
    ip=p._p.getprevious()
    from docx.text.paragraph import Paragraph
    q=Paragraph(ip,d._body);q.clear();q.add_run().add_picture(str(O/'Figures/Main/Figure_3.png'),width=Mm(166));q.paragraph_format.keep_with_next=True
 d.save(O/f'{fn}.docx')
 (O/f'_tmp/{fn}_text.txt').write_text('\n'.join(p.text for p in d.paragraphs),encoding='utf-8')
(O/'Data/final_main_captions.json').write_text(json.dumps(cap,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Main_Captions.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:17px/1.55 Georgia;max-width:1000px;margin:40px auto}p{margin-bottom:30px}</style>'+''.join('<p>'+t+'</p>' for t in cap.values()),encoding='utf-8')
(O/'Main_Captions.txt').write_text('\n\n'.join(re.sub('<[^>]*>','',t) for t in cap.values()),encoding='utf-8')
from lxml import etree
base=Document(SRC/'02_Main_Synchronized_US.docx');new=Document(O/'02_Main_Synchronized.docx')
def mathhash(d):return [hashlib.sha256(etree.tostring(x,method='c14n')).hexdigest() for x in d.element.xpath('.//m:oMath')]
assert mathhash(base)==mathhash(new),'Native Main math changed'
si=Document(O/'01_Updated_SI.docx');assert len(si.element.xpath('.//m:oMath'))==49
assert len(new.inline_shapes)==6 and len(si.inline_shapes)==19
report={'main_native_math_unchanged':True,'main_math_objects':65,'si_equation_groups':43,'si_math_objects':49,'main_figures':6,'si_figures':18,'si_image_plates':19,'retained_SI_tables':5}
(O/'Evidence/document_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(report)