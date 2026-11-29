from pathlib import Path
from docx import Document
from docx.shared import Mm
from docx.text.paragraph import Paragraph
from PIL import Image
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
def rep(p,a,b):
 ts=p._p.xpath('.//w:t');text=''.join(t.text or '' for t in ts)
 while a in text:
  k=text.index(a);end=k+len(a);off=0;done=False
  for t in ts:
   v=t.text or '';lo=off;hi=off+len(v);off=hi
   if hi<=k or lo>=end:continue
   t.text=v[:max(0,k-lo)]+(b if not done else '')+(v[max(0,end-lo):] if hi>end else '');done=True
  text=''.join(t.text or '' for t in ts)
for name in ['01_Updated_SI','02_Main_Synchronized']:
 d=Document(O/f'{name}.docx')
 for p in d.paragraphs:
  rep(p,'closed (Figure 4).','closed (Figure 3i–n).');rep(p,'Figure 3 tests the distinct crossbar fixtures.','Figure 3a–h tests the distinct crossbar fixtures.');rep(p,'cohort of Figure 5a','cohort of Figure 4a');rep(p,'Figures S1–S15 and Tables','Figures S1–S18 and Tables')
  if p.text.startswith('Figure 6.') and name.startswith('02'):
   q=Paragraph(p._p.getprevious(),d._body);q.clear();path=O/'Figures/Main/Figure_6.png';im=Image.open(path);q.add_run().add_picture(str(path),height=Mm(152));q.paragraph_format.keep_with_next=True;q.paragraph_format.page_break_before=False
  if p.text.startswith('Figure S2.') and name.startswith('01'):
   q=Paragraph(p._p.getprevious(),d._body);q.clear();q.add_run().add_picture(str(O/'Figures/SI/Figure_S02.png'),width=Mm(166));q.paragraph_format.keep_with_next=True
 d.save(O/f'{name}.docx');(O/f'_tmp/{name}_text.txt').write_text('\n'.join(p.text for p in d.paragraphs),encoding='utf-8')
print('FINAL SPACING AND REFERENCES UPDATED')