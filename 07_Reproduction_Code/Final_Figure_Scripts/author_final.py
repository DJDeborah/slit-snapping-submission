from pathlib import Path
from copy import deepcopy
import sys,re,json,html,hashlib
from docx import Document
from docx.shared import Mm,Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');S=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_30pp_20261129');PRE=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129')
mp={2:1,3:2,4:3,5:4,6:5,7:6,8:7,9:8,10:9,11:10,12:11,13:12,14:13,16:14,18:15,21:16,22:17,23:18}
def plain(s):return html.unescape(re.sub('<[^>]+>','',s.replace('<br/>','\n')))
def us(s):
 for a,b in [('colour','color'),('Colour','Color'),('grey','gray'),('labelled','labeled'),('normalised','normalized'),('normalisation','normalization'),('centre','center'),('catalogue','catalog')]:s=s.replace(a,b)
 return s
old=json.loads((PRE/'Data/captions_markup.json').read_text('utf-8'));cap={}
cap[1]=us(old['1'])
cap[2]=us(old['2'].replace('(Figures S1 and S3)','(Section S1 and Figure S2)').replace('Figure 5 instead','Figure 4 instead'))
cap[3]=old['3'].replace('Exchanging the end connections.','End connections and the transmission of opening.').replace('The profiles below each row show the bottom and top end connections at a common scale. ','')
x=re.sub(r'^<b>.*?</b> ','',old['4']);x=x.replace('(a,b)','(i,j)').replace('(c)','(k)').replace('(d)','(l)').replace('(e,f)','(m,n)').replace('(Figures S5, S7 and S8)','(Figures S3, S6 and S8)')
cap[3]=us(cap[3]+' '+x)
model,exp,control=old['5'].split('<br/><br/>')
cap[4]=us(model.replace('Figure 5. Force drop, transverse return and load between transitions.','Figure 4. Model force, energy and transverse return.'))+' Complete early camera sequences are provided in Figure S12; Figure S11 extends the width series.'
exp=exp.replace('(j-l), (m-o) and (p-r)','(a-c), (d-f) and (g-i)').replace('segments in q','segments in h')
control=control.replace('(s,t)','(j,k)').replace('(u)','(l)').replace('(v)','(m)').replace('(w,x)','(n,o)')
control=control[:control.index('Figure S11')]+'Figure S13 gives the complementary camera states and force–marker projections for the single-event controls. Table S3 and Section S10 define frame registration.'
cap[5]=us('<b>Figure 5. Measured force drops and transverse return.</b> '+exp+' '+control)
cap[6]=us(old['6'].split('<br/><br/>')[0].replace('(Section S9)','(Section S11)').replace('records below','records in Figure S15'))+' Figure S15 provides the corresponding early camera states and force–motion projections for the six measured representatives. One specimen supports each experimental class; ten TX entries reuse those six measurements.'
sc={}
for z in json.loads((S/'Evidence/figures.json').read_text('utf-8')):
 if z['number'] in mp:
  n=mp[z['number']];sc[n]={'title':z['title'],'caption':z.get('caption','')}
sc[2]['caption']='(a) Minimum admissible curvature at U = 20 mm; the axis multiplier is ×10⁻⁵ mm⁻². (b) Stored energy Π/E* of the same roots, with axis multiplier ×10⁻³. Of 27 RR and 31 RL recovered roots, 10 and 5 are admissible and 3 and 1 are stable. Symbols match Main Figure 2. The search does not establish global completeness.'
sc[3]['caption']='(a,b) Energy-normalized relaxed interaction K₁₂/E* for RR and RL, with axis multiplier ×10⁻⁴. Energy-Hessian and constraint-curvature contributions sum to the total; the direct local term is shown separately. (c,d) Upper contact moment and mean-mouth motion for full, one-element-per-span and straight-carrier RL models with 8/8-mm necks. Local laws are fixed. Moment is divided by its maximum on the full reference path.'
sc[10]={'title':'Finite-event sequences under position and neck-width changes','caption':'(a,b) RR and RL histories versus lower-module shift s and upper-neck width wT, with wB = 10 mm. All 121 RR and 116 RL displayed histories have complete classifications over U = 0–24.2 mm. R₁ and R₂ denote finite events at release; L with a contact-state subscript denotes finite loss of branch stability. Only categories present in these position scans are included in the legend. Main Figure 3i,j classifies visible-aperture sequences in a different width scan. Reference dimensions and the shift convention are specified in Section S1.'}
sc[11]['caption']=sc[11]['caption'].replace('the axis retains 10⁴P/E* in mm⁻¹','the ordinate is P/E* in mm⁻¹, with multiplier ×10⁻⁴ beside the axis')
sc[12]={'title':'Complete early RR and RL state–force records','caption':'(a–c) RR and (d–f) RL camera states, force versus machine travel Ujaw, and force versus signed slit-head displacement hi. Teal and magenta identify lower and upper heads. Local numbers identify paired frames; black short guides locate slit sites. Labels below photographs give image shortening Uimg in mm. Force is divided by each complete record’s maximum Pmax. These specimens are a separate cohort from the model projections in Main Figure 4b–g. Duration-only pairing does not establish exact force–video synchronization.'}
sc[13]={'title':'Single-event silicone controls','caption':'(a,b) Specimen 1 and (c,d) specimen 4: reference, pre-event and post-event photographs and the corresponding force–marker projection. xMi follows the same ink marker near slit Si. Open/filled symbols denote the paired before/after observations; arrows span sampled endpoints and gray horizontal bars give image-picking bounds. Black short guides locate slits. Teal and green match the specimen colors in Main Figure 5j,k, which contain the complete force–travel records. These controls each open at S3 and complement the multi-event specimens in Main Figure 5a–i.'}
sc[15]={'title':'Measured assembly representatives in the symmetry classes','caption':'(a–c), (d–f) and (g–i) show classes A–C; (j–l), (m–o) and (p–r), on the continued page, show classes D–F. Each triplet gives five early camera frames, force versus Ujaw, and force versus the named slit-head coordinate hi/D₀. The selected observers are S3, S1, S4, S2, S3 and S2. Local numbers identify the same frames in all three projections. Class colors match Main Figure 6b,c; site colors match Main Figure 6d. Black guides identify slits without measuring contact or aperture. Every force curve uses its complete-record maximum Pmax; no early-window renormalization is applied. This dimensionless normalization does not certify the archived absolute load units. Early frames end at Ujaw ≤ 5.01 mm. Rapid pair changes in A and D, progressive opening in B, C and E, and whole-strip bending in F remain distinct observations; within-pair order is unresolved at 30 frames/s. One measured representative supports each class.'}
sc[17]['caption']=sc[17]['caption'].replace('Figure S21','Figure S16')
for n in sc:sc[n]['caption']=us(sc[n]['caption'])
(O/'Data/final_main_captions.json').write_text(json.dumps(cap,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Data/final_si_captions.json').write_text(json.dumps(sc,ensure_ascii=False,indent=2),encoding='utf-8')
# Transform the reproducible SI authoring source; preserve all 43 equation groups and five tables.
s=(S/'Code/build_si.py').read_text('utf-8-sig').replace(str(S),str(O))
s=re.sub(r"^FIG\((1|15),.*\n",'',s,flags=re.M)
start=s.index("PAGE('S11 Measured records and symmetry transports')")
end=s.index("PAGE('S12 Five-slit competition at fixed local laws')")
replacement="""P('Source IDs are listed in Table S4. The complete sixteen-placement matrix is Main Figure 6d: six EXP measurements and ten TX symmetry transports. Transports retain source input and time; site exchange relabels S1 ↔ S4 and S2 ↔ S3. Transverse sign reverses under mv and r₂. These are not sixteen independent experiments.')
PAGE('S11 Measured representatives: classes A–C')
FIG(18,O/'Figures/SI/Figure_S15_part1.png','', '',maxh=158)
PAGE('S11 Measured representatives: classes D–F')
PIC(O/'Figures/SI/Figure_S15_part2.png',166,maxh=158)
P('Figure S15 continued. Panels j–r show classes D–F using the same complete-record normalization and observer definitions as panels a–i. The full sixteen-placement measured/transported matrix is Main Figure 6d.','Caption')
H('S11.3 Connected units',2)
P('Serial RL units share interface translation and rotation, redistributing shortening and bending. The tested passive serial, doubled-section and compact variants retain snapping but suppress the isolated upper-mouth return. Replaying the full isolated interface history reproduces 111 states within 7.46 × 10⁻¹⁴ mm. This verifies the interface explanation, not a passive connector that enforces the history.')
"""
s=s[:start]+replacement+s[end:]
s=s.replace("P('Across the two finite-event planes, 494 of 496 paths have complete classifications. Widths (5.625,6) and (9.5625,2) mm remain incomplete and are not assigned complete words. Event count, largest drop, net force change and branch slope are different quantities.')","P('All 237 position histories displayed in Figure S11 are complete: 121 RR and 116 RL. The wider source archive also includes a separate width scan with two unbracketed switches at (wT,wB) = (5.625,6) and (9.5625,2) mm. Those width records are not displayed here. Event count, largest force drop, net force change and branch slope remain different quantities.')")
s=s.replace('This geometry catalog complements measured and transported records in Figure S17.','This geometry catalog complements the measured and transported records in Main Figure 6d.')
s=s.replace('Complete force records and reported measurements remain in this supplement.','The five complete silicone force records are retained in Main Figure 5; supplementary figures and tables report the complementary observations.')
s=s.replace('Main Figure 4d','Main Figure 3l').replace('Main Figure 4','Main Figure 3i–n').replace('Main Figure 5b–g','Main Figure 4b–g').replace('Main Figure 5h,i','Main Figure 4h,i')
# Replace only figure-reference groups, never section, equation or slit-site labels.
def refs(t):
 def group(m):
  return re.sub(r'S(\d+)',lambda z:'S'+str(mp.get(int(z[1]),int(z[1]))),m[0])
 return re.sub(r'Figures? S\d+(?:\s*(?:,|and|–|-)\s*S?\d+)*',group,t)
s=refs(s)
# Geometry reference removed as artwork; dimensions are retained in text.
s=s.replace("H('S1 Geometry and measured quantities')","H('S1 Geometry and measured quantities')\nP('The two-slit core is 110 mm long with two 5-mm necks (120-mm grip span); the nominal width is 10 mm and neck widths are wT and wB. The lower slit is at y₁ = 36.67 mm; y₂ = 74.8 mm for RR and 77.0 mm for RL. In the position scan, s shifts the lower module relative to this reference. The five-slit position study uses a separate 80-mm core. Main Figure 2a and Figure S1 define the geometry and finite kinematics.')")
idx=s.index('def FIG(');end=s.index('\n\n\nPAGE()',idx)
s=s[:idx]+"""def FIG(n,path,title,caption,width=166,maxh=None):
 new=MP[n];c=SC[new]
 path=O/('Figures/SI/Figure_S15_part1.png' if new==15 else f'Figures/SI/Figure_S{new:02d}.png')
 PIC(path,width,maxh);p=P('', 'Caption');r=p.add_run(f'Figure S{new}. {c["title"]}. ');r.bold=True;p.add_run(c['caption'])
 for r in p.runs:r.font.size=Pt(9.5);r.font.name='Times New Roman'
 figs.append({'number':new,'title':c['title'],'file':str(path),'caption':c['caption'],'planned_page':len(pages)})
"""+s[end:]
# Any text-only new captions have already received final numbers.
s=s.replace("'Figures S1–S23'","'Figures S1–S18'")
(O/'Code/build_si_final.py').write_text(s,encoding='utf-8')
exec(compile(s,str(O/'Code/build_si_final.py'),'exec'),{'MP':mp,'SC':sc})
# Main: retain native mathematical objects, body styles, and bibliography.
d=Document(S/'02_Main_Synchronized_US.docx');pars=list(d.paragraphs)
def txtreplace(p,a,b):
 ts=p._p.xpath('.//w:t');t=''.join(n.text or '' for n in ts)
 while a in t:
  k=t.index(a);j=k+len(a);off=0;inserted=False
  for n in ts:
   v=n.text or '';lo=off;hi=off+len(v);off=hi
   if hi<=k or lo>=j:continue
   before=v[:max(0,k-lo)];after=v[max(0,j-lo):] if hi>j else ''
   n.text=before+(b if not inserted else '')+after;inserted=True
  t=''.join(n.text or '' for n in ts)
def setp(p,t):
 assert not p._p.xpath('.//m:oMath'),p.text[:50]
 p.clear();r=p.add_run(t);r.font.name='Times New Roman';r.font.size=Pt(10.5)
def rem(p):p._p.getparent().remove(p._p)
def pic(p,path,w=166,maxh=210):
 p.clear();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;im=Image.open(path);w=min(w,maxh*im.width/im.height);p.add_run().add_picture(str(path),width=Mm(w));p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(3)
def caption(p,n):
 setp(p,plain(cap[n]));p.style='Caption';p.paragraph_format.keep_with_next=False;p.paragraph_format.line_spacing=1
 for r in p.runs:r.font.size=Pt(9.5)
for n,ip,cp in [(1,27,28),(2,50,51),(3,60,61),(5,85,86),(6,97,98)]:pic(pars[ip],O/f'Figures/Main/Figure_{n}.png');caption(pars[cp],n)
for i in [72,73,99,100,94]:rem(pars[i])
# Insert the separate model figure before the experimental discussion.
pic4=pars[83].insert_paragraph_before();pic(pic4,O/'Figures/Main/Figure_4.png');cp4=pars[83].insert_paragraph_before();caption(cp4,4)
setp(pars[78],'Figure 4a shows selected recorded RR/RL states with slit-site guides. The corresponding complete early sequences are given in Figure S12; these specimens differ from the model cohort. The model projections in Figure 4b–g follow mean-mouth displacements along each selected equilibrium path. For an independent stationary-continuum calculation, the observer is a fixed point Q on the lower lip. Q advances by 1.933 mm at the first transition and returns by 1.091 mm at the later one. The corresponding force changes are −14.212 and −33.230 mN (Sections S5 and S14). The first event was refined at equal input; the later saved endpoints span a small input interval.')
setp(pars[83],'Five-slit silicone specimens provide two distinct experimental observations (Figure 5a–o). In specimen 3, states 4 and 5 bracket the event near 12.8 mm: marker M2 moves from −8.226 to +6.382 mm as jaw travel increases from 12.767 to 12.906 mm and force falls from 0.803 to 0.602 N (Figure 5d–f). The 25-frame interval lasts 0.833 s and establishes a crossing of the initial position during a force loss of 0.201 N. In specimen 5, successive drops accompany openings at S2, S1 and S5. The displacement-weighted stage means are 0.6114, 0.3076 and 0.2095 N (Figure 5h and Table S2). These means allow local recovery within a stage. Figure 5j–m retains the single-event force records, the five-record overlay and the earlier sparse marker measurements. Those broader intervals differ from the event-bracketing frames; Figure S13 supplies complementary single-event photographs and force–marker projections.')
setp(pars[91],'The six classes have six measured representatives, with the complete opening-record matrix in Figure 6d and early frame–force correspondence in Figure S15. Their lower–upper placements are A = (e,e), B = (mh,r₂), C = (mh,mv), D = (r₂,mv), E = (e,r₂) and F = (e,mh). A shows a rapid upper-pair reconfiguration near 3.1 mm, followed by localized growth at S2; D shows a rapid lower pair followed by growth at S4. B progresses from the top, C from below with overlapping early windows, E grows at the outer sites, and F bends as a whole strip without resolved local opening. Rapid pair changes bracketed by consecutive 30-fps frames do not resolve within-pair order. Figure S15 normalizes force by each complete record’s maximum; archived absolute load units are not independently certified. A and D are inequivalent classes. The lower-pair history prescribed by symmetry instead occurs within class A as the site-relabeled half-turn image at the same source input.')
# Replace existing reference groups in unchanged paragraphs only, preserving mathematical runs.
skip={id(p._p) for p in [pars[i] for i in [28,51,61,86,98,78,83,91]]+[cp4]}
for p in d.paragraphs:
 if id(p._p) in skip or p.text.startswith('Figure '):continue
 for a,b in [('Figure 4a,b','Figure 3i,j'),('Figure 4c','Figure 3k'),('Figure 4d','Figure 3l'),('Figure 4e,f','Figure 3m,n'),('Figures 5h,i and S12','Figures 4h,i and S11'),('Figure 5e','Figure 4e'),('Figure 5 separates','Figure 4 separates'),('Figure S17 catalog','Figure 6d matrix'),('Figures S1–S23','Figures S1–S18'),('per radian per millimeter','per millimeter')]:txtreplace(p,a,b)
 original=p.text
 for m in list(re.finditer(r'Figures? S\d+(?:\s*(?:,|and|–|-)\s*S?\d+)*',original)):
  a=m[0];b=refs(a)
  if a!=b:txtreplace(p,a,b)
# Remaining removed-evidence references are explicit, rather than silently remapped.
for p in d.paragraphs:
 for a,b in [('Figure S15 retains all five force records','Figure 5 retains all five force records'),('Figures S17–S19','Figure S15'),('Figures S19 and S20','Main Figure 6 and Figure S15')]:txtreplace(p,a,b)
# Source geometry/body claims remain; strip comments and unused image relations.
for x in d.element.xpath('.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference'):x.getparent().remove(x)
for x in d.element.xpath('.//w:lang'):x.set(qn('w:val'),'en-US')
used=set(d.element.xpath('.//@r:embed|.//@r:id|.//@r:link'))
for rid,rel in list(d.part.rels.items()):
 if rel.reltype.endswith('/image') and rid not in used:del d.part.rels[rid]
 if rel.reltype.endswith('/comments'):del d.part.rels[rid]
d.save(O/'02_Main_Synchronized.docx')
for name,c in [('Main',cap),('SI',{n:f'<b>Figure S{n}. {z["title"]}.</b> '+z['caption'] for n,z in sc.items()})]:
 (O/f'{name}_Captions.txt').write_text('\n\n'.join(plain(t) for t in c.values()),encoding='utf-8')
 (O/f'{name}_Captions.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:17px/1.55 Georgia;max-width:1000px;margin:40px auto}p{margin-bottom:30px}</style>'+''.join('<p>'+t+'</p>' for t in c.values()),encoding='utf-8')
for name in ['01_Updated_SI','02_Main_Synchronized']:
 x=Document(O/f'{name}.docx');t='\n'.join(p.text for p in x.paragraphs);(O/f'_tmp/{name}_text.txt').write_text(t,encoding='utf-8');print(name,'math',len(x.element.xpath('.//m:oMath')),'images',len(x.inline_shapes),'caption refs',re.findall(r'^Figure[^.]*',t,re.M))
print('DOCX AND CAPTIONS READY',flush=True)