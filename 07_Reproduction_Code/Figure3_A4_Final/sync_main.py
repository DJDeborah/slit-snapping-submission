from pathlib import Path
import json,re,hashlib
from html.parser import HTMLParser
from docx import Document
from docx.shared import Mm,Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from lxml import etree
O=Path(r'F:\CodexOutputs\Figure3_A4_Restored_20261129');PRE=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
cap=json.loads((O/'Data/caption_markup.json').read_text('utf-8'))['3']
class Markup(HTMLParser):
 def __init__(self,p):super().__init__();self.p=p;self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
 def handle_endtag(self,t):
  if t in self.tags:self.tags.remove(t)
 def handle_data(self,t):
  r=self.p.add_run(t);r.font.name='Arial';r.font.size=Pt(8.7);r.bold='b' in self.tags;r.italic='i' in self.tags;r.font.subscript='sub' in self.tags;r.font.superscript='super' in self.tags or 'sup' in self.tags

def caption(p):
 p.clear();Markup(p).feed(cap);p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=Pt(10.6);p.paragraph_format.keep_together=True;p.paragraph_format.keep_with_next=False

def rep(p,a,b):
 ts=p._p.xpath('.//w:t');text=''.join(t.text or '' for t in ts)
 while a in text:
  k=text.index(a);end=k+len(a);off=0;done=False
  for t in ts:
   v=t.text or '';lo=off;hi=off+len(v);off=hi
   if hi<=k or lo>=end:continue
   t.text=v[:max(0,k-lo)]+(b if not done else '')+(v[max(0,end-lo):] if hi>end else '');done=True
  text=''.join(t.text or '' for t in ts)

def maths(d):return [hashlib.sha256(etree.tostring(x,method='c14n')).hexdigest() for x in d.element.xpath('.//m:oMath')]
d=Document(PRE/'02_Main_Synchronized.docx');mh=maths(d)
replacements={
'(Figure 3i–n)':'(Figure 3i,j)',
'Figure 3k locates each width at its physical neck. The circles mark the geometries checked by FEM, and the diamonds identify the two upper-neck widths used to evaluate the contact moment rate.':'The widths wT and wB refer to the upper and lower terminal necks; stars mark the 8/8-mm reference.',
' (Figure 3l)':'',
' (Figure 3m,n)':'',
'(Figures 4h,i and S11)':'(Figures 3k, 4h,i and S11)'
}
for p in d.paragraphs:
 if p.text.startswith('Figure 3.'):
  image=p._p.getprevious()
  while image is not None and not image.xpath('.//w:drawing'):image=image.getprevious()
  assert image is not None
  q=Paragraph(image,d._body);q.clear();q.add_run().add_picture(str(O/'Figure_3.png'),width=Mm(169));q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.paragraph_format.keep_with_next=True;q.paragraph_format.space_before=Pt(0);q.paragraph_format.space_after=Pt(0);q.paragraph_format.page_break_before=True;q.paragraph_format.line_spacing=1
  caption(p)
 else:
  for a,b in replacements.items():rep(p,a,b)
assert len(d.inline_shapes)==6 and maths(d)==mh
text='\n'.join(p.text for p in d.paragraphs)
assert not any(x in text for x in ['Figure 3i–n','Figure 3l','Figure 3m,n'])
d.save(O/'02_Main_Figure3_Restored.docx');(O/'_tmp/Main_text.txt').write_text(text,encoding='utf-8')
# One-page editable counterpart to the requested A4 PDF.
d=Document();sec=d.sections[0];sec.page_width=Mm(210);sec.page_height=Mm(297);sec.top_margin=Mm(10);sec.bottom_margin=Mm(10);sec.left_margin=Mm(15);sec.right_margin=Mm(15)
p=d.add_paragraph();p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(O/'Figure_3.png'),width=Mm(180));caption(d.add_paragraph());d.save(O/'Figure_3_A4_with_Caption.docx')
(O/'Figure_3_Caption.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:14px/1.5 Arial;max-width:900px;margin:40px auto}</style><p>'+cap+'</p>',encoding='utf-8')
(O/'Figure_3_Caption.txt').write_text(re.sub('<[^>]+>','',cap),encoding='utf-8')
(O/'Data/document_audit.json').write_text(json.dumps({'native_math_preserved':True,'math_objects':len(mh),'inline_main_figures':6,'obsolete_figure3_panel_references':0,'SI_changed':False,'previous_full_figure3_preserved':str(PRE/'Figures/Main/Figure_3.pdf')},indent=2),encoding='utf-8')
print('Standalone A4 Word and synchronized Main saved; native math preserved',flush=True)
