"""Six scientific sections and six figures, preserving the current evidence spine."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,json,re,hashlib
from docx import Document
from docx.shared import Mm,Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
SRC=WS/'Submission_Review_20261021/Manuscripts/Reviewed_Main_20261021.docx'
doc=Document(SRC);old=list(doc.paragraphs);source_math=[hashlib.sha256(etree.tostring(e,method='c14n')).hexdigest() for e in doc._element.xpath('.//m:oMath')]
for child in list(doc._element.body):
 if child.tag!=qn('w:sectPr'):doc._element.body.remove(child)
ledger=[];eq_order=[]
def alltext(p):return ''.join(p._p.xpath('.//w:t/text()'))
def replace_text_nodes(p,fn):
 nodes=p._p.xpath('.//w:t');s=''.join(n.text or '' for n in nodes);n=fn(s)
 import difflib
 for op,a,b,c,d in reversed(difflib.SequenceMatcher(None,s,n,autojunk=False).get_opcodes()):
  if op=='equal':continue
  off=0;done=False
  for t in nodes:
   v=t.text or '';end=off+len(v)
   if (end>a and off<b) or (a==b and off<=a<=end and not done):
    t.text=v[:max(0,a-off)]+(n[c:d] if not done else '')+(v[max(0,b-off):] if b<end else '');done=True
   off=end
def append(i,replace=None):
 e=deepcopy(old[i]._p);doc._element.body.insert(len(doc._element.body)-1,e)
 p=doc.paragraphs[-1]
 if replace:replace_text_nodes(p,replace)
 ledger.append({'new_paragraph':len(doc.paragraphs)-1,'old_paragraph':i,'operation':'retained or locally updated','scientific_source':'baseline Main paragraph '+str(i)})
 return p
def para(text,source,style='Normal'):
 p=doc.add_paragraph(text,style=style);ledger.append({'new_paragraph':len(doc.paragraphs)-1,'operation':'rewritten','scientific_source':source});return p
def heading(text):return para(text,'six-section argument organization','Heading 2')
def eq(i):
 p=append(i);n=int(re.search(r'\((\d+)\)\s*$',p.text)[1]);eq_order.append(n);return p
def figure(n,stem,captionfile):
 path=ROOT/'Figures'/(stem+'.png');assert path.exists(),path
 p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run().add_picture(str(path),width=Mm(178));p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(3)
 text=(ROOT/'Figures'/captionfile).read_text(encoding='utf-8').strip();text=re.sub(r'^Figure \d+\.',f'Figure {n}.',text)
 c=doc.add_paragraph(style='Caption');a,b=text.split('. ',1);c.add_run(a+'.').bold=True;c.add_run(' '+b);c.paragraph_format.keep_together=True;c.paragraph_format.keep_with_next=False
 p._p.xpath('.//wp:docPr')[0].set('descr',text)
 ledger.append({'new_paragraph':len(doc.paragraphs)-1,'operation':'figure reorganization','scientific_source':str(path),'figure':n})

for i in range(5):append(i)
ABSTRACT=('Elastic instabilities convert continuous loading into discrete changes of force and configuration. Programming successive actions, however, requires predicting both which instability occurs next and the signed motion delivered at a specified output. A contact-constrained finite-rotation model derives slit interactions from compatible carrier and terminal deformation. Conditional relaxation gives state-dependent opening stiffness, while contact-admissible stability distinguishes continuous release, cooperative opening and competitive exchange. Fixed-coefficient kinematic controls and physical-terminal comparisons identify how the surrounding structure selects participation. Stationary energy channels separate resistance to escape from energy release and output direction. Complete-unit symmetry reduces the multislit design space, while interface and spacing controls test which responses can be transferred. A two-slit continuum path combines successive compressive-reaction drops with opposite axial and transverse increments of the same material point; particle-free four-beam calculations also reach later openings at lower reaction levels. The results establish a joint force-and-motion description of sequential snapping and provide mechanical criteria for single-input sequential actuation and switching.')
para(ABSTRACT,'Supported summary of six Results sections; no new claim');assert len(ABSTRACT.split())<=200
append(6)
for i in [7,8,9]:append(i)
para('We connect these quantities through a finite-rotation energy with unilateral contact. The argument proceeds from compatible geometry and contact resistance to the states that can be reached, then to the force and motion between them. Fixed-coefficient restrictions test the role of carrier curvature; terminal experiments and parameter controls test opening participation. Stationary channels resolve escape and release, and complete-unit transformations delimit response equivalence. Controlled multislit and assembly comparisons finally test whether an opening word, a final shape or a scalar force curve is sufficient to specify a sequential action.','baseline Main10 plus six-section outline')
append(11)
heading('2.1. Compatible mechanics selects cooperative and competitive opening')
para('A partial cut makes the surrounding beam part of its switching mechanism: opening changes the compatible deformation of the carrier and therefore the resistance at neighboring cuts. The two-slit system provides the minimal setting in which this redistribution can be resolved (Figure 1).','Main14,26,41; energy derivation in SI S2')
append(14)
append(15);eq(16);append(17,lambda s:s.replace('Section S0','Section S1'))
para('The final model reconstructs translations by integrating a shear-free director field [27]. Its two-slit representation retains eight axial extensions, eight mean-director increments, nine free section directors and two lip-rotation coordinates per slit, giving 29 unknowns before endpoint closure. A section director is independent of the carrier chord, and each lip rotates relative to its adjacent section. The finite position maps and integrated carrier energy are derived in Sections S1 and S2.','final matrix_model.py; main_mechanics_bridges_and_preservation_ledger independent_coordinates; old Main18–23')
append(24);eq(25);append(26);eq(27)
para('Each carrier and mouth contribution is assembled once on the common coordinate graph. The normalized energy includes the carrier energies Πe/E*, alignment terms, the identified direct-opening matrix Kdir and conservative root corrections Vi. Compatibility is imposed on the assembled geometry before internal coordinates are relaxed; independently clamping and summing cells would remove the motions responsible for redistribution.','actual quadratic assembly; SI S2.3–S2.5')
append(28);eq(29)
para('The contact multiplier pi is the opening-conjugate resistance. The reaction follows from the derivative with respect to imposed shortening, while the consistent tangent is the Lagrangian Hessian HL, including the nonlinear closure curvature. The first variation gives equilibrium; the second variation tests its stability at fixed input. Neither a negative force slope under displacement control nor a backward marker increment alone is an instability criterion (Section S2).','SI first/second variation bridge; old Main30–31,43–47')
para('A fixed-coefficient intervention isolates the role of carrier bending. Straightening the carriers advances RL upper release from 11.904 to 8.949 mm and removes asymmetric RR exchange through 24.2 mm. One curved element per carrier recovers the full-model values within 0.082 and 0.004 mm, respectively; the full RL result lies in the FEM opening bracket 11.864–11.940 mm. Compatible curvature, rather than a particular midpoint discretization, is therefore needed for these predictions (Figure S10) [26, 27, 28].','baseline Main32 and frozen kinematic controls; no change in fit')
append(35,lambda s:s.replace('Figure 2a, b','Figure 1d,e'))
append(36);eq(37)
para('This Schur reduction describes a conditional minimum only when the internal block is positive definite. Kij measures how opening j changes the resistance at i after internal relaxation; negative and positive values favor and oppose further opening, respectively. The mixed loading vector kU accounts for compression at fixed openings. On a regular branch, equilibrium at open sites O and resistance at contacting sites A give','SI positive conditional block; baseline Main39')
eq(40)
append(41)
para('In the lower-open/upper-closed phase, redistribution through the first opening reinforces upper contact in the registered RR comparison and unloads it in RL. A regular release occurs when the total resistance vanishes; the local slit contribution can still be positive because carrier and terminal relaxation cancel it. A zero reaction therefore establishes access to an opening direction, not a finite snap. Stability must be tested on the critical cone of feasible perturbations:','baseline Main41–42,45; contact critical-cone derivation')
eq(46)
para('Here v is a full-coordinate perturbation and HL is the complete Lagrangian Hessian. A compressed contact restricts its opening increment; a zero-reaction contact admits the opening-positive direction. At the RL upper release, the old-contact tangent is positive but the newly admitted direction is negative. A distinct lower-energy stable candidate exists at the same shortening. These separate tests identify contact-triggered instability and a possible finite output without equating release to a smooth fold or predicting a unique dynamic landing [29, 30, 31].','baseline Main47; single-contact feasible-direction certificate in SI')
figure(1,'Figure_1_Model_and_Interactions','Figure_1_caption.txt')

heading('2.2. Terminal geometry controls participation and useful aperture')
append(53,lambda s:s.replace('Figure 3','Figure 2'))
append(54)
append(55)
append(56,lambda s:s.replace('Section S6','Section S3'))
append(59,lambda s:s.replace('(Figure 4a–d)','(Figure 2; Section S4)'))
append(60)
append(61,lambda s:s.replace('(Figure 4e, f)','(Section S4)'))
append(62)
figure(2,'Figure_2_Terminal_Control','Figure_2_caption_compact.txt')

heading('2.3. Energy channels separate escape from delivered force and motion')
para('The occupied state, escape saddle and possible destination must be compared at the same imposed shortening. Dimensional plane-stress continuum energies provide this comparison for separately registered two-, three- and four-slit cores (Figure 3). Their hyperelastic energy, contact tangent and thickness elimination are derived in Section S5 [39]. The reaction is the stationary energy derivative; prescribed shortening does not introduce an additional external −PU term.','baseline Main66–68; registered continuum formulation')
append(69,lambda s:s.replace('(Figure 5)','(Figure 3)'))
append(70);eq(71);append(72)
para('The full-field Hessian supplies an independent check. Each inspected saddle has one negative generalized direction, whereas fixing all mouth increments leaves a positive internal block. First N2/N3 modes are approximately single-opening; the second N2 and both N4 modes involve broader participation, with Neff=1.642–2.056 (Figure S12). These modes use a density-free reference-volume metric and identify collective opening at the selected states, rather than a vibration frequency or a slit-count scaling law.','baseline Main73–75, SI full-field modal records')
append(76);eq(77);eq(78);append(79)
para('The loading dependence further separates triggers. A weak unilateral contact with a negative released curvature gives a quadratic barrier in the remaining distance to release, whereas a nondegenerate interior fold gives the three-halves law. The selected reduced channels have fitted exponents 2.002 and 1.501, respectively (Section S5) [43]. Static channels quantify access and stationary state differences; inertia, relaxation and imperfections additionally affect transition timing [44, 45, 46, 47, 48].','baseline Main80–84; exact formulas preserved SI')
figure(3,'Figure_5_States_and_Energy','Figure_5_caption.txt')

heading('2.4. Multislit assembly and complete symmetry delimit response transfer')
para('Adding slits retains the same assembly principle. Carrier segments and mouth connections share one compatible graph; internal interfaces are identified before the external grips and contact constraints are applied. Conditional elimination follows assembly. Consequently, a repeated cell need not experience the loading history of an isolated cell, even when its local coefficients are unchanged (Sections S2 and S6).','main_mechanics_bridges_and_preservation_ledger assembly; shared-state consistency')
recovered=json.loads((ROOT/'Analysis/recovered_multislit_si_insertions.json').read_text(encoding='utf-8-sig'))
para(recovered['main_bridge'],'verified finite-chord N3/O3 source audit; distinct calibration and model family')
para('The three-slit comparisons expose both the value and the limits of this extension. At the selected RLR–TrBc lower head, analytical and FEM RMS errors are 0.48 and 0.63 mm; RLL–TcBr instead follows a different measured branch and gives 17.44 and 18.23 mm. A separate frozen RL 8/6 terminal-width transfer gives mouth-trajectory errors of 1.792 and 1.350 mm. These observer-specific comparisons retain their original calibration assignments and establish neither uniform accuracy nor an unseen experimental validation set (Sections S3 and S6).','SI FigureS11 and restoredM6; main_mechanics_bridges_and_preservation_ledger')
append(88,lambda s:s.replace('Figure 6a','Figure 4'))
eq(89)
para('The orbit sizes are 4, 4, 2, 2, 2 and 2. Fixed unequal ends remove the end-exchanging operations and give eight two-unit classes per seed; the general n-unit count is derived in Section S6. Equivalence therefore concerns the complete boundary-value problem, including loading, contact and transformed observers [49, 50, 51].','baseline Main90–92; Main22 moved to SI')
append(93);eq(94)
append(95,lambda s:s.replace('channel energies The','channel energies. The'))
eq(96);append(97)
para('Figure 4 tests this equivalence using one sixteen-case CC numerical cohort. Complete terminal-edge constraints give at most 0.577% pooled within-orbit RMS force scatter over common reached intervals. The six representatives contain five observed opening topologies: incomplete A shares F’s observed word. Thus a class transfers the full transformed mechanics, while an opening word discards force, amplitude and unresolved later events. The historical linear-elastic Explicit model retains its own mesh, material and protocol (Section S6).','June30 exact16 inputs and metric; Main99 updated by independent cohort audit')
para('The physical four-slit records provide a separate check of motion. Their design matrix contains six nominal RL representatives under three terminal designs, but the historical FEM overlays use complete stems and only one shoulder half. Reflection of the core alone therefore does not preserve the grip selector. Movies 2 and 3 document reconfiguration; full specimen, grip and scale registration remains necessary before claiming experimental orbit equivalence (Sections S3 and S16).','weekly_update_ledger; Independent_Cohort_Boundary_Audit; 18 design matrix')
append(102)
figure(4,'Figure_4_Symmetry_Response','Figure_4_caption_compact.txt')

heading('2.5. Ordered spacing selects the motion beyond an opening pattern')
append(107,lambda s:s.replace('Figure 7a','Figure 5a'))
append(108,lambda s:s.replace('Figure 7','Figure 5'))
append(111);eq(112);eq(113);append(114);append(115)
figure(5,'Figure_7_Multislit_Path_Selection','Figure_5_spacing_caption.txt')

heading('2.6. Successive force loss and reversed motion define sequential actions')
append(117,lambda s:s.replace('Equation (5)','Equation (5)'))
append(50,lambda s:s.replace('Figure 2c–f','Figure 6a,b'))
append(51)
append(118,lambda s:s.replace('Figure 8a, b','Figure 6c,d'))
para('Particle-containing two-rail calculations provide an additional control: two net force-loss intervals accompany reversal of the same lower-mouth midpoint, but intervening recovery and a higher later raw peak prevent an uninterrupted-descent claim. These records and the upright-RR and faster C4 comparisons remain in Section S15. The comparison distinguishes two drops, a decreasing peak envelope and decrease at every stored input, while keeping midpoint, mean mouth and material-point outputs separate.','baseline Main119 and assembly raw recovery audit')
para('A single-input mechanism can use an advance followed by withdrawal while the actuator continues compressing. A lower reaction at the later action supplies a separate force requirement. For an unloaded linear output xout=w x1+(1−w)x2, an off–on–off target requires a threshold between both pairs of event-adjacent states:','baseline Main103/122; virtual output criterion')
eq(104)
append(105,lambda s:s.replace('Section S6','Section S15'))
para('Negative-stiffness honeycombs and prescribed-softening linkages already tailor scalar force responses [24, 25]. Here, compatible state transitions additionally specify where a chosen output moves and which interface motions must be supplied. This supports sequential-motion and switching targets. Output work, cycle dissipation and repeatability remain properties of a loaded mechanism and require corresponding tests; a reversed local increment is not by itself a demonstration of mechanical nonreciprocity.','baseline Main122; bounded significance and literature matrix')
figure(6,'Figure_6_Force_and_Signed_Motion','Figure_6_caption.txt')
append(123);append(124);append(125)
append(126)
for i in [127,128]:append(i)
weekly=json.loads((ROOT/'Analysis/Main_SI_Cohort_Paragraph_Replacements.json').read_text(encoding='utf-8'))
exp=next(x['new_text'] for x in weekly['replacements'] if x['document']=='Main' and x['paragraph_index_zero_based']==129)
para(exp,'weekly cohort and grip audit; baseline Main129')
for i in range(130,len(old)):append(i)

# Map retained numbered Main equations, preserving their native math exactly.
eqmap={n:i+1 for i,n in enumerate(eq_order)}
for p in doc.paragraphs:
 if p._p.xpath('.//m:oMath') and re.fullmatch(r'\s*\(\d+\)\s*',p.text):
  replace_text_nodes(p,lambda s:re.sub(r'\((\d+)\)',lambda m:'('+str(eqmap[int(m[1])])+')',s))
 else:replace_text_nodes(p,lambda s:re.sub(r'(Equations?\s*)\((\d+)\)',lambda m:m[1]+'('+str(eqmap.get(int(m[2]),int(m[2])))+')',s))
for p in doc.paragraphs:
 replace_text_nodes(p,lambda s:s.replace('Section 2.4 gives one concrete target','Section 2.6 gives one concrete target'))
 # New paragraph source locators are old SI numbers unless explicitly full new section.
 for r in p.runs:
  if r.font.name is not None:r.font.name='Times New Roman'
 p.paragraph_format.widow_control=True
 if p.style.name=='Normal':p.paragraph_format.space_after=Pt(5)

# Sources retain the old table/figure numbers until the final SI map is stable.
for title in ['Title','Heading 1','Heading 2','Heading 3']:
 doc.styles[title].font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
doc.save(ROOT/'Manuscripts/State_Based_Main_20261021.docx')
counts={};section='Front'
for p in doc.paragraphs:
 if re.match(r'^2\.\d\.',p.text):section=p.text
 elif p.style.name=='Heading 1' and not p.text.startswith('2.'):section=p.text
 counts.setdefault(section,{'words':0,'equations':0,'figures':0})
 if p.style.name!='Caption':counts[section]['words']+=len(p.text.split())
 counts[section]['equations']+=bool(re.fullmatch(r'\s*\(\d+\)\s*',p.text))
 counts[section]['figures']+=len(p._p.xpath('.//wp:inline'))
out={'source':str(SRC),'source_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'main_equation_map':eqmap,'retained_main_equations_old':eq_order,'removed_main_equations_to_SI':[n for n in range(1,28) if n not in eqmap],'six_sections':[p.text for p in doc.paragraphs if re.match(r'^2\.\d\.',p.text)],'abstract_words':len(ABSTRACT.split()),'figures':len(doc.inline_shapes),'section_counts':counts,'paragraph_ledger':ledger,'number_map_pending':True}
assert len(out['six_sections'])==6 and len(doc.inline_shapes)==6
(ROOT/'Analysis/main_build_manifest.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'Sources/Main_before_final_crossrefs.txt').write_text('\n'.join(f'{i} {p.text}' for i,p in enumerate(doc.paragraphs)),encoding='utf-8')
print(json.dumps({k:v for k,v in out.items() if k not in ['paragraph_ledger','source']},ensure_ascii=True))
