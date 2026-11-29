from pathlib import Path
import json,re
from docx import Document
from docx.text.paragraph import Paragraph
from docx.shared import Mm
from PIL import Image
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
s=(O/'Code/polish_documents.py').read_text('utf-8');scope={};exec(s[s.index('class Markup'):s.index("for fn in ['01_")],{'HTMLParser':__import__('html.parser',fromlist=['HTMLParser']).HTMLParser,'Pt':__import__('docx.shared',fromlist=['Pt']).Pt},scope);Markup=scope['Markup']
sc=json.loads((O/'Data/final_si_captions.json').read_text('utf-8'))
vars={'Ujaw':'<i>U</i><sub>jaw</sub>','Uimg':'<i>U</i><sub>img</sub>','wT':'<i>w</i><sub>T</sub>','wB':'<i>w</i><sub>B</sub>','hi':'<i>h</i><sub>i</sub>','Pmax':'<i>P</i><sub>max</sub>','xMi':'<i>x</i><sub>Mi</sub>','xk':'<i>x</i><sub>k</sub>','yk':'<i>y</i><sub>k</sub>','Ucore':'<i>U</i><sub>core</sub>','E*':'<i>E</i><sub>*</sub>'}
def markup(t):
 for a,b in vars.items():t=re.sub(r'(?<![\w])'+re.escape(a)+r'(?![\w])',b,t)
 return t
for n in sc:sc[n]['caption_markup']=markup(sc[n]['caption'])
(O/'Data/final_si_captions.json').write_text(json.dumps(sc,ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['01_Updated_SI','02_Main_Synchronized']:
 d=Document(O/f'{name}.docx')
 for p in d.paragraphs:
  m=re.match(r'^Figure (S?)(\d+)\. ',p.text)
  if not m:continue
  n=int(m[2]);path=O/(f'Figures/Main/Figure_{n}.png' if not m[1] else 'Figures/SI/Figure_S15_part1.png' if n==15 else f'Figures/SI/Figure_S{n:02d}.png')
  if not m[1] or n==10:
   el=p._p.getprevious()
   while el is not None and not el.xpath('.//w:drawing'):el=el.getprevious()
   assert el is not None
   q=Paragraph(el,d._body);q.clear();im=Image.open(path);w=min(166,210*im.width/im.height);q.add_run().add_picture(str(path),width=Mm(w));q.paragraph_format.keep_with_next=True
  if m[1]:p.clear();Markup(p).feed(f'<b>Figure S{n}. {sc[str(n)]["title"]}.</b> '+sc[str(n)]['caption_markup'])
 assert len(d.inline_shapes)==(19 if name.startswith('01') else 6)
 d.save(O/f'{name}.docx')
(O/'SI_Captions.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:17px/1.55 Georgia;max-width:1000px;margin:40px auto}p{margin-bottom:30px}</style>'+''.join(f'<p><b>Figure S{n}. {z["title"]}.</b> '+z['caption_markup']+'</p>' for n,z in sc.items()),encoding='utf-8')
print('FINAL WORD FIGURES REFRESHED')