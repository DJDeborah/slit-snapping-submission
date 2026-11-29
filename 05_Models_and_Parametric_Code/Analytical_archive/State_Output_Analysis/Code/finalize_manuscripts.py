from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,re,difflib,hashlib
from docx import Document
from docx.shared import RGBColor
from docx.oxml.ns import qn
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]
def transform(p,fn):
 nodes=p._p.xpath('.//w:t');s=''.join(n.text or '' for n in nodes);n=fn(s)
 for op,a,b,c,d in reversed(difflib.SequenceMatcher(None,s,n,autojunk=False).get_opcodes()):
  if op=='equal':continue
  off=0;done=False
  for t in nodes:
   v=t.text or '';end=off+len(v)
   if (end>a and off<b) or (a==b and off<=a<=end and not done):
    t.text=v[:max(0,a-off)]+(n[c:d] if not done else '')+(v[max(0,b-off):] if b<end else '');done=True
   off=end
def mathhash(d):return Counter(hashlib.sha256(etree.tostring(e,method='c14n')).hexdigest() for e in d._element.xpath('.//m:oMath'))
main_path=ROOT/'Manuscripts/State_Based_Main_20261021.docx';si_path=ROOT/'Manuscripts/State_Based_Supporting_Information_20261021.docx'
backup=ROOT/'Sources/Main_unmapped.docx'
if not backup.exists():backup.write_bytes(main_path.read_bytes())
sb=ROOT/'Sources/SI_before_citations.docx'
if not sb.exists():sb.write_bytes(si_path.read_bytes())
main=Document(backup);si=Document(sb)
mh,sh=mathhash(main),mathhash(si)
changes=[]
def patch(i,pairs):
 p=main.paragraphs[i];old=p.text
 for a,b in pairs:
  assert a in p.text,(i,a)
  transform(p,lambda s,a=a,b=b:s.replace(a,b))
 changes.append({'paragraph':i,'before':old,'after':p.text})
patch(24,[('Section S1','Sections S2.1–S2.3')])
patch(27,[('Figure S10','Figure S8')]);patch(28,[('Figure S10','Figure S8')])
patch(34,[('In the lower-open/upper-closed phase, redistribution through the first opening reinforces upper contact in the registered RR comparison and unloads it in RL. ','')])
patch(41,[('Section S3','Section S5')]);patch(42,[('Figure S10','Figure S8')])
patch(43,[('Figure S3','Figure S10'),('Section S3; Figure S11','Section S5; Figure S12')])
patch(46,[('final RR upper aperture','final RR upper mouth-distance increment')])
patch(68,[('G={e, mv, mh, R2}','G={e, mv, mh, R2}, with r=R2 in Figure 4,')])
patch(51,[('Section S5','Section S2.8')])
patch(52,[('The profiles and conditional maps separate escape barriers from energy release (Figure 3).','The selected profiles separate escape barriers from energy release (Figure 3); Figure S6 retains the loading-dependent maps.'),('Section S5','Section S3.5'),('Figures S5 and S6','Figures S3, S4 and S6')])
patch(56,[('Figure S12','Figure S5')]);patch(60,[('Section S5','Section S3')]);patch(61,[('Section S5','Section S3.2')]);patch(63,[('Section S5','Section S3')])
patch(66,[('Section S6','Section S6.3')])
patch(67,[('Sections S3 and S6','Sections S5 and S6')]);patch(70,[('Section S6','Section S7')]);patch(76,[('Section S6','Section S7')]);patch(77,[('Sections S3 and S16','Sections S5 and S10')])
patch(82,[('(Figure 5a; Section S11)','(Figure S16; Figure 5a shows the two extreme permutations)')]);patch(83,[('Section S13','Section S8.3')]);patch(87,[('Figure S17','Figure S18')]);patch(88,[('Sections S11–S14','Section S8')])
patch(92,[('(S63)','(S34)'),('(S64)','(S35)')])
patch(93,[('Sections S5, S7 and S15','Sections S3 and S9')]);patch(94,[('Section S15','Section S9.6')]);patch(95,[('Section S15','Section S9.3')]);patch(96,[('Section S15','Sections S9.4 and S9.5')]);patch(99,[('Section S15','Section S6.2')])
patch(107,[('Sections S1 and S2 specify','Sections S1, S2 and S5.1 specify')])
patch(108,[('Sections S5, S11–S14','Sections S2.8, S3 and S8')]);patch(109,[('Section S3 and Figure S11','Section S5 and Figure S12'),('Section S6','Section S5.3')]);patch(110,[('Section S15','Section S9'),('Section S0','Section S1'),('Section S17','Section S10.2')])

# Apply independent scientific-review replacements after the explicit crosswalk.
review=ROOT/'Analysis/Main_Independent_Review.json'
if review.exists():
 data=json.loads(review.read_text(encoding='utf-8-sig'))
 for row in data.get('actionable_replacements',[]):
  i=row.get('paragraph_index',row.get('paragraph_index_zero_based'))
  if i is None:continue
  new=row['proposed_text'];p=main.paragraphs[i]
  if i==21:
   transform(p,lambda s:s.replace('The mixed opening–director derivative','The mixed derivative with respect to ϑi and Δφi'))
   changes.append({'paragraph':i,'independent_review':True,'native_inline_math_preserved':True})
   continue
  # Review prose was authored against the unmapped copy.
  if i==43:new=new.replace('Figure S3','Figure S10').replace('Section S3','Section S5').replace('Figure S11','Figure S12')
  if i==67:new=new.replace('Sections S3 and S6','Sections S5.1, S5.3 and S5.4')
  if i==61:new=new.replace('Section S5','Section S3.2')
  if i==76:new=new.replace('Section S6','Section S7')
  if i==92:new=new.replace('(S63)','(S34)').replace('(S64)','(S35)')
  transform(p,lambda s,new=new:new)
  changes.append({'paragraph':i,'independent_review':True,'after':new})

titles={12:'2.1. Compatible mechanics of slit interactions',39:'2.2. Terminal control of opening participation',50:'2.3. Escape barriers, force change and output motion',64:'2.4. Multislit assembly and symmetry',81:'2.5. Spacing programs the motion path',91:'2.6. Successive force drops and motion reversal'}
for i,t in titles.items():transform(main.paragraphs[i],lambda s,t=t:t)

# Numeric geometry vectors are data, never bibliography spans.
cp=re.compile(r'\[(\d+(?:\s*[,–-]\s*\d+)*)\]')
def nums(s):
 out=[]
 for term in s.split(','):
  a=re.split('[–-]',term.strip());out.extend(range(int(a[0]),int(a[1])+1) if len(a)==2 else [int(a[0])])
 return out
def iscite(m):
 ns=nums(m[1])
 return bool(ns) and all(1<=n<=58 for n in ns) and len(ns)==len(set(ns)) and not (len(ns)==4 and sum(ns) in (60,79)) and not re.match(r'\s*[-–]?\s*mm\b',m.string[m.end():])
refs=[(int(re.match(r'^\[(\d+)\]',p.text)[1]),p) for p in main.paragraphs if re.match(r'^\[\d+\] ',p.text)]
order=[]
for d in [main,si]:
 for p in d.paragraphs:
  if re.match(r'^\[\d+\] ',p.text):continue
  for m in cp.finditer(p.text):
   if iscite(m):
    for n in nums(m[1]):
     if n not in order:order.append(n)
for n,_ in refs:
 if n not in order:order.append(n)
cm={n:i+1 for i,n in enumerate(order)}
assert len(refs)==58 and len(cm)==58
vectors=lambda d:Counter(tuple(map(int,m.groups())) for p in d.paragraphs for m in re.finditer(r'\[(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\]',p.text) if sum(map(int,m.groups())) in (60,79))
vbefore=[vectors(main),vectors(si)]
spell={'grey':'gray','coloured':'colored','colour':'color','normalised':'normalized','localised':'localized','localisation':'localization','programme':'program','programmes':'programs','behaviour':'behavior','centreline':'centerline','neighbour':'neighbor','neighbours':'neighbors'}
def editorial(s):
 s=cp.sub(lambda m:'['+', '.join(map(str,sorted(cm[n] for n in nums(m[1]))))+']' if iscite(m) else m[0],s)
 return re.sub(r'\b('+'|'.join(spell)+r')\b',lambda m:spell[m[0]],s)
for d in [main,si]:
 for p in d.paragraphs:
  if re.match(r'^\[\d+\] ',p.text):continue
  transform(p,editorial)
 for t in d.tables:
  for row in t.rows:
   for cell in row.cells:
    for p in cell.paragraphs:transform(p,editorial)
anchor=next(p for p in main.paragraphs if p.text=='References')._p
for n,p in sorted(refs,key=lambda x:cm[x[0]]):
 transform(p,lambda s,n=n:s.replace('['+str(n)+']','['+str(cm[n])+']',1))
 anchor.addnext(p._p);anchor=p._p
si_refs=[(int(re.match(r'^\[(\d+)\]',p.text)[1]),p) for p in si.paragraphs if re.match(r'^\[\d+\] ',p.text)]
if si_refs:
 anchor=next(p for p in si.paragraphs if p.text=='References')._p
 for n,p in sorted(si_refs,key=lambda x:cm[x[0]]):
  transform(p,lambda s,n=n:s.replace('['+str(n)+']','['+str(cm[n])+']',1))
  anchor.addnext(p._p);anchor=p._p
for d in [main,si]:
 for st in d.styles:
  if st.name.startswith('Heading') or st.name=='Title':
   st.font.color.rgb=RGBColor(0,0,0)
   for color in st.element.xpath('.//w:color'):
    for attr in ['themeColor','themeTint','themeShade']:color.attrib.pop(qn('w:'+attr),None)
 for i,p in enumerate(d.paragraphs):
  if p.style.name.startswith('Heading') or p.style.name=='Title':
   for r in p.runs:
    r.font.color.rgb=RGBColor(0,0,0)
    for color in r._r.xpath('.//w:color'):
     for attr in ['themeColor','themeTint','themeShade']:color.attrib.pop(qn('w:'+attr),None)
  if i+1<len(d.paragraphs) and d.paragraphs[i+1]._p.xpath('.//m:oMath') and len(p.text.split())<60 and p.text.rstrip().endswith((':','by')):
   p.paragraph_format.keep_with_next=True
assert [vectors(main),vectors(si)]==vbefore,'Geometry vectors changed'
assert mathhash(main)==mh and mathhash(si)==sh,'Native equations changed'
main.save(main_path);si.save(si_path)
for name,d in [('Main',main),('SI',si)]:
 (ROOT/'Sources'/(name+'_final_text.txt')).write_text('\n'.join(f'{i} {p.text}' for i,p in enumerate(d.paragraphs)),encoding='utf-8')
(ROOT/'Analysis/final_crosswalk.json').write_text(json.dumps({'main_changes':changes,'citation_map':cm,'geometry_vectors_preserved':True,'native_math_preserved':True},ensure_ascii=False,indent=2),encoding='utf-8')
print('Finalized Main/SI: references, figure links, native math unchanged.')
