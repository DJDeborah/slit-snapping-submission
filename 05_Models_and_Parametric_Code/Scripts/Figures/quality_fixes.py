from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import re

TITLE='Sequential opening, transverse return and force evolution in slit beams'

def main_fixes(doc,apply):
 apply(doc,lambda s:s.replace('Sequential opening transverse return and force evolution in slit beams',TITLE).replace('six classes A–F of Figure 5:','six classes A–F of Figure 6:').replace('at 5 mm (Figure S5)','at 5 mm (Figure 3k; Figure S5)'))
 for p in doc.paragraphs:
  if re.match(r'^[1-6]\. ',p.text):
   p.paragraph_format.keep_with_next=True
   for r in p.runs:r.bold=True;r.font.size=Pt(12);r.font.color.rgb=RGBColor(0,0,0)
 from inline_notation import inline_math_notation
 inline_math_notation(doc)

def si_fixes(doc,apply):
 pairs=[
 ('Sequential force drop with transverse snapping back from interacting slit instabilities',TITLE),
 ('Figures S1–S18','Figures S1–S22'),('Equations (S1)–(S57)','Equations (S1)–(S60)'),('Tables S1–S9','Tables S1–S10'),
 ('Figures 2–4, 6; experiments','Figures 2–5; experiments'),
 ('Figure 2 of the main text','Figure S2'),
 ('force–energy relations of Figure 4','force–energy relations of Figure S9 and Section S12.1'),
 ('RR–RL comparison in main Figure 2','RR–RL family comparison in main Figure 3'),
 ('RR–RL contrasts in main Figure 2','RR–RL contrasts in main Figure 3'),
  ('Conventions match main Figure 5:','Conventions match main Figure 6:'),
  ('lower-first convention of main Figure 5:','lower-first convention of main Figure 6:'),
 ('branch projections of main Figure 2 and Figure S2','branch projections of Figure S2'),
 ('equilibria R1–R4 of Figure 2','equilibria R1–R4 of Figure S2'),
 ('catalogue in main Figure 6c','catalogue in main Figure 6b and Figure S22'),
 ('Figure 5k,l','Figure 5j,k'),
 ('equilibria drawn in Figure 2','equilibria drawn on the continued Figure S2 state plate'),
 ('matching Figure 5a–c','matching Figure 5a,c,e'),
 ('These position–matching sections correspond to Figure 5g–i.','These are supplementary position and constitutive-coefficient controls; the main Figure 5g–k instead varies the physical S2 position at fixed local laws.'),
 ('Main Text Sections 1 and 5','Main Text Sections 1 and 6'),
 ('Main Text Sections 4 and 5','Main Text Sections 1 and 6'),
 ('Main Section 5 and Figure 6','Main Section 6 and Figure 6'),
 ]
 def fix(s):
  for a,b in pairs:s=s.replace(a,b)
  return s
 apply(doc,fix)
 for p in doc.paragraphs:
  if p.text.startswith('Sections S1–S6 define'):
   p.add_run(' Section S17 adds the root–lip kinematic decomposition and registers the common-observer continuum checks.')
  if p.text.startswith('Equations (S1)–(S60)'):
   p.add_run(' Equations (S58)–(S60) give the finite-event identity and regular-branch velocity; Table S10 registers the narrow-neck FEM checks.')
  if p.text.startswith('Table S10.'):
   p.style='Caption';p.paragraph_format.keep_with_next=True
  if p.style.name.startswith('Heading'):
   for r in p.runs:r.bold=True;r.font.color.rgb=RGBColor(0,0,0)
 for t in doc.tables:
  if t.cell(0,0).text!='Loading':continue
  t.autofit=False
  widths=[.65,1.80,.92,.92,.82,1.07]
  labels=['Load time (s)','Upper release U (mm)','Lower P (N)','Upper P (N)','Change (%)','Max. KE/IE']
  for j,w in enumerate(widths):t.columns[j].width=Inches(w)
  for c,v in zip(t.rows[0].cells,labels):c.text=v
  for row in t.rows[1:]:row.cells[0].text=row.cells[0].text.replace(' s','')
  borders=OxmlElement('w:tblBorders')
  for side in ['top','bottom','left','right','insideH','insideV']:
   b=OxmlElement('w:'+side);b.set(qn('w:val'),'single' if side in ['top','bottom','insideH'] else 'nil');b.set(qn('w:sz'),'6');b.set(qn('w:color'),'A6A6A6');borders.append(b)
  pr=t._tbl.tblPr;old=pr.find(qn('w:tblBorders'))
  if old is not None:pr.remove(old)
  pr.append(borders)
  for i,row in enumerate(t.rows):
   for j,cell in enumerate(row.cells):
    cell.width=Inches(widths[j])
    if i==0:
     sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7E6E6');cell._tc.get_or_add_tcPr().append(sh)
    for p in cell.paragraphs:
     p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
     for r in p.runs:r.font.size=Pt(10);r.bold=i==0
 from inline_notation import inline_math_notation
 inline_math_notation(doc)
