"""Task-scoped builder, renderer and checks; all new outputs stay in ROOT.
Run using the bundled Python with -I. --render-only reruns layout checks.
"""
from pathlib import Path
import sys,os,json,re,hashlib,subprocess,copy,collections
ROOT=Path(__file__).resolve().parents[1]; OLD=ROOT.parent
sys.stdout.reconfigure(encoding='utf-8');os.environ['TEMP']=str(ROOT/'_tmp');os.environ['TMP']=str(ROOT/'_tmp')
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree
RUNTIME=Path('C:/Users/Dell/.cache/codex-runtimes/codex-primary-runtime/dependencies')
SKILL=Path('F:/codex-home%/plugins/cache/openai-primary-runtime/documents/26.1112.11217/skills/documents')
FILES=['Sequential_Snapping_Main_Figure4_core.docx','Sequential_Snapping_SI_crossrefs_matched.docx','Figures3_4_redrawn_with_captions.docx','Reviewer_response_verified.docx','Figure3_4_reading_guide_ZH.docx']
changes=[]
def alltext(el):return ''.join(el.xpath('.//w:t/text()|.//m:t/text()'))
def plain(p,text):
 assert not p._p.xpath('.//m:oMath'), 'Do not flatten native math'
 changes.append({'old':p.text,'new':text});p.text=text
def replace_flat(el,old,new):
 # Replace across run boundaries while preserving all math and run formatting.
 if old==new:return
 nodes=el.xpath('.//w:t');text=''.join(n.text or '' for n in nodes)
 while old in text:
  start=text.index(old);end=start+len(old);off=0;done=False
  for n in nodes:
   t=n.text or '';a,b=off,off+len(t);off=b
   if b<=start or a>=end:continue
   left=t[:max(0,start-a)];right=t[max(0,end-a):] if end<b else ''
   n.text=left+(new if not done else '')+right;done=True
  text=''.join(n.text or '' for n in nodes)
def renumber(doc,si=False):
 eq={i:i+1 for i in range(1,9)};eq[9]=1;eq[10]=10
 for p in doc.element.xpath('.//w:p'):
  txt=''.join(p.xpath('.//w:t/text()'))
  for m in reversed(list(re.finditer(r'\bEquations?\s+(?:\(\d+\)|\d+)(?:\s*(?:and|–|,)\s*(?:\(\d+\)|\d+))*',txt))):
   old=m.group();new=re.sub(r'\d+',lambda z:str(eq.get(int(z.group()),int(z.group()))),old)
   replace_flat(p,old,new)
  # Only main-text section numbering moves. SI sections S1... remain unchanged.
  txt=''.join(p.xpath('.//w:t/text()'))
  for m in reversed(list(re.finditer(r'\bSection ([14])\b',txt))):replace_flat(p,m.group(), 'Section '+{'1':'4','4':'1'}[m.group(1)])
 if not si:
  for t in doc.tables:
   for c in t.rows[0].cells:
    for p in c.paragraphs:
     if re.fullmatch(r'\(\d+\)',p.text.strip()):
      n=int(p.text.strip(' ()'));p.text='('+str(eq[n])+')';p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
def setup(d,a3=False):
 s=d.sections[0];s.page_width=Mm(297 if a3 else 210);s.page_height=Mm(420 if a3 else 297)
 s.left_margin=s.right_margin=Mm(17 if a3 else 21);s.top_margin=s.bottom_margin=Mm(16 if a3 else 19)
 for name in ['Normal','Title','Heading 1','Heading 2','Caption']:
  st=d.styles[name];st.font.name='Calibri';st.font.color.rgb=RGBColor(0,0,0);st.font.size=Pt(11)
  rf=st.element.get_or_add_rPr(); fonts=rf.find(qn('w:rFonts'))
  if fonts is None:fonts=OxmlElement('w:rFonts');rf.append(fonts)
  fonts.set(qn('w:eastAsia'),'Microsoft YaHei')
  st.paragraph_format.space_after=Pt(7)
 d.styles['Title'].font.size=Pt(21);d.styles['Heading 1'].font.size=Pt(15);d.styles['Heading 2'].font.size=Pt(12)
 d.styles['Normal'].paragraph_format.line_spacing=1.12
def heading(d,t,newpage=False):
 p=d.add_paragraph(t,'Heading 1');p.paragraph_format.page_break_before=newpage;return p
def para(d,t):return d.add_paragraph(t)
def build_main_si():
 d=Document(OLD/'Sequential_Snapping_Main_restructured.docx');pp=list(d.paragraphs)
 math0=collections.Counter(etree.tostring(x) for x in d.element.xpath('.//m:oMath'))
 plain(pp[6], 'Sequential snapping lets one imposed displacement produce several spatial and force responses. Their relation is examined here in clamped beams with interacting slits. Two matched RL models preserve the same release sequence and upper-mouth return, yet the later pre-event force is 6.39% higher in one and 9.80% lower in the other, relative to the preceding pre-event value. Force lost at an event and recovered before the next one therefore require separate measurements. Five silicone layouts provide the experimental comparison: specimen 3 crosses its initial transverse position across a force-drop interval, whereas specimen 5 exhibits three decreasing stage-average forces of 0.6114, 0.3076 and 0.2095 N. A contact-constrained beam-energy model connects these observations to shared bending. Opening one slit changes the contact moment holding another shut; zero moment locates release and the curvature of the newly admitted motion distinguishes continuous opening from instability. End geometry changes whether opening is retained, transferred or accumulated. In a five-slit model, positions and mouth directions select the first release, and nearby positions create stable intermediate intervals spanning 0.903–3.548 mm of further shortening. Sixteen placements of two slit units form six symmetry classes under equivalent ends. These results connect spatial sequencing to the force carried between events, with one tested specimen per experimental layout.')
 plain(pp[12], 'Sequential mechanical action requires a structure to reach a position, carry a load, and move away when the next stage begins. Single-input sequencing already orders underactuated robots [24], soft-machine logic and actuation [25], thermally triggered kirigami recovery [26], and coupled twist and contraction [27]. Figure 1 introduces a proposed contact and readout function for interacting slits. The force and motion needed to assess that proposal are the subject of the following results.')
 plain(pp[13], 'The central comparison is Figure 4: preserving the opening sequence and transverse return does not preserve the ordering of successive pre-event forces. The Results begin with this comparison and the complete five-specimen experimental cohort. We then explain how a mouth can return while its slit opens further (Figure 2), and how end geometry changes the internal contact loading and subsequent force response (Figure 3). The proposed actuation and readout of Figure 1 are assessed after those results. Figures 5 and 6 address equivalent assemblies and the selection of release sites and stable intervals. Effective parameters are identified separately for each model family.')
 plain(pp[24],pp[24].text.replace('Here RL denotes a right-facing lower slit and a left-facing upper slit. ',''))
 plain(pp[60], 'The same opening sequence and transverse return can accompany opposite changes in the force reached before the next event. RL denotes a right-facing lower slit and a left-facing upper slit. Figure 4a compares two RL beam-model paths with the same lower release, lower-open/upper-closed branch fold and upper release. Figure 4b tracks the transverse displacement x2 of the mean of the two upper-mouth points; both paths return. Figure 4c compares the forces immediately before and after event 2 and immediately before event 3. This is the organizing result: the spatial sequence and its carried load must be evaluated together, but they are distinct observables.')
 plain(pp[68], 'Figure 4h1–h5 identifies all five silicone specimens at approximately the same jaw travel. The complete cohort is kept in specimen order, with photographs, force records and marker positions aligned across each row. Specimens 1 and 4 each show one resolved drop associated with S3 opening; specimen 2 shows S4 → S5 → S1; specimen 3 shows S4 → S1; and specimen 5 shows S2 → S1 → S5 (Figure 4i1–i5). These different layouts prevent the two highlighted observations from standing in for the entire experiment.')
 add=pp[68].insert_paragraph_before('The marker histories in Figure 4j1–j5 track one registered ink mark per specimen. In specimen 3, M2 near S2 moves from −8.13 mm at jaw travel 11.69 mm to +7.96 mm at 14.69 mm, across the S1-opening and force-drop interval (Figure 4i3,j3). The endpoints establish crossing of the initial transverse position. Six positions per specimen do not resolve the rapid motion or place the entire 16.09-mm change within the force drop.')
 pp[68]._p.addnext(add._p)
 plain(pp[69], 'Figure 4i5 defines the stage-average force on the complete specimen-5 record. Gold shading identifies the integration windows, and gold horizontal segments show their displacement-weighted means: 0.6114, 0.3076 and 0.2095 N over jaw-travel windows 4.39022–5.78258, 6.21687–10.28244 and 10.70586–14.79372 mm, respectively (Section S12.4). These stages follow S2, S1 and S5 opening, and their first-to-last mean decreases by 65.7%. Local rises remain in the raw force curve. Event-adjacent experimental levels use five-sample medians and do not resolve an instantaneous timescale.')
 plain(pp[56], 'Figure 3k–m makes the width comparison along a common loading coordinate. The top rectangular neck stays at 10 mm, the lower neck varies from 2 to 10 mm, and both ends remain constrained against transverse motion and rotation. Panel k plots normalized force against imposed shortening U/H. Panels l1 and l2 plot the lower and upper mean-mouth displacements against the same U/H, so a force change can be located at the same input as either mouth motion. A negative value of x2/H means motion across the initial transverse position; it is not a measurement of axial stiffness. The nine-width series is a separate rectangular-neck model family, not a geometric reproduction of the crossbar end-exchange specimens.')
 plain(pp[57], 'Figure 3m reduces the shaded final interval in panel k to one fitted slope per lower-neck width. Over the common interval U = 12–24.2 mm, the 2–4-mm designs have positive fitted slopes, the 5-mm design has a force range equal to 0.835% of its interval mean, and the 6–10-mm designs have negative fitted slopes (Figure S8). The slope is an ordinary least-squares interval statistic, not the instantaneous tangent or a finite event drop. This width series shows how the subsequent force trend can be adjusted; the event-loss and recovery balance in Figure 4 gives the complementary comparison before successive events.')
 plain(pp[58],pp[58].text.replace('The following comparison asks whether preserving that sequence and its transverse return also preserves later force levels.','The matched comparison in Figure 4 demonstrates why the selected sequence must also be checked against later force levels.'))
 plain(pp[22],pp[22].text.replace('The following sections therefore establish the component motion, force and stability needed to assess the proposed combined function.','The preceding force, motion and stability results define the component evidence needed to assess this proposed combined function.'))
 # Move the complete blocks, including native equation tables. Keep the reviewer-requested Section 2.
 body=d.element.body;nodes=list(body)
 anchors=[nodes.index(pp[i]._p) for i in [15,23,44,59,72]]
 b1=nodes[anchors[0]:anchors[1]];b2=nodes[anchors[1]:anchors[2]];b3=nodes[anchors[2]:anchors[3]];b4=nodes[anchors[3]:anchors[4]]
 # Explain the full condensed opening Hessian after the model has been introduced.
 b4.remove(pp[67]._p);b3.append(pp[67]._p)
 for node in nodes[anchors[0]:anchors[4]]:body.remove(node)
 for offset,node in enumerate(b4+b2+b3+b1):body.insert(anchors[0]+offset,node)
 renumber(d)
 pp[59].text='1. Force loss recovery and transverse return'
 pp[15].text='4. Proposed sequential actuation and readout'
 # Displayed equation content and inline equations are untouched.
 assert math0==collections.Counter(etree.tostring(x) for x in d.element.xpath('.//m:oMath'))
 assert len(d.tables)==10
 eqnums=[p.text for t in d.tables for c in t.rows[0].cells for p in c.paragraphs if re.fullmatch(r'\(\d+\)',p.text)]
 assert eqnums==['('+str(i)+')' for i in range(1,11)],eqnums
 d.save(ROOT/FILES[0]); print('Main saved; 101 native equations preserved; display numbers 1–10 in order',flush=True)
 s=Document(OLD/'Sequential_Snapping_SI_matched.docx');smath=collections.Counter(etree.tostring(x) for x in s.element.xpath('.//m:oMath'))
 renumber(s,True)
 for p in s.element.xpath('.//w:p'):
  replace_flat(p,'Figure 4i','Figure 4__MARKER__');replace_flat(p,'Figure 4j','Figure 4i');replace_flat(p,'Figure 4__MARKER__','Figure 4j')
  replace_flat(p,'in the order of the main text','grouped by their original figure families')
  replace_flat(p,'Main Text Sections 1 and 5','Main Text Sections 4 and 5')
 for p in s.paragraphs:
  if p.text.startswith('The five silicone specimens have a nominal core'):
   replace_flat(p._p,'the photographs in Figure 4h','the photographs of all five specimens in Figure 4h1–h5')
 assert smath==collections.Counter(etree.tostring(x) for x in s.element.xpath('.//m:oMath'))
 s.save(ROOT/FILES[1]);print('SI saved; main-section/equation references and Figure 4 observer references matched',flush=True)
 (ROOT/'_tmp/main_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
 (ROOT/'_tmp/structural_checks.json').write_text(json.dumps({'main_math_preserved':sum(math0.values()),'SI_math_preserved':sum(smath.values()),'main_display_order':eqnums,'section_order_old_to_new':{'4':1,'2':2,'3':3,'1':4,'5':5,'6':6},'equation_map':{**{str(i):i+1 for i in range(1,9)},'9':1,'10':10}},indent=2),encoding='utf-8')

CAPS={
'Figure3_a_h_physical_end_exchange':'Figure 3a–h. Physical end exchange. Panels a–d show RR–TrBc, RR–TcBr, RL–TrBc and RL–TcBr at U/D0 = 0, 0.11 and 0.30. TrBc has a rectangular top end and a crossbar bottom end; TcBr exchanges them. Both grips constrain rotation and transverse position. The reference outlines use the registered finite-element boundary coordinates. Panels e–h redraw the corresponding tracked lower- and upper-head histories from the saved numerical records: circles, solid lines and dashed lines indicate experiment, beam model and FEM. D0 is the initial tracked root span. The RR–TrBc transfer occurs at U/D0 = 0.114–0.118 experimentally and about 0.192 in the beam model. Photographs retain their source aspect ratios and are not new measurements.',
'Figure3_i_m_width_controls':'Figure 3i–m. Rectangular-neck design controls. Panels i,j show all 289 designs in each separately calibrated RR/RL family, with detectable opening defined by Ai ≥ 0.05 along paths followed to U = 24.2 mm. These are opening histories, not contact-state or instability labels. Panels k–m fix wT = 10 mm and vary wB = 2–10 mm, with H = 120 mm, W = 10 mm and the core and local laws fixed. Panel k plots normalized force σhat = (P/P0)(W/wB), using the common reference peak P0 from the 10/10-mm model; it is a nominal area-normalized reaction, not a local stress measurement. Panels l1,l2 redraw lower and upper mean-mouth translation against the same shortening U/H. The negative coordinate is a transverse displacement, not negative axial stiffness. Panel m fits σhat against U/H over U = 12–24.2 mm; its ordinate is the dimensionless OLS slope. The 5-mm case has a force range equal to 0.835% of its interval mean. Event links connect saved endpoints. This rectangular-neck sweep is distinct from the crossbar fixtures in a–h.',
'Figure4_a_g_force_motion_core':'Figure 4a–g. Spatial return does not determine the next pre-event force. Panels a–c compare matched RL models with wB = 8 mm and wT = 6.78125 mm (teal) or 8 mm (purple). Panel a shows complete reactions divided by each design’s force P2− before event 2; events 1,2,3 are lower release, the OC fold and upper release. D2 = P2− − P2+ is the event loss; C2 = P3− − P2+ is net recovery before the next event. Endpoint differences are shown by arrows and dotted level guides. Gold shading and its horizontal mean define one teal stage from event 2+ to event 3−; the stage mean is its area divided by the interval length. Panel b shows upper mean-mouth return in both designs; panel c gives later pre-event changes of +6.39% and −9.80%. Panels d–g use the separately registered stationary continuum: actual sections, P–U, P–E and xQ–U for the same lower-lip point Q. E includes contact energy and 1 N mm = 1 mJ. The refined first event compares equilibria at identical input; the second retains its narrow saved input bracket. The respective changes are ΔxQ = +1.933 and −1.091 mm, ΔP = −14.212 and −33.230 mN, and ΔE = −1.057 and −68.535 μJ. Endpoint connectors do not resolve dynamic landing. Main Section 1 introduces this comparison; Section 2 defines the model observables and stability tests.',
'Figure4_h_j_all_five_specimens':'Figure 4h–j. All five silicone specimens shown with their own evidence. Row suffixes 1–5 identify specimens, not repeated trials. h1–h5 are same-input photographs near Ujaw = 14.8 mm; i1–i5 are complete measured force records; j1–j5 show six verified positions of each registered ink marker. The observed opening sequences are S3; S4 → S5 → S1; S4 → S1; S3; and S2 → S1 → S5, respectively. Thus the resolved force-drop counts are 1,3,2,1,3. M1 is tracked for specimens 1 and 4, M2 for 2 and 3, and M3 for 5. Bars show manual tracking and registration sensitivity, not replicate confidence limits. Specimen 3 crosses its initial transverse position from −8.13 to +7.96 mm across the S1-opening interval; sparse frames do not resolve the rapid event. Specimen 5 has displacement-weighted means 0.6114, 0.3076 and 0.2095 N over 4.39022–5.78258, 6.21687–10.28244 and 10.70586–14.79372 mm, shown by gold windows and segments. Local force rises are retained. Crossing in specimen 3 and descending means in specimen 5 are separate observations. One specimen was tested per layout.'}
def build_fig_doc():
 d=Document();setup(d,True)
 for i,(name,caption) in enumerate(CAPS.items()):
  p=d.add_paragraph();p.paragraph_format.page_break_before=i>0;p.paragraph_format.space_after=Pt(3)
  r=p.add_run();r.add_picture(str(ROOT/'Figures'/(name+'.png')),width=Mm(252))
  dp=r._r.xpath('.//wp:docPr')[0];dp.set('descr',caption)
  p=d.add_paragraph(caption,'Caption');p.paragraph_format.keep_together=True;p.paragraph_format.line_spacing=1.0
  for r in p.runs:r.font.size=Pt(10)
 d.save(ROOT/FILES[2]);(ROOT/'Data/revised_captions.json').write_text(json.dumps(CAPS,indent=2,ensure_ascii=False),encoding='utf-8')
def build_reply():
 d=Document();setup(d);d.add_paragraph('Verified response to the November 19 review','Title')
 para(d,'The revision now begins its Results with the Figure 4 force-and-motion comparison. Figures 3 and 4 were redrawn from archived numerical records and registered experimental photographs, with all five silicone specimens shown in aligned rows. The points below distinguish work completed in this package from material inherited from the previous version. The existing reviewer response overstated several planned artwork changes; those statements are not carried forward as completed work.')
 heading(d,'Figure 4 as the organizing comparison')
 para(d,'Completed. The former Section 4 is now Results Section 1, headed “Force loss recovery and transverse return”. It introduces the matched RL paths and all five experimental layouts before the model derivation. Section 2 retains the requested heading and its physical opening-versus-return example. Section 3 explains the end geometry controls; the proposed application is moved to Section 4. The abstract and Introduction follow this order. The former Equation (9) becomes Equation (1), the former (1)–(8) become (2)–(9), and (10) is retained. Main/SI references were updated with the native equations preserved.')
 heading(d,'Point 1 Figure 1 and joint readout')
 para(d,'The panel-by-panel explanation is retained in the revised Section 4: imposed shortening U, axial reaction P, tracked transverse position, successive schematic configurations, stage-average force and a fixed displacement threshold. The initial and final OFF readings are different configurations. A joint force/position readout would distinguish them only if the additional measured channels separate them under the same operating conditions. Different stage means alone are insufficient. The robotic fingertip remains a proposed application.')
 para(d,'Artwork status: Figure 1 is inherited from the November 19 package. This revision does not claim that a two-row readout strip was newly drawn or experimentally validated. The earlier response’s unconditional joint-readout statement and its claim of a completed new strip should not be used.')
 heading(d,'Point 2 Physical result and Figure 2 references')
 para(d,'The requested Section 2 heading is retained. Its first paragraph reports upper release at U = 11.904 mm with lower mean-mouth return of 3.356 mm and an increase of 0.193 in excess aperture, linked to Figure 2b,c and Figure S3c,e under the November 19 panel map. Equation (2), previously Equation (1), defines translation and aperture. The common source event and two distinct observables are retained. Figure 2’s artwork is inherited; this package does not claim a new high-resolution export of that figure.')
 heading(d,'Point 3 Force loss recovery and stage means',True)
 para(d,'Completed for Figure 4. Panel a now places D2 and C2 on the force–shortening histories, with endpoint guides. It also shades one declared stage and shows its displacement-weighted mean. Panel c reads P2−, P2+ and P3− using the same vocabulary. The models retain the same event sequence and upper-mouth return, while later pre-event force differs by +6.39% and −9.80% relative to each preceding pre-event force. The five-width model series remains in Figure S11; the two endpoints supply the main controlled contrast.')
 para(d,'All five experimental layouts now have their own photograph, complete force record and marker history in Figure 4h–j. The resolved drop counts are 1,3,2,1,3. Specimen 3 supplies the reference crossing in panel j3, alongside its force record i3. Specimen 5 supplies the three means in i5. The means were recomputed by trapezoidal integration of the saved unfiltered force records over the declared windows. No rapid marker trajectory or combined device performance is inferred.')
 heading(d,'Additional correction End geometry panels')
 para(d,'Figure 3e–h was redrawn from the registered numerical histories. The complete 578-point opening classification and nine-width sweep are retained. The old force-versus-transverse-displacement projection is replaced by two displacement-versus-shortening panels l1,l2 using the same horizontal axis as force panel k. Panel m is explicitly an OLS slope over U = 12–24.2 mm. The figure and text state that wT = 10 mm is held, wB varies, and the rectangular-neck family differs from the physical crossbar end-exchange specimens. This removes the visual ambiguity between transverse reversal and axial softening.')
 heading(d,'Point 4 Direct geometry and conclusion language')
 para(d,'The plain geometry terminology, physical RL definition and requested design conclusion are retained. The application is now read after the force-and-motion evidence, and its untested joint-readout condition is kept adjacent to the proposal. Quantitative claims remain attached to their model family or specimen number.')
 heading(d,'Point 5 SI references and formatting')
 para(d,'The matched SI updates the moved main sections, the ten main equation references and the revised Figure 4 force/marker labels. It preserves all 709 native SI math objects and existing figures/tables. The XML preservation and reference updates have been checked. Native Word PDF export timed out, so the new main/SI pagination remains unverified; this response does not claim that the compiled SI has been reviewed from start to finish. This is not a fresh redraw of every SI figure. Figure 2’s low-resolution source, global consistency of the remaining inherited artwork, and the unassembled Movies S1, S2 and S4 remain open submission tasks. No claim that all reviewer items have been closed is made.')
 heading(d,'Delivered and inherited material')
 para(d,'Delivered here: revised main text; SI with matched references; four newly drawn Figure 3/4 plates in PNG, SVG and PDF; figure captions; a Chinese reading guide; copied plotting inputs and SHA-256 source records. Inherited outside this focused package: Figures 1,2,5,6 and the existing SI artwork. Saved equilibrium paths and experiments are replotted, not newly simulated or repeated. The redrawing code and panel registry identify what was used.')
 d.save(ROOT/FILES[3])
def build_guide():
 d=Document();setup(d);d.add_paragraph('Figure 3 与 Figure 4 读图及修订核对','Title')
 para(d,'这次先纠正三个具体问题：上一版主要裁旧图和换 panel 顺序，不能称为重画；Figure 4 的照片只放了 2、3、5 号，虽然五组曲线仍在，但证据无法按样品一一读取；Figure 3 右侧把力—压缩、力—横移投影和末段斜率混放，读者容易把横向回程误认为轴向负刚度。')
 heading(d,'Figure 4 为什么是主线')
 para(d,'现在 Results 第 1 节直接讲 Figure 4。两种 RL 模型都经历下缝释放、OC 分支折叠、上缝释放，而且上嘴口都回程；但后一事件前的力，相对于前一事件前的力，一种升高 6.39%，另一种降低 9.80%。这说明开口顺序和空间回程不能单独决定下一阶段承载水平。模型机制放在第 2 节，边界影响放在第 3 节，应用设想移到第 4 节。')
 para(d,'a 图沿真实压缩轴看 P。事件 2 前后的差是 D₂，事件 2 后到事件 3 前的净变化是 C₂，所以后一事件前的力变化是 C₂−D₂。金色阴影和水平线另示一个区间的平均力。b 图确认两种模型都回程；c 图把三个端点排到同一基准上，直接读出 +6.39% 和 −9.80%。阶段均值和事件前力不是同一个指标。')
 heading(d,'五个实验样品怎样逐行读')
 para(d,'续图每行对应一个样品，左列 h 是约 14.8 mm 行程处的照片，中列 i 是该样品完整力曲线，右列 j 是该样品同一墨点的六个核验位置。1、4 号已补回，五组没有按结果好坏筛除。所有原始曲线保留局部回升，不做平滑。')
 for t in ['1 号：S3 开口，1 次力降；跟踪 M1。','2 号：S4 → S5 → S1，3 次力降；跟踪 M2。','3 号：S4 → S1，2 次力降；M2 从 −8.13 到 +7.96 mm，支持跨过初始横向位置。','4 号：S3 开口，1 次力降；跟踪 M1。','5 号：S2 → S1 → S5，3 次力降；M3 记录与力曲线同列对应，三个阶段平均力为 0.6114、0.3076、0.2095 N。']:para(d,t)
 para(d,'3 号证明位置跨越，5 号证明平均承载力递减。它们是两件试样的独立观察，不能拼接成同一个器件已同时实现两种功能；六个位置也不能恢复快速跳变中的完整轨迹。')
 heading(d,'Asymmetric boundary 右侧三组图',True)
 para(d,'这里的 asymmetry 是上下端部几何不一样；夹持约束没有因此变成“一端铰、一端固”。还必须区分两项研究：左侧 a–h 是矩形端和横梁端交换位置的实体试件；右侧 i–m 是单独的矩形颈部模型参数扫描。两者都研究端部影响，但不是一组逐几何匹配的实验验证。')
 para(d,'i、j 是参数图。横轴是下颈宽 wB/W，纵轴是上颈宽 wT/W，每格是一条计算加载路径的开口检测序列。颜色告诉你仅下缝打开、向上转移、两缝累积等情况；它不直接代表力大小，也不自动证明接触重新闭合或发生失稳。')
 para(d,'k 是力随压缩的全过程。此处固定上颈宽 10 mm，下颈宽扫 2–10 mm；橙、青、紫对应 5、8、10 mm，其余宽度用灰色。横轴 U/H 才是加载进程。纵轴是按共同参考力和下颈面积归一化的反力，不能把曲线高低直接读作原始力大小或局部最大应力。')
 para(d,'l1、l2 是同一批样例的下、上嘴口位移，现在也以 U/H 为横轴。沿同一个 U/H 对照 k，才能读出某次力降伴随哪个嘴口往哪个方向运动。x2/H 变负表示上嘴口越过初始位置；这与 dP/dU 的正负是两个不同问题。旧 l 图的横轴是嘴口横移，向左走并不等于负轴向刚度，这正是原图难读的关键。')
 para(d,'m 是从 k 图灰色区间提取的一个统计量：在 U=12–24.2 mm 内拟合归一化力对 U/H 的斜率。正值表示该区间总体上升，负值表示总体下降。2–4 mm 为正，5 mm 的范围/均值约 0.835%，6–10 mm 为负。它不是某一瞬间的切线，也不是跳变时的力降幅度。')
 heading(d,'这次完成与仍需补做')
 para(d,'这次实际重画 Figure 3 和 Figure 4，改了正文顺序、图注及对应 SI 引用，保留绘图代码、源数据副本和数值核对。旧版文件保留在上级目录。Figures 1、2、5、6 及其余 SI 图件未在本次重新绘制；审稿回复明确列出这些边界，不再把计划或文字修订当成已完成的图件修改。Figure 2 的分辨率和 Movies S1、S2、S4 仍是提交前待办。')
 d.save(ROOT/FILES[4])
def evidence_audit():
 src=json.loads((ROOT/'Data/source_manifest.json').read_text(encoding='utf-8'))
 evid=[]
 for i,r in enumerate(src,1):evid.append({'id':'E'+str(i),'path':r['copy'],'sha256':r['sha256'],'role':'experiment' if 'Sample' in r['copy'] or 'marker' in r['copy'] else 'numerical-verification'})
 def ids(s):return [e['id'] for e in evid if s in e['path']]
 claims=[{'id':'C1','text':'All five experimental specimens are shown with photographs, full force records and six marker observations.','status':'supported','evidence_ids':ids('Sample')+ids('marker')},
 {'id':'C2','text':'Matched RL paths preserve return while later pre-event force changes by +6.39% or -9.80%.','status':'supported','evidence_ids':ids('recovery_complete')},
 {'id':'C3','text':'The common final interval contains rising, nearly flat and falling fitted force trends as lower-neck width changes.','status':'supported','evidence_ids':ids('Normalized_Metrics')},
 {'id':'C4','text':'An integrated fingertip or combined force-position sensor has not been demonstrated.','status':'untested','evidence_ids':[]}]
 figs=[{'id':'F3','caption':CAPS['Figure3_i_m_width_controls'],'evidence_ids':ids('Normalized')+ids('state_words')},{'id':'F4','caption':CAPS['Figure4_h_j_all_five_specimens'],'evidence_ids':ids('Sample')+ids('marker')+ids('recovery_complete')}]
 mp={'claims':claims,'evidence':evid,'figures':figs,'required_assets':['C1','C2','C3','C4','F3','F4']}
 (ROOT/'manuscript-map.json').write_text(json.dumps(mp,ensure_ascii=False,indent=2),encoding='utf-8')
 draft='\n\n'.join('[claim:'+x['id']+'] '+x['text'] for x in claims)+'\n\n'+ '\n\n'.join('[figure:'+x['id']+'] '+x['caption'] for x in figs)
 (ROOT/'_tmp/audit_draft.md').write_text(draft,encoding='utf-8')
 audit=Path('F:/codex-home%/skills/research-writing/scripts/audit_manuscript.py')
 p=subprocess.run([sys.executable,'-I',str(audit),str(ROOT/'manuscript-map.json'),str(ROOT/'_tmp/audit_draft.md'),'--out',str(ROOT/'_tmp/writing_audit.json')],capture_output=True,text=True,encoding='utf-8',errors='replace')
 (ROOT/'_tmp/writing_audit.log').write_text(p.stdout+p.stderr,encoding='utf-8');print(p.stdout,flush=True)
def render():
 # First try the required packaged renderer; preserve diagnostics before the Windows fallback.
 target=ROOT/FILES[4];out=ROOT/'_tmp/render_guide';out.mkdir(exist_ok=True)
 log=ROOT/'_tmp/packaged_render.log'
 if not log.exists():
  cmd=[sys.executable,'-I',str(SKILL/'render_docx.py'),str(target),'--output_dir',str(out),'--emit_pdf','--dpi','100']
  try:p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=55);txt=p.stdout+p.stderr
  except subprocess.TimeoutExpired as e:txt='Packaged renderer timeout: '+str(e)
  log.write_text(txt,encoding='utf-8');print('Packaged renderer diagnostics:',txt[-1400:],flush=True)
 # Reuse the existing responsive Word application; close only this task's documents.
 ps="""$ErrorActionPreference='Stop'
$root=__ROOT__
$names=__NAMES__
$progress=Join-Path $root '_tmp\\word_export_progress.log'
function Log($s) { Add-Content -LiteralPath $progress -Value ((Get-Date -Format o)+' '+$s) -Encoding UTF8 }
Log 'Connecting to existing Word instance'
$word=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
Log ('Connected; existing documents: '+$word.Documents.Count)
$oldAlerts=$word.DisplayAlerts
$word.DisplayAlerts=0
try {
 foreach($name in $names) {
  Log ('Opening '+$name)
  $doc=$word.Documents.Open((Join-Path $root $name),$false,$true,$false)
  Log ('Exporting '+$name)
  try { $doc.ExportAsFixedFormat((Join-Path $root ('_tmp\\'+[IO.Path]::GetFileNameWithoutExtension($name)+'.pdf')),17); Log ('Exported '+$name) }
  finally { $doc.Close(0) }
 }
} finally { $word.DisplayAlerts=$oldAlerts;[Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)|Out-Null }
""".replace('__ROOT__',"'"+str(ROOT).replace("'","''")+"'").replace('__NAMES__','@('+','.join("'"+x+"'" for x in FILES)+')')
 pspath=ROOT/'Code/export_word.ps1';pspath.write_text(ps,encoding='utf-8-sig')
 p=subprocess.run(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(pspath)],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x08000000,timeout=150)
 (ROOT/'_tmp/word_export.log').write_text(p.stdout+p.stderr,encoding='utf-8')
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 import pypdfium2 as pdfium
 from PIL import Image,ImageDraw,ImageFont
 index={}
 for name in FILES:
  stem=Path(name).stem;pdf=pdfium.PdfDocument(ROOT/'_tmp'/(stem+'.pdf'));folder=ROOT/'_tmp'/('render_'+stem);folder.mkdir(exist_ok=True)
  pages=[];ims=[]
  for i in range(len(pdf)):
   pg=pdf[i];tp=pg.get_textpage();txt=tp.get_text_range();im=pg.render(scale=110/72).to_pil().convert('RGB');im.save(folder/f'page-{i+1}.png')
   pages.append({'page':i+1,'text':txt,'image_sha256':hashlib.sha256(im.tobytes()).hexdigest()});ims.append(im);tp.close();pg.close()
  pdf.close()
  # Full-size contact sheets for visual QA, four portrait pages or two figure pages per sheet.
  per=2 if name==FILES[2] else 4
  for k in range(0,len(ims),per):
   batch=ims[k:k+per];w=max(a.width for a in batch);h=max(a.height for a in batch);sheet=Image.new('RGB',(w*2+30,(h+26)*((len(batch)+1)//2)+16),'#dddddd');draw=ImageDraw.Draw(sheet)
   for j,im in enumerate(batch):
    x=10+(j%2)*(w+10);y=26+(j//2)*(h+26);sheet.paste(im,(x,y));draw.text((x,y-21),f'{stem}  {k+j+1}',fill='black',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14))
   sheet.save(folder/f'sheet-{k//per+1}.png')
  index[stem]={'pages':len(pages),'page_data':pages,'sheets':(len(ims)+per-1)//per};print('RENDERED',stem,len(pages),'pages',flush=True)
 (ROOT/'_tmp/render_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 if '--finish-direct' in sys.argv:
  build_reply();evidence_audit()
  s=Document(ROOT/FILES[1])
  for p in s.element.xpath('.//w:p'):replace_flat(p,'Main Text Sections 1 and 5','Main Text Sections 4 and 5')
  s.save(ROOT/FILES[1])
  import runpy
  runpy.run_path(str(ROOT/'Code/direct_pdf_delivery.py'),run_name='__main__')
  return
 if '--saveas-render' in sys.argv:
  ps="""$ErrorActionPreference='Stop'
$root=__ROOT__
$word=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
$progress=Join-Path $root '_tmp\\saveas_progress.log'
function Log($s) { Add-Content -LiteralPath $progress -Value ((Get-Date -Format o)+' '+$s) -Encoding UTF8 }
Log 'Connected existing Word'
$names=__NAMES__
foreach($name in $names) {
 $path=Join-Path $root $name
 $doc=$null
 foreach($d in $word.Documents) {if($d.FullName -eq $path){$doc=$d;break}}
 if($null -eq $doc) {Log ('Opening '+$name);$doc=$word.Documents.Open($path,$false,$true,$false)}
 try {
  Log ('SaveAs2 '+$name)
  $doc.SaveAs2((Join-Path $root ('_tmp\\'+[IO.Path]::GetFileNameWithoutExtension($name)+'.pdf')),17)
  Log ('Exported '+$name)
 } finally {$doc.Close(0)}
}
[Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)|Out-Null
""".replace('__ROOT__',"'"+str(ROOT).replace("'","''")+"'").replace('__NAMES__','@('+','.join("'"+x+"'" for x in list(reversed(FILES)))+')')
  pspath=ROOT/'Code/saveas_render.ps1';pspath.write_text(ps,encoding='utf-8-sig')
  with (ROOT/'_tmp/saveas_export.log').open('w',encoding='utf-8') as out:
   p=subprocess.Popen(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(pspath)],stdout=out,stderr=out,creationflags=0x08000000)
   try:p.wait(timeout=55)
   except subprocess.TimeoutExpired:p.kill();print('SaveAs2 timeout; source files preserved',flush=True);return
  print('SaveAs2 result',p.returncode,flush=True);return
 if '--recover-export' in sys.argv:
  # Exact creation times and command fragments prevent killing a reused PID or user's Word.
  cmd="""$owned=@(@(15432,1795309546138,'/Automation -Embedding'),@(15768,1795309545602,'export_word.ps1'),@(12840,1795309541620,'finish_revision.py --docs-only'))
foreach($entry in $owned) {
 $p=Get-CimInstance Win32_Process -Filter ('ProcessId = '+$entry[0])
 if($p) {
  $epoch=([DateTimeOffset]$p.CreationDate).ToUnixTimeMilliseconds()
  if([Math]::Abs($epoch-$entry[1]) -lt 3 -and $p.CommandLine.Contains($entry[2])) {Stop-Process -Id $p.ProcessId -Force;Write-Output ('Stopped task-owned '+$p.ProcessId)}
  else {throw 'Process identity mismatch; left running'}
 }
}"""
  p=subprocess.run(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',cmd],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x08000000,timeout=30)
  print(p.stdout,p.stderr,flush=True)
  if p.returncode:raise RuntimeError('Owned process cleanup failed')
  sys.argv.append('--render-only')
 if '--diagnose' in sys.argv:
  cmd="Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'WINWORD.EXE' -or ($_.Name -match 'python|powershell' -and $_.CommandLine -like '*Revision_2026-11-22*') } | Select-Object ProcessId,ParentProcessId,CreationDate,Name,CommandLine | ConvertTo-Json -Depth 3"
  p=subprocess.run(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',cmd],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x08000000)
  print(p.stdout,p.stderr);return
 if '--render-only' not in sys.argv:
  # Redraw repaired labels with bundled numeric packages and the existing task plot library.
  if '--docs-only' not in sys.argv:
   p=subprocess.run([sys.executable,'-I','-c',"import sys,runpy;sys.path.append(r'F:\\CodexOutputs\\日常小问题\\Submission_Figures_20261117\\_tmp\\python_packages');runpy.run_path("+repr(str(ROOT/'Code/redraw_figures.py'))+",run_name='__main__')"],cwd=ROOT,check=True)
  # Required artifact marker, once per task, immediately before document authoring.
  marker=ROOT/'_tmp/artifact_started.json'
  if not marker.exists():
   subprocess.run([str(RUNTIME/'node/bin/node.exe'),str(SKILL/'container_tools/mark_artifact_operation_started.mjs'),'--operation-kind','edit','--expected-output-count','5','--output-format','docx'],check=True,cwd=ROOT)
   marker.write_text('{"kind":"edit","count":5}',encoding='utf-8')
  build_main_si();build_fig_doc();build_reply();build_guide();evidence_audit()
 render()
if __name__=='__main__':main()
