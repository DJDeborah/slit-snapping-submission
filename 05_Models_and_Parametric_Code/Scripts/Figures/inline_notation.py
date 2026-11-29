"""Restore native inline mathematical indices after the prose revision."""
from pathlib import Path
from copy import deepcopy
import re
from lxml import etree as ET
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def mi(s,bold=False):return '<mi'+(' mathvariant="bold"' if bold else '')+'>'+s+'</mi>'
def mo(s):return '<mo>'+s+'</mo>'
def row(*s):return '<mrow>'+''.join(s)+'</mrow>'
def sub(base,index):return '<msub>'+base+mi(index)+'</msub>'
def sup(base,index):return '<msup>'+base+mo(index)+'</msup>'
def both(base,lo,hi):return '<msubsup>'+base+mi(lo)+mo(hi)+'</msubsup>'
def inline_math_notation(doc):
 xsl=ET.XSLT(ET.parse('C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL'))
 mappings={
  'rRi±':both(mi('r',True),'Ri','±'),'rSi±':both(mi('r',True),'Si','±'),
  'r̄Si':sub('<mover accent="true">'+mi('r',True)+mo('¯')+'</mover>','Si'),
  'li±':both(mi('l',True),'i','±'),'li0±':both(mi('l',True),'i0','±'),
  'χi±':both(mi('χ'),'i','±'),'φCi±':both(mi('φ'),'Ci','±'),
  'Ri±':both(mi('R'),'i','±'),'Si±':both(mi('S'),'i','±'),'Ci±':both(mi('C'),'i','±'),
  'P2−':both(mi('P'),'2','−'),'P3−':both(mi('P'),'3','−'),
  'cᵀHaa−1c':row(sup(mi('c',True),'T'),both(mi('H',True),'aa','−1'),mi('c',True)),
  'Haa−1':both(mi('H',True),'aa','−1'),
 }
 for token,base,index in [('gi0','g','i0'),('ϑic','ϑ','ic'),('ϑi','ϑ','i'),('θi','θ','i'),('σi','σ','i'),('xi','x','i'),('Ai','A','i'),('ai0','a','i0'),('gi','g','i'),('di','d','i'),('hi','h','i'),('wT','w','T'),('wB','w','B'),('D0','D','0'),('xth','x','th'),('Ucore','U','core'),('Ujaw','U','jaw'),('C2','C','2'),('D2','D','2'),('Kb','K','b'),('kU','k','U'),('Haa','H','aa'),('p1','p','1'),('p2','p','2'),('x1','x','1'),('x2','x','2'),('y1','y','1'),('y2','y','2'),('y4','y','4'),('r2','r','2'),('mh','m','h'),('mv','m','v'),('ex','e','x')]:
  mappings[token]=sub(mi(base,token in {'ex','Haa'}),index)
 rx=re.compile(r'(?<![\w])(?:'+'|'.join(re.escape(x) for x in sorted(mappings,key=len,reverse=True))+r')(?![\w])')
 cache={}
 def native(token):
  if token not in cache:
   root=xsl(ET.fromstring(('<math xmlns="http://www.w3.org/1998/Math/MathML">'+mappings[token]+'</math>').encode())).getroot()
   om=root if root.tag==qn('m:oMath') else next(root.iter(qn('m:oMath')))
   cache[token]=om
  return deepcopy(cache[token])
 n=0
 for run in list(doc.element.body.iter(qn('w:r'))):
  texts=run.findall(qn('w:t'))
  if len(texts)!=1 or any(c.tag not in {qn('w:rPr'),qn('w:t')} for c in run):continue
  text=texts[0].text or '';hits=list(rx.finditer(text))
  if not hits:continue
  cursor=0
  def plain(s):
   if not s:return
   rr=OxmlElement('w:r');rp=run.find(qn('w:rPr'))
   if rp is not None:rr.append(deepcopy(rp))
   tt=OxmlElement('w:t');tt.set(qn('xml:space'),'preserve');tt.text=s;rr.append(tt);run.addprevious(rr)
  for hit in hits:
   plain(text[cursor:hit.start()]);run.addprevious(native(hit.group()));cursor=hit.end();n+=1
  plain(text[cursor:]);run.getparent().remove(run)
 return n

if __name__=='__main__':
 R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
 for name in ['Main_revised','Main_figures_and_captions','SI_revised']:
  d=Document(R/(name+'.docx'));count=inline_math_notation(d);d.save(R/(name+'.docx'));print(name,count,flush=True)
