from pathlib import Path
from copy import deepcopy
import difflib,re,sys,json,zipfile,io
from PIL import Image
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from lxml import etree
W=Path(__file__).parent;OUT=Path(r'F:\CodexOutputs\日常小问题\Ju_Professor_Review_20261129');T=OUT/'_tmp';PL=T/'plates';J=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-11-28');OLD=Path(r'F:\CodexOutputs\日常小问题\Ju_Figure_Review_20261129');R2=OLD.with_name(OLD.name+'_R2');sys.stdout.reconfigure(encoding='utf8')
JM=J/'(Manuscript) Sequential Snapping 2026-11-29 (Ju).docx';JS=J/'(SI) Sequential Snapping 2026-11-29 (Ju).docx';SHORT=J/'Submission_20261129_form/02_SI_Concise_Integrated_20261129.docx'
def tx(p):return ''.join(p._p.xpath('.//w:t/text()|.//m:t/text()'))
def shade(r):
 r.font.color.rgb=RGBColor.from_string('0057B8');e=OxmlElement('w:shd');e.set(qn('w:fill'),'EAF3FF');r._r.get_or_add_rPr().append(e);return r
def revision(p,new,old=None):
 raw=p.text if old is None else old
 source=[]
 for r in p.runs:
  source+=[r]*len(r.text)
 oldtokens=list(re.finditer(r"\s+|[\w]+|[^\w\s]",raw))
 newtokens=re.findall(r"\s+|[\w]+|[^\w\s]",new)
 p.clear()
 for tag,i,j,k,l in difflib.SequenceMatcher(None,[m[0] for m in oldtokens],newtokens,autojunk=False).get_opcodes():
  if l<=k:continue
  if tag!='equal':shade(p.add_run(''.join(newtokens[k:l])));continue
  a,b=oldtokens[i].start(),oldtokens[j-1].end()
  if len(source)!=len(raw):p.add_run(raw[a:b]);continue
  while a<b:
   e=a+1
   while e<b and source[e] is source[a]:e+=1
   nr=p.add_run(raw[a:e]);props=source[a]._r.rPr
   if props is not None:nr._r.insert(0,deepcopy(props))
   a=e
 return p
def note(d,p,t):
 rr=[r for r in p.runs if r.text.strip()]
 if rr:d.add_comment(rr[0],text=t,author='Revision notes',initials='RN')
def npafter(ref):
 x=OxmlElement('w:p');ref._p.addnext(x);return Paragraph(x,ref._parent)
def rem(p):
 if p._p.getparent() is not None:p._p.getparent().remove(p._p)
def capture_image(p,path,w,h):
 ww,hh=Image.open(path).size;wid=min(w,h*ww/hh);p.alignment=Align.CENTER
 p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
 sh=p.add_run().add_picture(str(path),width=Mm(wid));sh._inline.docPr.set('descr',path.stem);return wid
def compact(p,pt=10):
 pf=p.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(3);pf.line_spacing=1.04;pf.first_line_indent=Pt(0);pf.keep_with_next=False;pf.keep_together=False
 for r in p.runs:r.font.size=Pt(pt)
def nocompress(d):
 if not d.settings.element.xpath('./w:doNotAutoCompressPictures'):d.settings.element.append(OxmlElement('w:doNotAutoCompressPictures'))
def us(s):
 dic={'neighbour':'neighbor','colour':'color','behaviour':'behavior','centre':'center','catalogue':'catalog','normalis':'normaliz','characteris':'characteriz','modelling':'modeling','modelled':'modeled','labelled':'labeled','labelling':'labeling','grey':'gray','plateaux':'plateaus','stabilisation':'stabilization','localisation':'localization','symmetrised':'symmetrized','favour':'favor','minimise':'minimize','organise':'organize','analysed':'analyzed','programme':'program'}
 return re.sub('|'.join(dic),lambda m:dic[m[0].lower()].capitalize() if m[0][0].isupper() else dic[m[0].lower()],s,flags=re.I)
def patch_text_nodes(p,pairs):
 # Replace complete text run fragments while preserving every untouched Word equation.
 for run in list(p.runs):
  old=run.text
  if not old or run._r.xpath('.//w:drawing|.//w:fldChar'):continue
  val=us(old)
  for a,b in pairs:val=val.replace(a,b)
  if val==old:continue
  for typ,i,j,k,l in difflib.SequenceMatcher(None,old,val,autojunk=False).get_opcodes():
   if k==l:continue
   r=p.add_run(val[k:l]);pr=run._r.rPr
   if pr is not None:r._r.insert(0,deepcopy(pr))
   if typ!='equal':shade(r)
   run._r.addprevious(r._r)
  run._r.getparent().remove(run._r)
def prune(d):
 # Drop superseded pictures so the review copy carries only illustrations actually used in the text.
 used=set(d.element.xpath('.//@r:embed|.//@r:id|.//@r:link'))
 for rid,rel in list(d.part.rels.items()):
  if rel.reltype.endswith('/image') and rid not in used:del d.part.rels[rid]
 nocompress(d)
def save(d,file):
 prune(d);d.save(OUT/file)

