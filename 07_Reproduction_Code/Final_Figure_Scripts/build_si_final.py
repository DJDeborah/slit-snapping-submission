from pathlib import Path
from copy import deepcopy
import re,json,hashlib,csv
from PIL import Image
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
FO=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
PACK=Path(r'F:\CodexOutputs\日常小问题\Sequential_Snapping_Submission_20261129')
BLACK=Path(r'F:\CodexOutputs\Snapback_Slit_Black_MainSI_20261129')
SI0=PACK/'01_Submission/Supporting_Information.docx'
DER0=PACK/'03_Derivation/Full_derivation.docx'
MAIN0=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-11-28\AS submission 11-29\(Manuscript) Sequential Snapping 2026-11-29d (Ju).docx')
d0=Document(SI0);df=Document(FO/'01_SI_Focused_with_Derivation.docx');dd=Document(DER0)
US=dict(x.split(':') for x in 'centreline:centerline centrelines:centerlines centred:centered centre:center centres:centers colour:color colours:colors coloured:colored colouring:coloring neighbour:neighbor neighbours:neighbors neighbouring:neighboring neighbourhood:neighborhood behaviour:behavior behaviours:behaviors normalised:normalized normalisation:normalization normalise:normalize normalising:normalizing analysed:analyzed analyse:analyze analysing:analyzing modelling:modeling modelled:modeled labelled:labeled labelling:labeling minimisation:minimization minimised:minimized minimise:minimize maximisation:maximization maximised:maximized optimisation:optimization optimised:optimized stabilising:stabilizing stabilisation:stabilization realisation:realization realised:realized generalised:generalized generalisation:generalization discretisation:discretization discretised:discretized initialised:initialized initialisation:initialization parameterisation:parameterization parameterised:parameterized symmetrised:symmetrized organised:organized organising:organizing organisation:organization characterised:characterized characterisation:characterization visualisation:visualization visualised:visualized fibre:fiber fibres:fibers mould:mold moulded:molded millimetres:millimeters millimetre:millimeter catalogue:catalog catalogues:catalogs towards:toward summarised:summarized localised:localized recognised:recognized emphasised:emphasized'.split())
pat=re.compile(r'\b('+'|'.join(US)+r')\b',re.I)
def us(s):
 def f(m):
  v=US[m[0].lower()]
  return v.capitalize() if m[0][0].isupper() else v
 return pat.sub(f,s)
def textel(e):return ''.join(e.xpath('.//w:t/text()|.//m:t/text()'))
def mathsrc(source,tag):
 for el in source.element.body:
  if re.search(r'\('+re.escape(tag)+r'\)\s*$',textel(el)) and el.xpath('.//m:oMath'):
   nodes=[deepcopy(n) for n in el.xpath('.//m:oMath')]
   runs=[t for n in nodes for t in n.iter(qn('m:t'))]
   joined=''.join(t.text or '' for t in runs)
   m=re.search(r'\s*\(D\d+\)\s*$',joined)
   if m:
    start=m.start();offset=0
    for t in runs:
     tx=t.text or '';t.text=tx[:max(0,start-offset)];offset+=len(tx)
   return nodes
 raise ValueError(tag)
def fontmath(nodes,size):
 for n in nodes:
  for mr in n.xpath('.//*[local-name()="r"]'):
   if mr.tag!=qn('m:r'):continue
   rp=mr.find(qn('w:rPr'))
   if rp is None:rp=OxmlElement('w:rPr');mr.insert(0,rp)
   for tag in ['w:sz','w:szCs']:
    x=rp.find(qn(tag))
    if x is None:x=OxmlElement(tag);rp.append(x)
    x.set(qn('w:val'),str(round(size*2)))
 return nodes
def mr(s):
 e=OxmlElement('m:r');t=OxmlElement('m:t');t.text=s;e.append(t);return e
sym=dict(x.split(':') for x in 'Pi:Π Phi:Φ theta:θ eta:η alpha:α beta:β lambda:λ Delta:Δ partial:∂ rho:ρ sigma:σ varepsilon:ε ell:ℓ kappa:κ mu:μ ge:≥ le:≤ ne:≠ simeq:≃ cdot:· to:→ in:∈ prime:′ sum:∑'.split())
def formula(s):
 pos=0
 def atom():
  nonlocal pos
  if pos>=len(s):return []
  if s[pos]=='{':pos+=1;return seq('}')
  if s[pos]=='\\':
   pos+=1;m=re.match('[A-Za-z]+',s[pos:])
   if not m:c=s[pos];pos+=1;return [mr(c)]
   cmd=m[0];pos+=len(cmd)
   if cmd=='frac':
    a,b=atom(),atom();f=OxmlElement('m:f')
    for tag,v in [('m:num',a),('m:den',b)]:e=OxmlElement(tag);e.extend(v);f.append(e)
    return [f]
   if cmd in ['bar','hat','tilde','widetilde']:
    if cmd=='widetilde':cmd='tilde'
    a=atom();n=OxmlElement('m:acc');pr=OxmlElement('m:accPr');ch=OxmlElement('m:chr');ch.set(qn('m:val'),{'bar':'̅','hat':'̂','tilde':'̃'}[cmd]);pr.append(ch);n.append(pr);e=OxmlElement('m:e');e.extend(a);n.append(e);return [n]
   if cmd in ['mathrm','mathbf','mathcal']:return atom()
   return [mr(sym.get(cmd,cmd))]
  c=s[pos];pos+=1;return [mr(c)]
 def seq(end=None):
  nonlocal pos
  out=[]
  while pos<len(s):
   if end and s[pos]==end:pos+=1;break
   base=atom();sub=sup=None
   while pos<len(s) and s[pos] in '_^':
    k=s[pos];pos+=1;v=atom()
    if k=='_':sub=v
    else:sup=v
   if sub is not None or sup is not None:
    n=OxmlElement('m:sSubSup' if sub is not None and sup is not None else 'm:sSub' if sub is not None else 'm:sSup');e=OxmlElement('m:e');e.extend(base);n.append(e)
    for tag,v in [('m:sub',sub),('m:sup',sup)]:
     if v is not None:e=OxmlElement(tag);e.extend(v);n.append(e)
    base=[n]
   out.extend(base)
  return out
 n=OxmlElement('m:oMath');n.extend(seq());return [n]
doc=Document(SI0);sect=deepcopy(doc.element.body.sectPr)
for el in list(doc.element.body):doc.element.body.remove(el)
doc.element.body.append(sect)
for s in doc.sections:
 s.page_width=Mm(210);s.page_height=Mm(297);s.top_margin=Mm(17);s.bottom_margin=Mm(16);s.left_margin=Mm(17);s.right_margin=Mm(17);s.header_distance=Mm(6);s.footer_distance=Mm(7)
 for p in s.header.paragraphs:p.clear()
 for p in s.footer.paragraphs:p.clear()
 p=s.footer.paragraphs[0];p.alignment=Align.CENTER;fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
for name in ['Normal','Body Text','Caption','Heading 1','Heading 2','Title']:
 st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(10.5);st.font.color.rgb=RGBColor(0,0,0)
 pf=st.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(4);pf.line_spacing=1.04;pf.keep_with_next=False;pf.keep_together=False
 if name.startswith('Heading'):st.font.size=Pt(12);st.font.bold=True;pf.keep_with_next=True
 if name=='Title':st.font.size=Pt(15);st.font.bold=True
 if name=='Caption':st.font.size=Pt(9.5)
pages=[];eqs={};figs=[];assets=[];numeq=0
def P(s='',style=None,size=None,keep=False,bold=False):
 p=doc.add_paragraph(us(s),style)
 pf=p.paragraph_format;pf.keep_with_next=keep;pf.first_line_indent=Mm(0);pf.widow_control=True
 for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(size or (9.5 if style=='Caption' else 10.5));r.font.color.rgb=RGBColor(0,0,0);r.bold=bold
 return p
def H(s,level=1):
 p=P(s,'Heading '+str(level),12 if level==1 else 11,True,True);return p
def PAGE(s=None):
 p=H(s) if s else P('')
 if pages:p.paragraph_format.page_break_before=True
 pages.append({'page':len(pages)+1,'title':s,'body_index':len(doc.element.body)-2})
def border(t,on):
 pr=t._tbl.tblPr;b=pr.find(qn('w:tblBorders'))
 if b is not None:pr.remove(b)
 b=OxmlElement('w:tblBorders')
 for k in ['top','bottom','left','right','insideH','insideV']:
  e=OxmlElement('w:'+k);e.set(qn('w:val'),'single' if on else 'nil');e.set(qn('w:color'),'D9D9D9');e.set(qn('w:sz'),'4');b.append(e)
 pr.append(b)
def E(key,tag=None,source=None,expr=None,size=10.5,index=None):
 global numeq
 numeq+=1;eqs[key]={'number':numeq,'source_tag':tag,'source_index':index}
 nodes=mathsrc(source or d0,tag) if tag else [deepcopy(x) for x in list(df.element.body)[index].xpath('.//m:oMath')] if index is not None else formula(expr)
 assert nodes,key
 t=doc.add_table(rows=1,cols=3);t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER;border(t,False)
 for col,w in zip(t.columns,[9,151,16]):col.width=Mm(w)
 for c,w in zip(t.rows[0].cells,[9,151,16]):
  c.width=Mm(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  margins=OxmlElement('w:tcMar')
  for side in ['left','right']:
   m=OxmlElement('w:'+side);m.set(qn('w:w'),'0');m.set(qn('w:type'),'dxa');margins.append(m)
  c._tc.get_or_add_tcPr().append(margins)
  for p in c.paragraphs:p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1.0
 p=t.cell(0,1).paragraphs[0];p.alignment=Align.CENTER
 for n in fontmath(nodes,size):p._p.append(n)
 p=t.cell(0,2).paragraphs[0];p.alignment=Align.RIGHT;p.add_run(f'(S{numeq})').font.size=Pt(10)
 t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
def T(caption,headers,rows,widths,size=9.5):
 P(caption,'Caption',keep=True,bold=True);t=doc.add_table(rows=1,cols=len(headers));t.autofit=False;border(t,True)
 for c,s in zip(t.rows[0].cells,headers):c.text=s
 for row in rows:
  for c,s in zip(t.add_row().cells,row):c.text=str(s)
 for j,row in enumerate(t.rows):
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  if j==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
  for c,w in zip(row.cells,widths):
   c.width=Mm(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   if j==0:sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EDEDED');c._tc.get_or_add_tcPr().append(sh)
   for p in c.paragraphs:
    p.alignment=Align.LEFT;p.paragraph_format.space_before=Pt(2);p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=1.0
    for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(size);r.bold=(j==0)
 return t
def asset(src,name,crop=None):
 src=Path(src);out=O/'Figures'/name
 if crop:Image.open(src).crop(crop).save(out)
 else:out.write_bytes(src.read_bytes())
 assets.append({'source':str(src),'file':str(out),'crop':crop,'sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
 return out
F={i:asset(FO/'Figures'/f'Figure_S{i:02d}.png',f'focused_{i:02d}.png') for i in range(1,17)}
B={}
for name in ['S11_continued_RR_RL','S12_continued_Controls','S13_continued_Placement_Map','S13_continued_Classes_ABC','S13_continued_Classes_DEF']:
 src=BLACK/'Figures/SI'/f'{name}.png';im=Image.open(src);B[name]=asset(src,name+'.png',(0,145,im.width,im.height))
B['full']=asset(BLACK/'Figures/SI/S12_continued_Full_Records.png','five_full_records.png',(0,150,6000,4900))
def oldfig(n):
 p=next(p for p in d0.paragraphs if p.text.startswith(f'Figure S{n}.'));e=p._p.getnext()
 while e is not None:
  ids=e.xpath('.//@r:embed')
  if ids:
   out=O/'Figures'/f'concise_{n}.png';out.write_bytes(d0.part.related_parts[ids[0]].blob);return out
  e=e.getnext()
 raise ValueError(n)
G13=oldfig(13);G14=oldfig(14)
def PIC(path,width=166,maxh=None):
 im=Image.open(path)
 if maxh:width=min(width,maxh*im.width/im.height)
 p=P('',keep=True);p.alignment=Align.CENTER;p.paragraph_format.space_after=Pt(3);p.add_run().add_picture(str(path),width=Mm(width))
def FIG(n,path,title,caption,width=166,maxh=None):
 new=MP[n];c=SC[new]
 path=O/('Figures/SI/Figure_S15_part1.png' if new==15 else f'Figures/SI/Figure_S{new:02d}.png')
 PIC(path,width,maxh);p=P('', 'Caption');r=p.add_run(f'Figure S{new}. {c["title"]}. ');r.bold=True;p.add_run(c['caption'])
 for r in p.runs:r.font.size=Pt(9.5);r.font.name='Times New Roman'
 figs.append({'number':new,'title':c['title'],'file':str(path),'caption':c['caption'],'planned_page':len(pages)})



PAGE()
P('Supporting Information','Title',15,bold=True)
P('Sequential force drop with transverse snapping back from interacting slit instabilities',size=12,bold=True)
P('Dijia Zhong, Jian Xiong, and Jaehyung Ju',size=10)
H('S1 Geometry and measured quantities')
P('The two-slit core is 110 mm long with two 5-mm necks (120-mm grip span); the nominal width is 10 mm and neck widths are wT and wB. The lower slit is at y₁ = 36.67 mm; y₂ = 74.8 mm for RR and 77.0 mm for RL. In the position scan, s shifts the lower module relative to this reference. The five-slit position study uses a separate 80-mm core. Main Figure 2a and Figure S1 define the geometry and finite kinematics.')
P('This supplement gives the model, calibration, numerical controls and force–motion comparisons underlying Main Figures 1–6. The derivation distinguishes contact release, stability of the newly available motion, finite changes of configuration and the load carried between events.')
P('Shortening U is positive in compression. Slits are numbered upward. The mouth-side sign is σᵢ = +1 for R and −1 for L; + and − identify upper and lower lips. C, S and R denote carrier attachment, root and mouth. The same material points define every displacement.')
E('lip','S1')
P('The mean lip rotation is τᵢ, the oriented difference is ϑᵢ, and αᵢ± is the lip-to-carrier rotation (ωᵢ± in Main). Clearance θᵢ = ϑᵢ − ϑᵢᶜ uses the first valid contact angle on closing. A finite initial gap is not the touching state.')

PAGE('S2 Finite kinematics and the complete energy')
P('For a segment, ξ = s/Lₑ, ϕₐ and ϕᵦ are end director increments, βₑ is the interpolated mean, and aₑ is axial extension. The tangent is t(φ) = (cos φ, sin φ)ᵀ. Finite rotation is retained while material strain is small.')
E('director','S3');E('centerline','S4')
P('The interpolation has the prescribed endpoint values and mean βₑ. With εₑ = aₑ/Lₑ and centroidal coordinate y⊥, the fiber strain is εₑ − y⊥κₑ. Integrating over the section and element gives')
E('energy_integral','S5');E('element','S6')
P('For depth b and width wₑ, Aₑ = bwₑ and Iₑ = bwₑ³/12. The 4–2–4 block retains end-rotation coupling. Shared nodes add no extra spring; each terminal neck stores its own energy.')
E('total','S8')
P('Kdir retains direct opening terms and their cross terms. Lip-to-carrier springs couple independent rotations and differ from carrier bending. The finite-opening correction is')
E('enrichment','D21',dd);E('enrichment_derivatives','D22',dd)
P('Here zᵢ = max(0,ϑᵢ)/ω₀, kᵢ is opening stiffness, βV is barrier amplitude and ω₀ is an angular scale. The correction and displayed derivatives vanish on the negative-angle side. Coefficients stay fixed across contact changes. The 29 solver coordinates comprise eight axial strains, eight mean or terminal directors, nine shared directors and four slit-rotation entries.')

PAGE('S2 Finite assembly and observable definitions')
FIG(2,F[2],'Finite lip and carrier kinematics','The upper construction separates attachment C, root S and mouth R, and the two lip rotations from carrier rotation. The lower construction integrates the director field to recover the finite centerline. These variables define the assembly below and Main Figure 2.')
P('Let dᵢ± join the reference attachment and mouth, ℓᵢ± the root and mouth, and hᵢ⁰ the two roots. R(χ) is the planar rotation matrix. Advancing from the lower attachment gives')
E('assembly','S7')
P('The root bridge rotates with τᵢ in this effective model. Let mᵢ join the current mouths, mᵢ⁰ its reference value, dᵢ⁰ the reference cut depth and nᵢ a specified current lip normal:')
E('observers','S2',size=10)
P('xᵢ and ηᵢ have units of length; Aᵢ is dimensionless. Decreasing Aᵢ need not mean closure. Ink-marker motion xM and mean-mouth motion xᵢ are different observers.')

PAGE('S3 Equilibrium contact and feasible stability')
P('Grip compatibility is c(q,U) = 0. With dimensional energy and closure, λᵧ is the compression-positive axial reaction and pᵢ is a compressive contact moment. Set J = c,q and A = θ,q. C/O records closed/open contacts from bottom to top, not a unique configuration.')
E('KKT','S10')
P('At fixed contact set, stationarity and compatibility are solved together. The consistent Lagrangian Hessian includes constraint curvature:')
E('newton','D26',dd)
P('Cₐ stacks compatibility and active-contact Jacobians; η collects their equality multipliers. The residuals rq and rc describe stationarity and the constraints.')
E('hessian',expr=r'H^{L}=\Pi_{,qq}+\sum_j\lambda_j c_{j,qq}-\sum_i p_i\theta_{i,qq}')
P('Strictly compressed contacts admit no opening increment; zero-moment contacts admit nonnegative increments. The critical cone is')
E('cone','S14')
P('Positive vᵀHᴸv on every nonzero feasible direction gives strict local stability under regular constraints. A negative feasible direction gives instability; zero curvature requires higher-order analysis.')
FIG(3,F[3],'Curvature and energy of recovered equilibria','(a) Admissible curvature at U = 20 mm, with source scaling 10⁵ mm⁻². (b) Energy of the same roots, scaled as 10³Π/E*. Of 27 RR and 31 RL roots, 10 and 5 are admissible and 3 and 1 are stable. Symbols match Main Figure 2. Global completeness is not established.')

PAGE('S4 Internal relaxation and the next release')
P('After compatibility is imposed, write the dimensional local energy Φ(θ,z,U), with internal equilibrium Φ,z = 0. Elimination requires positive-definite Hzz. The relaxed opening tangent and direct input coupling are')
E('schur','S12')
P('On a regular branch, the already-open set O has zero moment; the closed set A has fixed clearance. Differentiating equilibrium gives')
E('moment_rate','S13')
P('On OC, dp₂/dU = c₂U + K₂₁dθ₁/dU. Lower opening reinforces upper contact when its contribution is positive and unloads it when negative. Integrate the total rate along the occupied branch to p₂ = 0; a zero rate is not a release.')
E('orientation','S9')
P('Here ϕᵢ is the mean adjacent carrier rotation and Δϕᵢ their difference. Mouth orientation changes the local cross derivative. Its effect at another slit also depends on geometry, end constraints, the current state and loading.')
H('Release and finite changes',2)
E('released','S16');E('release_expansion','S17')
P('Positive released stiffness permits continuous opening only if the loading direction enters the open side and eliminated modes remain stable. Negative feasible curvature establishes a local instability. An interior fold of an open branch is a separate event.')
P('RR lower release E1 occurs at 2.475 mm with positive opening stiffness. RL lower release E2 at 2.985 mm has negative stiffness, followed by an OC fold at 3.015 mm. At upper release E3, U = 11.904 mm, the selected equal-input candidate has Δx₁ = −3.356 mm and ΔA₁ = +0.193. Root transport contributes −3.111 mm and lip motion −0.246 mm before rounding. Return does not require reclosure.')
P('Event searches on neighboring contact sets use perturbations and local minimization, reject inadmissible or unstable roots, and retain a nearby lower-energy candidate in the stored coordinate norm. This endpoint rule does not resolve a unique dynamic landing or a complete root atlas.')
P('At wB = 8 mm, reducing RL wT from 8 to 4 mm gives continuous lower opening from release at 3.042 mm to a fold at 3.746 mm, a 0.704-mm stable interval.')

PAGE('S4 Controls on the shared deformation')
FIG(4,F[4],'Shared deformation and slit interaction','(a,b) Relaxed RR/RL K₁₂ scaled by 10⁴, decomposed into energy-Hessian and constraint-curvature terms; the direct local term is separate. (c,d) Upper moment and mouth motion for full, one-element-per-span and straight-carrier RL models at 8/8-mm necks. Local laws are fixed. Moment is divided by its maximum on the full reference path.')
P('Suppressing carrier curvature advances RL upper release from 11.903875 to 8.948816 mm. One curved element per span gives 11.821875 mm; the largest registered difference from the full model is 0.0820 mm. The straight restriction retains return but changes the earlier itinerary.')
P('At U = 6 mm, 31 RR and 46 RL designs out of 81 per family occupy stable OC for Main Figure 3l. Others are excluded. At wB = 8 mm, the total upper-moment rate changes sign at wT = 3.69149 mm for RR and 4.24823 mm for RL.')
P('A frozen-law single-mouth reflection at U = 6 mm and imposed openings 0.12 rad changes conditional relaxed interaction from −0.0026 to +0.0022 while direct coupling stays +8.8323 × 10⁻⁵ in source units. This conditional intervention isolates geometry; comparing separately fitted RR/RL families does not.')

PAGE('S5 Force slope curvature and stage levels')
P('Let Φ(z,U) be dimensional compatible energy after current contacts are imposed. On a regular branch Φ,z = 0, with H = Φ,zz, b = Φ,zU and kheld = Φ,UU. The bar on E denotes energy after internal equilibration. Differentiation gives')
E('tangent','D50',dd)
P('Retaining only a = (η₁,η₂) after other coordinates relax gives Haa = Π,aa, cₐ = Π,aU and Kb = Π,UU. Thus kU = Kb − cₐᵀHaa⁻¹cₐ. For positive-definite Haa the correction is nonnegative. Internal stability at fixed U can coexist with negative axial slope.')
E('force_curvature','D55',dd)
P('This is the second derivative of force, not geometric graph curvature. Local quartic fits to five points, with seven- and nine-point checks, evaluate derivatives inside regular branches; stencils never cross events or contact-set boundaries.')
H('An analytical control for step slope and curvature',2)
P('Under strict displacement control, an ideal conservative parallel branch B(U) that leaves internal coordinates unconstrained has b(U) = B′(U). For each stationary branch A,')
E('parallel',expr=r'\widetilde{E}_{A}=E_{A}+B(U),   \widetilde{P}_{A}=P_{A}+b(U)')
E('parallel_tangent',expr=r'\widetilde{k}_{A}=k_{A}+b^{\prime}(U),   \frac{d\widetilde{k}_{A}}{dU}=\frac{dk_{A}}{dU}+b^{\prime\prime}(U)')
E('parallel_jump',expr=r'\widetilde{P}_{B}-\widetilde{P}_{A}=P_{B}-P_{A}')
P('B cancels between configurations at equal U: internal equilibria, barriers and force jumps are unchanged. A linear spring shifts slope only; nonlinear b(U) also changes force curvature. This is an analytical example, not a tested device. Changing interface motion violates these assumptions.')
E('event_levels',expr=r'D_m=P_m^{-}-P_m^{+},   C_m=P_{m+1}^{-}-P_m^{+},   P_{m+1}^{-}-P_m^{-}=C_m-D_m');E('mean','S21')
P('Dₘ is event loss, Cₘ is recovery to the next pre-event level, and P̄ₘ is an interval mean. Descending pre-event levels require Cₘ < Dₘ; descending means allow local reloading. A series loading spring kₘ additionally requires kU + kₘ > 0 after stable internal relaxation.')

PAGE('S5 Continuum force and energy checks')
FIG(5,F[5],'Opening relaxation and conditional energy','(a) Original energy-rate fields on B1 at U = 12.871 mm and B2 at 13.024 mm; symmetric-log color shows dψ/dU in mN mm⁻³. (b) Free and opening-held axial tangents. (c,d) Separately registered two-slit RL minima A and B, saddle S, and the conditional channel in η₂. The energy axis is symmetric-log.')
P('Holding both openings restores positive tangent at all 244 inspected stable post-event states. Holding marker Q transversely does so at 115 B1 states and none of 129 B2 states. Internal opening relaxation explains softening that one marker alone cannot.')
P('Define R_A→B = E_A − E_B and ΔP = P_B − P_A at the same input.')
E('energy_difference','D41',dd)
P('For stationary branches at common U, the derivative of their energy difference equals their reaction difference. Lower energy at one input does not determine the force-change sign. A conditional channel does not select the dynamic route.')
P('The stationary first event near 4.919456 mm gives ΔxQ = +1.933 mm, ΔP = −14.212 mN and ΔE = −1.057 μJ at equal input. Later endpoints at 12.87550–12.87561 mm give ΔxQ ≈ −1.091 mm and ΔP ≈ −33.230 mN and include a small increment of work.')


PAGE('S6 One-slit benchmark and exact geometric derivatives')
P('A separately calibrated symmetric slit truss tests coordinates and contact conventions [1]. Let x be the horizontal chord component, ε half-length strain, Θ total aperture and lH rigid-arm length. Its geometry and energy are')
E('single_energy',index=333,size=10)
P('For z = (x,Θ), v = (x,y), t = v/l, n = J₂t and Av = v,z, J₂ rotates by 90°. Exact derivatives retain the force-weighted geometric terms:')
E('single_geo_deriv',index=335,size=9.8);E('single_hessian',index=336,size=9.8)
FIG(6,F[7],'One-slit width and cut-depth control','(a) Continuum sections and normalized lateral displacement. (b) Sampled width–depth regimes, with body width W, height H and slit depth S. Changing the body and cut differs from varying terminal necks at fixed local slit geometry.')
P('The half-aperture convention ψ = Θ/2 converts κψψ²/2 into total-aperture stiffness kΘ = κψ/4. The literature example l₀ = kₛ = 1, lH = 0.123, κα = 0.048 and κψ = 2.54κα is distinct from the event-calibrated values below.')

PAGE('S6 Signed pretilt and event-based identification')
P('Let l₀ be reference half-height and ϕ₀ signed pretilt from the loading axis. The relaxed offset is lₓ = l₀ tan ϕ₀; reference beam length is ℓ₀ = (l₀² + lₓ²)¹ᐟ² and β₀ = atan2(l₀,lₓ). Coordinates are horizontal displacement u and aperture Θ ≥ 0. With c = cos(Θ/2) and s = sin(Θ/2),')
E('pretilt_vector',index=344);E('pretilt_angle',index=345);E('pretilt_energy',index=347)
P('The reference mouth angle β₀ must be subtracted. The untilted reference identifies three parameters from three distinct events, with l₀ = kₛ = 1. Closed-branch buckling at εb gives')
E('fit_buckling',index=349)
P('With κα fixed, the closed state at opening strain εo solves Πu(uo,0;εo) = 0. Set ao = 1 − εo, Xo = uo, lo = (Xo² + ao²)¹ᐟ² and βo = atan2(ao,Xo). The release condition ΠΘ(uo,0+;εo) = 0 gives')
E('fit_release',index=351)
P('At unloading closure, Π⁽⁰⁾ omits κθΘ²/2 and H⁽⁰⁾ is its Hessian in (u,Θ). The open-branch fold satisfies')
E('fit_closing',index=353)
P('Event strains εb = 0.0457569, εo = 0.0640948 and εc = 0.0537374 give κα = 0.0436632, lH = 0.1894283 and κθ = 0.0160708. These remain fixed in the signed-pretilt comparisons and differ from the two-slit calibration.')
P('A shifted kink changes spans to l₁ = L/2 + yk and l₂ = L/2 − yk. The alternative split-angle relation tan θ₁/tan θ₂ = h₁/h₂ adds a constraint inherited from the closed reference. Collective aperture and objective FEM tip opening test its validity after release.')

PAGE('S6 Kink position and the opening constraint')
FIG(7,F[8],'Kink position and the opening constraint','(a) Original 90-point map for xk = −10 to 10 mm and yk = −20 to 24.5 mm. Fill distinguishes release by 8%, release only at 8–40%, no release found to 40%, and the unclassified centered reference. Circles mark FEM tip reopening, the triangle mouth flare with a closed tip, and crosses closed tips. (b) Original-model height sweep at xk = −4.374433 mm; dashed line is the FEM horizon. (c,d) Collective and split-angle predictions at yk = 5 and 10 mm; objective FEM tip aperture divided by depth uses the right axis.')
P('At yk = 10 and 22.5 mm, model thresholds are approximately 0.04438 and 0.07497. F1–F4 denote observations or terminal horizons, not four equivalent release measurements. F3 and F4 remain tip-closed despite crossing the reduced release condition.')
P('The 8–40% extension is model-only. Collective aperture agrees better with the displayed shifted-slit paths than the reference slope-ratio constraint; this does not exclude every asymmetric continuum mode.')

PAGE('S6 Signed-pretilt validation')
FIG(8,F[9],'Signed pretilt and parameter transfer','(a) Original Abaqus fields at opposite signed pretilts, preserving geometry and stress colors. (b) Opening-angle paths. (c) Model and FEM at +5° and −5° using the same fitted parameters. (d) Shifted-slit control at y = 5 mm. Solid/dotted FEM lines denote loading/unloading; model lines are dashed. Horizontal coordinates retain the source normalization.')
P('Signed pretilt changes geometry and branch selection while retaining the untilted event calibration. This tests the signed kinematics and contact convention. It does not validate every multi-slit transfer or select a dynamic landing.')

PAGE('S7 Calibration and limits of transfer')
P('RR and RL are identified separately. Both have a 120-mm grip span and 8.5-mm effective carrier width inside the nominal 10-mm envelope; upper slits lie at 0.68 and 0.70 of the core. Table S1 lists frozen values for each family’s width scans.')
src=next(t for t in d0.tables if t.cell(0,0).text=='Parameter')
T('Table S1. Effective parameters in the normalized model.',[c.text for c in src.rows[0].cells],[[c.text for c in r.cells] for r in src.rows[1:]],[25,64,26,26,35],9)
P('eta1 and eta2 are dimensionless attachment-offset multipliers, distinct from separation ηᵢ. fᵢ scales opening stiffness and ρ enters coupling as ρ√(k₁k₂). emod is an effective coefficient, not measured Young modulus. Stored energy is Π/E*; dimensional reaction is (E*/S)λᵧ.')
P('RR fitting uses 2/4- and 8/8-mm upper/lower necks, sustained aperture thresholds 0.02, 0.05 and 0.10, mouth motion, amplitudes and completed histories. Displacements use ±0.18-mm windows with low-kinetic-energy frames preferred. Barrier amplitude reaches its lower bound, so its width is poorly identified.')
P('RL uses 8/8- and 6/6-mm geometries, event inputs scaled by 0.12 mm and motion by 1.5 mm; occupied histories enter the objective. These paths are calibration records. A separate three-slit refit improves all four fitted TcBr motions but worsens all four held-out TrBc motions and all eight unfitted force histories.')

PAGE('S8 Continuum protocol and numerical controls')
FIG(9,F[10],'Loading-rate and mesh checks','(a,b) Narrow-neck RL force and 100 K/Eint for 12- and 24-s ramps, with upper/lower necks 6.78125/8 mm. (c,d) Separate core-clamped RR/RL force histories under rate and mesh changes; RL includes the third-mesh event window and zero-damping control. The two cohorts have different end conditions.')
P('The narrow-neck model uses unit depth, frictionless contact, CPS4 elements with CPS3 transitions, C₁₀ = 0.130872 MPa and D₁ = 0.153846 MPa⁻¹. Moving the upper neck boundary preserves mouth nodes. HHT damping is −0.05; maximum increment and field interval are 0.02 s. Ramps to 24.2 mm last 12/24 s, followed by 1/2-s holds.')
P('The last positive-contact frame before three consecutive resultants below 10⁻⁸ N defines release. Pre-release pairs are 0.082948/0.074277 N and 0.082971/0.074273 N: decreases of 10.45% and 10.48%. These compare two contact releases; the model’s +6.39% compares a fold with upper release. Transients and second-event sensitivity remain.')

PAGE('S9 Specimens and physical end arrangements')
FIG(10,F[11],'Physical end arrangements and grips','(a) RR–TcBr, RR–TrBc, RL–TcBr and RL–TrBc preserve rectangular and crossbar ends. (b,c) Grip photographs. TrBc has the rectangular neck at the top and crossbar at the base; TcBr exchanges them. These Main Figure 3 fixtures differ from the rectangular-neck width sweep.')
P('TPU 95A specimens were printed with their gaps. Five-slit silicone cores were cast with circular root holes and cut from the side after curing; their nominal core is 80 × 10 × 16 mm. One specimen was tested per layout.')
P('An MTS C45 records machine travel and force at approximately 15 Hz. Inferred speeds are 20.038–20.051 mm/min for three-slit, 20.037–20.052 mm/min for four-slit, and 10.022–10.025 mm/min for five-slit silicone. The speed of the four end-exchange tests was not recovered.')
P('Machine travel includes end-section deformation and differs from core shortening. End-exchange head paths use initial marker spacing D₀. Force and video have independent clocks. The RR–TrBc exchange occupies U/D₀ ≈ 0.114–0.118 experimentally, versus about 0.192 in the beam model; this timing mismatch remains.')

PAGE('S9 Visible opening and finite events')
FIG(11,F[12],'Finite-event sequences under neck and position changes','(a,b) RR/RL sequences versus lower-module shift s and upper-neck width, at wB = 10 mm. Figure S1 defines the reference. R₁/R₂ denote finite events at release; L with contact-state subscript denotes finite loss of branch stability. Unresolved histories are separately marked. Main Figure 3i–n classifies visible-aperture sequences instead.')
P('Main width maps contain 289 designs per family, with 2–10-mm necks in 0.5-mm steps and histories to U = 24.2 mm. Visible opening uses Aᵢ ≥ 0.05; repeated states are merged while retaining every finite input interval. RR gives 241 lower-only, 3 upper-only, 42 transfer and 3 accumulation histories. RL gives 138 lower-only and 151 accumulation histories.')
P('Optical words are not contact words. In RR at upper/lower widths 2/2.5 mm, the lower slit retains a 0.6961-mm gap after its aperture falls below threshold. Apparent transfer therefore does not imply reclosure.')
P('All 237 position histories displayed in Figure S10 are complete: 121 RR and 116 RL. The wider source archive also includes a separate width scan with two unbracketed switches at (wT,wB) = (5.625,6) and (9.5625,2) mm. Those width records are not displayed here. Event count, largest force drop, net force change and branch slope remain different quantities.')


PAGE('S10 Force recovery and experimental stage means')
FIG(12,F[13],'Neck width and force recovery','(a) Complete nine-width lower-neck stress sweep at wT = 10 mm. (b) Sustained aperture-onset and finite-event inputs. (c) Five RL paths at wT = 6.78125–8 mm and wB = 8 mm; the axis retains 10⁴P/E* in mm⁻¹. Recovery-to-loss ratios are 1.811, 1.609, 1.317, 0.936 and −0.030 in increasing-width order.')
P('The lower-neck series contains 1,316 states and 19 finite events, all completed before U = 12 mm. Over 12–24.2 mm, widths 2–4 mm recover force, the 5-mm force range is 0.835% of its mean, and widths 6–10 mm have descending fitted trends. Sustained onset is Aᵢ ≥ 0.05 over 0.15 mm, distinct from release.')
P('For the neck-width cohort, H = 120 mm and σ/σ₀ = (P/P₀)(W/wB), where σ₀ = P₀/(bW), W is nominal body width and b is depth.')
P('Upper-neck pre-event levels change by +6.39% at 6.78125 mm and −9.80% at 8 mm, crossing equality near 6.97458 mm. Endpoints differ from the measured stage averages below.')
T('Table S2. Specimen 5 means from trapezoidal integration over jaw travel.',['After opening','Start Ujaw (mm)','End Ujaw (mm)','Mean force (N)'],[['S2','4.39022','5.78258','0.6114'],['S1','6.21687','10.28244','0.3076'],['S5','10.70586','14.79372','0.2095']],[42,44,44,46])

PAGE('S10 Recorded states and single-event controls')
FIG(13,B['S11_continued_RR_RL'],'Complete early RR and RL state–force records','Each row pairs camera frames, force–shortening and force–marker-position plots. Black guides locate slits. IDs match Main Figure 5a. Photographs use image shortening Uimg; force uses machine travel and its full-record maximum. Duration-only pairing does not establish exact force–video synchronization.')
FIG(14,B['S12_continued_Controls'],'Single-event silicone controls','Specimens 1 and 4 show reference, pre-event and post-event states with matching numbers in force–travel and force–position plots. xMi follows the same ink marker near Si. Dashed arrows join sampled endpoints; gray bars give picking bounds. These supplement multi-event specimens 2, 3 and 5 in Main Figure 5.')

PAGE('S10 Complete force records and frame registration')
P('In Main Figure 5, each numbered camera state is paired with force and travel. Specimen 3 states 4 and 5 are frames 2294 and 2319, separated by 0.833 s. M2 crosses the reference axis while force decreases:')
T('Table S3. Specimen 3 event-bracketing observations.',['State','Frame','Ujaw (mm)','Force (N)','xM2 (mm)'],[['4','2294','12.767312','0.803000','−8.225738'],['5','2319','12.906417','0.601550','+6.382357'],['Difference','25','0.139105','−0.201450','+14.608095']],[25,25,42,42,42])
P('Five-slit video is registered to the machine record after removing lower-grip translation. The earlier six verified positions per specimen and new event selections remain distinct. The 25-frame bracket shows a crossing and force loss, not a resolved fixed-input trajectory. Picking bounds are not uncertainty from repeated specimens.')
P('The force is the whole-specimen reaction. Area under force versus transverse marker position is not axial work; axial input work uses jaw travel.')

PAGE('S11 Symmetry of complete mechanical problems')
P('Transform reference geometry, material frames, contacts, grips, loading, initial state and observer together. For nonsingular coordinate map Tg, energy and constrained-tangent covariance give')
E('covariance','D61',dd)
P('Gaps and the critical cone transform with the slit permutation. Axial reflection mv reverses mouth sides and xᵢ while preserving aperture. Horizontal reflection mh exchanges sites and preserves transverse sign; r₂ exchanges sites and reverses that sign. LL and LR are exact images of transported RR and RL problems; separately fitted RR/RL specimens are not mutual symmetry images.')
E('placement','S24');E('burnside','D63',dd)
P('For a chiral seed, four placements are distinct. Identity fixes 16 ordered pairs, mv fixes none, and each site-exchanging operation fixes four. Equivalent ends give six classes. Fixed unequal ends retain identity and mv, giving eight.')
T('Table S4. Six classes for ordered lower/upper placements.',['Class','Ordered members','Measured pair / record'],[['A','(e,e), (r₂,r₂), (mv,mv), (mh,mh)','(e,e) / 11'],['B','(e,mv), (mv,e), (r₂,mh), (mh,r₂)','(mh,r₂) / 17'],['C','(r₂,e), (mh,mv)','(mh,mv) / 8'],['D','(mh,e), (r₂,mv)','(r₂,mv) / 5'],['E','(e,r₂), (mv,mh)','(e,r₂) / 2'],['F','(e,mh), (mv,r₂)','(e,mh) / 14']],[16,109,51])
P('The same relative half-turn occurs in C and E, but their ordered embeddings differ. A branch retaining residual architecture symmetry has paired histories; a selected branch can break that symmetry. These classes count complete boundary-value problems, not modes or observed sequences.')

PAGE('S11 Reference geometry of the placement classes')
FIG(16,F[6],'RR unit placements','Rows specify lower-unit placement and columns upper-unit placement. Identity e, half-turn r₂, axial mirror mv and transverse mirror mh generate sixteen ordered placements. Each letter identifies an equivalence class for the complete problem under equivalent ends. Original carrier inclinations are preserved.')
P('The operation acts on orientation and site together: mv preserves the sites, whereas mh and r₂ exchange them. Reflecting the slit word alone discards carrier geometry and its placement relative to the grips.')
P('For example, (e,r₂) maps to (mv,mh) under mv or mh and is fixed by r₂, giving class E. Class sizes are 4, 4, 2, 2, 2 and 2. This geometry catalog complements the measured and transported records in Main Figure 6d.')
P('Covariance guarantees corresponding equilibria only when boundaries, contact conventions and the followed branch transform consistently. Stability uses the same full Lagrangian Hessian and feasible cone as Section S3.')

P('Source IDs are listed in Table S4. The complete sixteen-placement matrix is Main Figure 6d: six EXP measurements and ten TX symmetry transports. Transports retain source input and time; site exchange relabels S1 ↔ S4 and S2 ↔ S3. Transverse sign reverses under mv and r₂. These are not sixteen independent experiments.')
PAGE('S11 Measured representatives: classes A–C')
FIG(18,O/'Figures/SI/Figure_S15_part1.png','', '',maxh=158)
PAGE('S11 Measured representatives: classes D–F')
PIC(O/'Figures/SI/Figure_S15_part2.png',166,maxh=158)
P('Figure S15 continued. Panels j–r show classes D–F using the same complete-record normalization and observer definitions as panels a–i. The full sixteen-placement measured/transported matrix is Main Figure 6d.','Caption')
H('S11.3 Connected units',2)
P('Serial RL units share interface translation and rotation, redistributing shortening and bending. The tested passive serial, doubled-section and compact variants retain snapping but suppress the isolated upper-mouth return. Replaying the full isolated interface history reproduces 111 states within 7.46 × 10⁻¹⁴ mm. This verifies the interface explanation, not a passive connector that enforces the history.')
PAGE('S12 Five-slit competition at fixed local laws')
FIG(21,F[14],'Five-slit positions at identical local laws','(a) RLRLR, RRLRR and RRRRR profiles, with S1–S5 upward. Stations are [16,y₂,40,y₄,64] mm. (b–d) First-release site for 729 position pairs per architecture under common local laws. Each path starts from its own admissible CCCCC state at Ucore = 4 mm and ends by 18 mm. Access from the unloaded state was not tested.')
P('The 80 × 10 × 16-mm core has a 0.190943-mm kerf, 0.578622-mm root-hole radius and 1.021378-mm ligament. Full-width ends fix transverse position and orientation without terminal necks. The grid uses y₂ = 17.6–38.4 mm and y₄ = 41.6–62.4 mm in 0.8-mm steps.')
P('Uniform transferred coefficients are k = 0.000476843, kα,ref = 0.338226, eta = 1.372847, ρ = 0.185225, βV = 1.454879, ω₀ = 0.016919 and emod = 0.00313467 in registered units. Force conversion uses Eref = 0.779997 MPa. These are not fits to the silicone specimens.')

PAGE('S12 Position and local rotational stiffness')
FIG(22,F[15],'Position and local rotational stiffness','(a–c) First-release site versus y₂/L and r = kα₂/kα,ref at y₄ = 59.2 mm for Figure S16 patterns. (d) Release input at y₂ = 32.8 mm. Color/marker identifies architecture; crosses above 18 mm denote no admissible start. r scales local root-to-carrier relative-rotation energy, not thickness.')
P('At y₂ = 28 mm and y₄ = 59.2 mm, r = 1, 0.3 and 0.1 give S3-, S2- and S1-first designs at 7.523901, 10.631891 and 8.044387 mm. At r = 0.3, S1 initially has less moment, yet S2 reaches zero first. The evolving moment selects release.')
P('The combined archive has 5,100 designs: 4,678 release, of which 3,448 admit negative opening curvature and 1,230 open stably. Another 412 reach 18 mm without release; ten lack the prescribed start. A first-site map does not establish a stable intermediate stage.')

PAGE('S12 Stable loading intervals and design sensitivity')
P('At y₂ = 35.2 mm and y₄ = 59.2 mm, uniform RLRLR enters CCOOC at 7.0894509 mm and leaves at 8.7975093 mm, giving 1.708058 mm of stable travel. Twenty-seven interior samples have positive remaining moments and constrained curvature. Reference-scaled reaction is approximately 0.997–1.050 N.')
T('Table S5. Stable-stage extension at y₄ = 59.2 mm.',['y₂ (mm)','CCOOC selected','Start U (mm)','End U (mm)','Span (mm)'],[['33.6','No','—','—','0'],['34.0','No','—','—','0'],['34.4','No','—','—','0'],['34.8','Yes','7.118313','8.021365','0.903052'],['35.2','Yes','7.089451','8.797509','1.708058'],['35.6','Yes','7.059862','9.649481','2.589619'],['36.0','Yes','7.029502','10.577680','3.548178']],[27,42,37,37,33])
P('Steps 0.125 and 0.0625 mm preserve all seven itineraries, with largest paired event-input difference 1.44 × 10⁻¹⁰ mm. Zero span means that CCOOC was not selected on the recovered path, not that no such equilibrium exists.')
P('At terminal S2 release, retained-contact curvature is positive but the newly feasible opening direction is negative. The candidate near y₂ = 34.29926 mm shares this distinction. Neither contact admissibility nor the zero of conditional interaction near 32.291 mm locates stable-stage access.')
E('stage_estimate',expr=r'\Delta U \simeq -\frac{p_{j}^{post}}{p_{j,U}^{post}},   p_{j}^{post}>0,   p_{j,U}^{post}<0')
P('This estimate assumes nearly constant moment depletion; otherwise integrate the branch rate. For geometric parameter ρ and a smoothly persisting destination B,')
E('destination_chain',expr=r'\frac{dp_{j}^{post}}{d\rho}=p_{j,\rho}|_{B}+p_{j,U}|_{B}\frac{dU_{c}}{d\rho}')
P('The first term changes the destination at fixed input; the second shifts the trigger input. First-release timing and stable travel are different objectives. The relation ceases to describe one family when the selected itinerary changes.')
P('A separate 100 × 12.5-mm continuum spacing cohort is not matched to the silicone tests. At U = 14 mm, orders [6,24,24,6] and [24,6,6,24] mm give one lower-S1 material point displacements −5.22 and +4.38 mm. A two-event path has opposing transverse increments +1.06 and −1.94 mm and force losses 0.198 and 0.248 N. These rapid intervals are dynamic.')

PAGE('S13 Initial gap and three-slit transfer')
FIG(23,F[16],'Initial gap and three-slit release','(a) Meshes at gaps 0.03 and 0.24 mm. (b) S2 event input versus gap for necks 1.92, 2.56 and 3.20 mm; colors/markers identify width. (c) Four complete paths at the reference width, with gap colors matching the extreme meshes. (d) Post-event tangent divided by pre-event force, in mm⁻¹. Tested paths retain the S2 event and COC destination.')
P('For equilibrium R(z,U,g₀) = 0 and releasing moment p(z,U,g₀) = 0, a regular event family satisfies')
E('gap',expr=r'R_{z}z_{g}+R_{U}U_{g}+R_{g}=0,   p_{z}z_{g}+p_{U}U_{g}+p_{g}=0',size=10)
P('This augmented system gives sensitivity when nonsingular; a fold needs its own singularity condition. The relaxed post-event tangent need not follow the event-input trend.')
P('A separate seven-kerf comparison uses sustained 0.25-mm normal opening. From 0.03 to 0.24 mm kerf, model threshold falls from 1.32684% to 0.350104%, while continuum threshold rises from about 2.2% to 2.8%. Both open first at S2. This is a transfer limitation, not agreement on gap sensitivity.')

PAGE('S14 Continuum registration references and records')
P('The stationary continuum uses compressible neo-Hookean energy, with deformation gradient F, J = det F and I₁ = F:F:')
E('neo','S22')
P('A local thickness stretch enforces plane stress. Contact derives from a conservative penalty with updated normal and closest-point geometry [2,3]. The stationary RL reference is 110 × 10 × 1 mm, with 570 nodes and 873 triangles; both end sections fix rotation and transverse motion. Penalty is 40 N/mm³ and Q is lower-lip node 225. These stationary states differ from the transient cohorts in Figure S8.')
P('For reduced-model curvature, the mean-square displacement metric uses 15 Gauss points per elastic segment and rigid lip. It contains no density and is not a mass matrix. Normalized curvature has units mm⁻². At multiple weak contacts, an unconstrained eigenvector is insufficient unless all opening inequalities hold.')
P('End-exchange meshes are 165 mm high. The rectangular module has a 3 × 5-mm neck and 6 × 25-mm stem; the crossbar has a 36 × 5-mm shoulder and 6 × 20-mm stem. Only stem node sets are clamped. Their explicit head histories use prescribed normalized travel, separately from stationary event calculations.')
P('The Main Figure 1 threshold is 4.708954 mm on the RL upper-mouth path. Saved positions 4.659575 and 4.758333 mm give a 49.379-μm symmetric endpoint margin. This computed margin is not measured sensor resolution, cycling reliability or tolerance under output load.')
H('Source recordings',2)
P('The companion archive indexes end-exchange videos, all five silicone force records and videos, six assembly source IDs, FEM jobs and model states. The five complete silicone force records are retained in Main Figure 5; supplementary figures and tables report the complementary observations. Unassembled movie sets are not assigned new submission movie numbers.')
H('References',2)
P('[1] B. Durà Faulí, L. Kwakernaak, M. van Hecke, Sci. Adv. 2026, 12, eaeb9750. https://doi.org/10.1126/sciadv.aeb9750',size=9.5)
md=Document(MAIN0)
for a,b in [(50,2),(51,3)]:
 p=next(p for p in md.paragraphs if p.text.startswith(f'[{a}] '))
 P(re.sub(r'^\[\d+\]',f'[{b}]',p.text),size=9.5)
P('[4] A. Lemaître, C. Maloney, J. Stat. Phys. 2006, 123, 415–453. https://doi.org/10.1007/s10955-005-9015-5',size=9.5)
P('The relaxation identity in Section S5 is standard [4]; its application retains the registered geometry, contact and force convention.',size=9.5)

def clean(d):
 for e in d.element.xpath('.//w:t'):
  if e.text:e.text=us(e.text)
 for e in d.element.xpath('.//w:lang'):e.set(qn('w:val'),'en-US')
 for e in d.settings.element.xpath('./w:trackRevisions'):e.getparent().remove(e)
 for e in d.element.xpath('.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference'):e.getparent().remove(e)
 used=set(d.element.xpath('.//@r:embed|.//@r:id|.//@r:link'))
 for rid,rel in list(d.part.rels.items()):
  if rel.reltype.endswith('/image') and rid not in used:del d.part.rels[rid]
  if rel.reltype.endswith('/comments'):del d.part.rels[rid]
 d.core_properties.comments=''
clean(doc)
doc.core_properties.title='Supporting Information for Sequential Slit Snapping'
doc.core_properties.author='Dijia Zhong, Jian Xiong, and Jaehyung Ju'
doc.save(O/'01_Updated_SI.docx')
for name,value in [('equations',eqs),('figures',figs),('page_plan',pages),('asset_manifest',assets)]:
 (O/'Evidence'/f'{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [SI0,DER0,MAIN0,FO/'01_SI_Focused_with_Derivation.docx']}
(O/'Evidence/source_hashes.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
(O/'_tmp/artifact.md').write_text('Reference: '+str(SI0)+'\nScientific style retained. Requested condensation and consolidation. A4; margins 17,17,17,16 mm. Times New Roman 10.5 pt text, 9.5 pt captions, 12 pt headings. Editable Office equations. All sixteen focused scientific plates retained; six black-line continuation plates consolidated into four pages. Duplicate scenic analogy photos omitted from compact SI, originals retained. Thirty planned scientific page groups. Originals unchanged. Render and inspect every page.\n',encoding='utf-8')
lines=[textel(e) for e in doc.element.body]
(O/'_tmp/final_si_text.txt').write_text('\n'.join(lines),encoding='utf-8')
print(json.dumps({'planned_pages':len(pages),'equation_groups':numeq,'native_math':len(doc.element.xpath('.//m:oMath')),'figures':len(figs),'images':len(doc.inline_shapes),'words':len(' '.join(lines).split())}))

