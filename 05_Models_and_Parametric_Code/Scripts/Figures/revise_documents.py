from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from copy import deepcopy
import json,re,hashlib,zipfile,difflib,shutil
from lxml import etree as ET
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from quality_fixes import main_fixes,si_fixes
ROOT=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
SRC=Path('F:/CodexOutputs/Sequential_Snapping_full_revision_2026-11-19/Revision_2026-11-22')
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
change=[]
def txt(e):return ''.join(e.xpath('.//w:t/text()|.//m:t/text()',namespaces=ns)) if isinstance(e,ET._Element) and not hasattr(e,'xml') else ''.join(e.itertext())
def textof(e):return ''.join(n.text or '' for n in e.iter() if n.tag in [qn('w:t'),qn('m:t')])
def setp(doc,e,text,why=None):
 old=textof(e);p=Paragraph(e,doc._body);p.clear();run=p.add_run(text)
 if why:doc.add_comment(run,text=why,author='Revision rationale',initials='DZ')
 change.append({'old':old,'new':text,'why':why or ''});return p
def swaprefs(text):
 text=re.sub(r'\b(Figures?|main Figure|Fig\.) ([56])(?=[a-z\s.,;–\-)]|$)',lambda m:m[1]+' '+{'5':'6','6':'5'}[m[2]],text)
 text=re.sub(r'\b(Sections?|Main Text Section) ([1456])(?=[\s.,;–\-)]|$)',lambda m:m[1]+' '+{'1':'4','4':'1','5':'6','6':'5'}[m[2]],text)
 eqmap={1:9,2:1,3:2,4:3,5:4,6:5,7:6,8:7,9:8,10:10}
 text=re.sub(r'\b(Equations?)\s+((?:\((?:10|[1-9])\)|(?:10|[1-9]))(?:\s*(?:[–,]|and)\s*(?:\((?:10|[1-9])\)|(?:10|[1-9])))*)',lambda m:m[1]+' '+re.sub(r'\(?(10|[1-9])\)?',lambda n:'('+str(eqmap[int(n[1])])+')',m[2]),text)
 return text
def apply_nodes(doc,fn):
 # Replace across formatting runs while retaining native OMML and styles.
 for p in doc.element.body.iter(qn('w:p')):
  nodes=list(p.iter(qn('w:t')))
  old=''.join(n.text or '' for n in nodes);new=fn(old)
  if old==new:continue
  spans=[];cursor=0
  for n in nodes:
   end=cursor+len(n.text or '');spans.append((n,cursor,end));cursor=end
  for tag,i,j,a,b in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
   if tag=='equal':continue
   if i==j:
    node,lo,hi=next((v for v in spans if v[1]<=i<v[2]),spans[-1]);k=i-lo;node.text=(node.text or '')[:k]+new[a:b]+(node.text or '')[k:]
   else:
    hits=[v for v in spans if v[1]<j and v[2]>i]
    for z,(node,lo,hi) in enumerate(hits):
     s=node.text or '';node.text=s[:max(0,i-lo)]+(new[a:b] if z==0 else '')+s[min(len(s),j-lo):]

d=Document(SRC/'Sequential_Snapping_Main_Figure4_core.docx');body=d.element.body;el=list(body)
source_snapshot=[textof(e) for e in el]
apply_nodes(d,swaprefs)
for table in d.tables:
 for p in table.columns[-1].cells[0].paragraphs:
  m=re.fullmatch(r'\((\d+)\)',p.text.strip())
  if m:p.text='('+str({1:9,2:1,3:2,4:3,5:4,6:5,7:6,8:7,9:8,10:10}[int(m[1])])+')';p.alignment=WD_ALIGN_PARAGRAPH.RIGHT

repl={
0:('Sequential opening transverse return and force evolution in slit beams','标题直接对应物理结果；不把尚未由 FEM 复现的力峰排序包装成统一验证结论。'),
6:('One imposed shortening can produce several opening events, transverse motions and load-bearing stages in a slit beam. These outputs are related through shared bending but require separate measurements. In a selected two-slit RL model, upper-slit release returns the lower mean mouth by 3.356 mm while its aperture increases. Changing only the upper-neck width preserves the model release–fold–release sequence and upper-mouth return, yet the later pre-event force rises by 6.39% in one geometry and falls by 9.80% in another. Continuum checks retain upper opening and return but do not reproduce the rising-force prediction for the narrower neck. The contact-constrained beam model explains opening through the moment holding each slit closed and the energy curvature of newly permitted motion. End geometry changes whether opening is retained, transferred or accumulated; five-slit position controls set the first release and finite intermediate stages. Separate silicone specimens show a tracked marker crossing its initial transverse position during an interval containing a force drop and three decreasing stage-average forces. Equivalent assembly placements form six symmetry classes under equivalent boundaries. These results connect opening sequence, spatial return and carried load while distinguishing calibrated models, continuum checks and one specimen per experimental layout.','摘要保留 Figure 4 的中心比较，但把新 FEM 的反例写在同一处，避免仅报告支持部分。'),
13:('The Results follow the physical questions in Figures 1–6. Figure 1 defines a proposed actuation and readout function. Figure 2 establishes how a mouth can move backward while its slit opens further, then introduces the geometry, contact and stability tests. Figure 3 links end geometry to opening sequence and compares representative model and continuum responses using the same mouth observers. Figure 4 separates instantaneous force loss, inter-event recovery and stage-average force, including the continuum discrepancy in the force-ordering example. Figure 5 extends the contact-moment interpretation to actual slit positions and orientations, and Figure 6 identifies equivalent assemblies. Effective parameters remain fixed within each calibrated model family.','总路线改为 1功能→2回程→3几何/接触机制→4力→5多缝位置→6组装；每段只承担一个研究问题。'),
15:('4. Force loss recovery and transverse return',None),
16:('A preserved opening sequence and transverse return do not determine the ordering of the next pre-event force. Figure 4a,b compares two RL beam-model paths with the same lower release, lower-open/upper-closed branch fold and upper release. RL denotes a right-facing lower slit and a left-facing upper slit. The force and upper mean-mouth displacement are plotted against the same imposed shortening. The full sections immediately below them show the states before and after upper release for each neck width (Figure 4c,d). This comparison separates the spatial sequence from the load carried through it.','Figure 4 先给控制量与同轴输出，随后紧接对应截面；不是先讲力恒等式再让读者猜对象。'),
20:('With wB = 8 mm fixed, the wT = 6.78125-mm and 8-mm RL models preserve the itinerary and upper-mouth return. The force P3− immediately before upper release is 6.39% above P2− immediately before the preceding OC fold for the narrower neck, but 9.80% below it for equal necks. Each percentage uses that design’s own P2−. The associated upper releases occur at U = 23.69791 and 11.903875 mm, and the same-input sections in Figure 4c,d make the return visible. The net-recovery-to-loss ratios are C2/D2 = 1.811 and −0.030.','给出事件身份、各自分母和对应构形，避免把 pre-event value 写成所有峰值或阶段均值。'),
22:('The continuum comparison tests the strongest part of this model claim directly (Figure 4e–h). At both neck widths, FEM develops upper opening and upper-mouth return, using the same fixed mouth-pair definition as the reduced model. The narrow-neck calculation, however, does not reproduce the positive later-force change. The force at the last positive-contact frame before upper release is 10.45% below the corresponding lower-release value for 12-s loading and 10.48% below it for 24-s loading. These dynamic pre-release frame values differ from the model’s fold-to-upper-release comparison and should not be read as the same endpoint statistic.','必须与模型预测相邻报告 FEM 不一致；不把 lower release 的 FEM force 直接冒充 ROM fold 的 force。'),
23:('Doubling the loading duration leaves this discrepancy essentially unchanged. Upper contact release is bracketed at 21.47649–21.52073 mm for 12-s loading and 21.47631–21.49848 mm for 24-s loading, earlier than the model event. Dynamic energy peaks remain appreciable, and only one mesh is available (Section S17 and Figure S20). RL 8/8 contributed to parameter identification. The continuum evidence supports the qualitative opening and return at these geometries; the model’s rising-force prediction remains unconfirmed. The earlier stationary-continuum energy comparison, with its independently defined point Q and refined equal-input event, is retained in Section S12.1 and Figure S9.','速率检查不能升级为网格收敛；原 stationary continuum Q/能量证据完整保留在 SI，避免不同 observer 混用。'),
24:('The experiments address separate observable claims. Figure 4i,j gives the force and tracked-marker records of specimen 3; Figure 4k,l identifies specimens 3 and 5 photographically, and Figure 4m gives specimen 5’s force record and stage means. The complete five-specimen cohort remains in Figure S12 and Figure S21. Specimens 1 and 4 show one resolved drop, specimen 2 three, specimen 3 two and specimen 5 three. The highlighted specimens therefore identify the evidence for each claim without standing in for the entire cohort.','将 specimen 号码保留在每个 claim 旁；主图聚焦两个互补事实，全 cohort 留 SI。'),
25:('In specimen 3, ink marker M2 near S2 moves from −8.13 mm at jaw travel 11.69 mm to +7.96 mm at 14.69 mm, across the S1-opening and force-drop interval (Figure 4i,j). The observations establish crossing of the initial transverse position. Six positions per specimen do not resolve the rapid motion or place the entire 16.09-mm displacement change within the force drop. The ink marker is distinct from the model mean mouth and the stationary-continuum point Q.','横向跨零是观测事实；稀疏点不证明瞬态整段轨迹。'),
26:('For specimen 5, Figure 4m defines the stage-average force on the complete measured record. Shaded bands identify the integration windows and colored horizontal segments give displacement-weighted means: 0.6114, 0.3076 and 0.2095 N over 4.39022–5.78258, 6.21687–10.28244 and 10.70586–14.79372 mm jaw travel, respectively (Section S12.4). These stages follow S2, S1 and S5 opening. The first-to-last mean decreases by 65.7%, while local force rises remain within the stages. Event-adjacent experimental force levels use five-sample medians and do not resolve an instantaneous timescale.',None),
28:('Figure 4 therefore supplies three checks: resolve an event-associated force loss, measure the net force recovered before the next event, and integrate the force over each declared operating stage. The two reduced-model geometries show why return alone is insufficient to infer later force. Their continuum comparison identifies a remaining quantitative model limitation. The experiments demonstrate marker reference crossing and decreasing stage means in separate specimens; combining both functions on one design remains the device-level test.','按Ju区分D、C、平均力，并将模型限制和实验支持范围收回同一结论。'),
30:('A slit can continue opening while its mouth moves backward. In the selected RL model path, release of the upper slit at U = 11.904 mm is associated with a 3.356-mm decrease in lower mean-mouth displacement and a 0.193 increase in dimensionless excess aperture (Figure 2a,b). The event sections directly below the histories and the lower-lip enlargement show what moves (Figure 2c,d). Transverse displacement measures translation of the same two mouth points; aperture measures their relative separation. Contact and stability are introduced after this physical result.','Section 2 恢复标题并按Ju用关键RL结果开篇；a,b曲线→c,d构形。'),
31:('Beam geometry and slit orientations. The two-slit models have a 110-mm core connected to the grips by terminal necks, each 5 mm long (Figure 2e). Both grips constrain rotation and transverse translation; the upper grip imposes shortening U. The reference neck widths are wT = wB = 8 mm. Slits are numbered upward, with σi = +1 for a right-facing mouth and −1 for a left-facing mouth. RL means a right-facing lower slit and a left-facing upper slit. These letters describe the reference mouth side, not the direction of motion. Figure 3 varies the physical end geometry while retaining each family’s local laws.',None),
32:('The mouth points Ri±, root points Si± and carrier attachments Ci± have distinct roles. Figure 2f defines the mouth separation gi, its reference value gi0 and slit depth di. The complete root, mouth, attachment and rotation definitions are retained in Section S1 and Figure S2. The two measured model outputs are',None),
34:('Here xi is mean-mouth transverse displacement and Ai is excess aperture; ai0 in Equation (1) denotes the same reference mouth separation gi0. They measure translation and opening, respectively. At the late RL event, decomposing the mouth position into the mean root position and the lip vector gives a −3.1105-mm root contribution and a −0.2456-mm contribution relative to the roots, adding exactly to −3.3561 mm (Figure 2d; Equations S58–S60). Thus 92.7% of the net return comes from motion of the shared supporting geometry. This is a kinematic decomposition, not an energy partition or evidence of independent instability at the already-open lower slit.','新增可复核的mechanism项：完整运动分解；“passive随动”不等于没有snap，不能当能量分配。'),
37:('Here φCi± are the rotations of the adjacent carrier sections; the absolute and relative angle diagrams are given in Section S1. A rigid rotation changes χ and φ equally and leaves the slit opening and lip-to-carrier rotations unchanged. Closing the reference slit defines the contact angle ϑic. Because the reference cut has a finite gap, ϑic < 0 and angular clearance θi = ϑi − ϑic = 0 denotes touching, rather than the unloaded reference. Figure 2f distinguishes this contact angle from the aperture observable.',None),
52:('The recovered branch diagrams in Figure S2 are consistent with an imperfect-pitchfork interpretation. Slits break the intact column’s reflection symmetry; a recovered family connects to the small-input state with a mouth-ward bias, while fold-bounded branches occur on the opposite side. Bending toward the mouths unloads contacts and permits an opening cascade; bending away loads them and preserves stable closed–closed states at larger shortening. A depth-continuation check from the welded limit is proposed in Section S9. The present interpretation rests on recovered branch topology.',None),
53:('At U = 20 mm the finite search recovers 27 equilibria for RR and 31 for RL; ten and five are contact-admissible, and three and one are stable, respectively (Figure S2). The search does not establish completeness. Stable CC, OC and CO states coexist in RR, and the selected path occupies OC; the selected RL path occupies OO. L2 has positive energy curvature but requires a tensile upper-contact moment p2 < 0. Figure 2h uses this counterexample to separate admissibility from stability.','修正旧主图2图注错位；完整branches/U20图留S2，主图h只承担独立判据。'),
54:('Release and an open-branch fold are distinct events. The selected histories in Figure 2a,b and common-metric curvature comparison in Figure 2g are resolved locally in Figure S3. RR lower release at U = 2.475 mm has positive opening stiffness and opens continuously. RL lower release at 2.985 mm admits negative opening stiffness; the lower-open branch then reaches an interior fold at 3.015 mm without changing its contact chart. These events are separated by 0.030 mm of shortening.',None),
55:('At the late RL event, the upper contact moment reaches zero while the old-contact tangent remains positive. Release admits a negative-curvature opening direction and continuation selects a stable finite candidate at the same input. The sections in Figure 2c,d show the lower slit opening further while its mean mouth returns. Negative curvature establishes local energetic instability under the admitted constraints; the finite endpoint pair supplies the separate displacement evidence. These endpoints do not resolve the transient or a unique dynamic landing. The single-slit truss already separates admissibility from an open-state fold [11]; here the tests apply to several interacting contacts [28].',None),
59:('Figure 3a–d compares the lower- and upper-head trajectories of printed RR–TrBc, RR–TcBr, RL–TrBc and RL–TcBr specimens. The corresponding configurations are placed directly below each history in Figure 3e–h. TrBc places a rectangular end above and a crossbar below; TcBr exchanges those sections. Both ends constrain rotation and transverse translation. Head displacements hi and shortening U are normalized by the initial tracked root span D0. These head observables are kept distinct from the mean-mouth coordinates of the rectangular-neck models.','调整a–h映射：每个case先曲线后同case照片，读者无需跨页找对象。'),
60:('The lower slit opens first in all four specimens. RR–TrBc transfers visible opening upwards: the upper head advances by about 0.240D0 and the lower returns by about 0.099D0 (Figure 3a,e). RR–TcBr retains lower-only opening (Figure 3b,f). RL–TrBc remains lower-only, while RL–TcBr accumulates opening at both sites (Figure 3c,d,g,h). Model and FEM recover these contrasting outcomes. Transfer in RR–TrBc occurs at U/D0 ≈ 0.114–0.118 experimentally and near 0.192 in the model, and the RL–TcBr upper displacement is underestimated. Outcome agreement therefore does not establish quantitative transition timing.',None),
70:('The representative width checks in Figure 3l–o use the same fixed mouth-pair definitions in the reduced model and continuum FEM: RR with wT/wB = 2/8 mm and RL with 4/8 mm. Each row compares translation and aperture against the same shortening and places model and native FEM sections underneath. The RR case transfers detectable opening upwards; the RL case retains lower-only opening. Force records, all four computed widths and the common-input point comparisons are retained in Section S17 and Figure S19. No local parameters are refitted for these overlays.','新l–o补强实际ROM/FEM同observable对照，并让每条曲线下有对应截面。'),
71:('A separate lower-neck series fixes wT = 10 mm and varies wB from 2 to 10 mm (Figure S8). Over U = 12–24.2 mm, the 2–4-mm designs have positive fitted force slopes, the 5-mm design has a force range equal to 0.835% of its interval mean, and the 6–10-mm designs have negative fitted slopes. These are interval statistics, distinct from instantaneous tangents and finite force drops. The complete force–motion histories and fits are retained in SI because Figure 4 provides the direct event-loss and recovery comparison.','原k–m力斜率移SI、不删除；主图集中几何选择机制和FEM。'),
73:('The force carried on a regular branch follows from relaxation of the coupled openings. With P = dEeq/dU, force can fall while stored energy rises. Condensing compatible internal motion gives kU = Kb − cᵀHaa−1c, where Kb holds both physical opening increments fixed, Haa is the opening Hessian after other internal coordinates relax, and c couples shortening to those openings (Section S7). Holding both openings restores positive axial tangent in all 244 inspected stationary-continuum post-event states; holding only point Q’s transverse increment does so in 115 first-branch states and none of 129 second-branch states (Figure S9). Thus Q motion alone is insufficient to explain smooth softening. These derivatives and the finite event differences of Figure 4 answer distinct force questions.',None),
74:('1. Proposed sequential actuation and readout',None),
75:('A compliant contact may need to reach a working position, carry a load and withdraw when the next stage begins. Figure 1 proposes this function for a slit layer, for example in a robotic fingertip. It defines the required input, motion and force observations before the mechanical results. The application and combined sensing function remain proposals.','遵循Ju按Figure1逐panel行走，先定义需要证明什么。'),
76:('Figure 1a identifies the imposed axial shortening U, the axial reaction P and the slit region whose transverse displacement is tracked. Figure 1b shows three configurations sampled from the selected RL model path: an initial shape, an advanced upper-mouth position and a later returned position. These shapes illustrate why the same increasing input can present different configurations to a readout.',None),
77:('Figure 1c partitions a schematic force–shortening response into three load-bearing windows. The descending levels represent decreasing stage-average forces, calculated as the area under the force curve divided by each window’s shortening span. The schematic does not assert flat plateaux or measured device performance.',None),
78:('Figure 1d applies a displacement threshold: ON if x > xth and OFF otherwise. Crossing the threshold on the forward stroke and crossing back on return gives OFF–ON–OFF. The initial and final OFF readings correspond to two distinct beam configurations on the same side of the displacement threshold.',None),
79:('A joint readout would record the position bit, force P and shortening U. Distinguishing the two OFF configurations requires the measured force ranges to be separable under the readout conditions; different stage averages alone do not establish that separation. The following results therefore test shape, event timing and force independently before considering their combined use.',None),
80:('',None),
81:('The selected RL model provides a computed threshold example in Figure S1: xth = 4.709 mm, with saved positions on either side each 49.4 μm from it. This is a separation of computed equilibrium positions rather than a measured sensing resolution. Device loading, mounting and repeated cycling remain to be tested.',None),
82:('6. Symmetry classes of assembled slit units',None),
86:('Figure 6b lists all sixteen ordered placements and identifies the six measured representatives. Figure 6c–h places each measured force history above its actual terminal photograph: A = (e,e), B = (mh,r2), C = (mh,mv), D = (r2,mv), E = (e,r2) and F = (e,mh). Each force record is normalized by its own maximum to compare shape. The complete sixteen-placement image and event-window catalogue is retained in Figure S22, with full measured motion records in Figure S13.',None),
87:('Representative A has a rapid upper-pair change near 3.1 mm jaw travel followed by growth at S2. D has a rapid S1–S2 change followed by S4 growth. B develops S4, then S2 and later S1; C develops S2 and S3 in overlapping early windows and then S4. E develops the two outer sites in overlapping windows. F bends as a whole strip with no resolved local opening over the stroke. The finite change windows and two-frame brackets are documented in Figures S13 and S22; within-pair order is unresolved.',None),
94:('5. Position and mouth direction select release and stable stages',None),
95:('With five slits, geometry must select the first releasing contact and the interval before the next event. Figure 5a–f compares actual slit positions and orientations with common local laws. Figure 5g–k then follows seven nearby S2 positions through first opening, finite snap, later return, retained contact moment and carried force. This order connects geometric selection to a mechanical test and a stage duration without introducing a new matching variable.','替换旧matching主线，用原parametric study中y2明确串联研究问题。'),
96:('The five-slit model has an 80-mm-long, 10-mm-wide, 16-mm-deep core, with both ends fixed against transverse displacement and rotation and no terminal necks (Figure 5a,c,e). S1, S3 and S5 stay at 16, 40 and 64 mm; S2 and S4 vary over the same domain for RLRLR, RRLRR and RRRRR. Every path starts from a checked stable all-closed state at U = 4 mm and continues to 18 mm. This prepared-state study does not establish the physical route from an unloaded beam.',None),
97:('At the common sites [16, 32.4, 40, 49.2, 64] mm, RLRLR, RRLRR and RRRRR first release S3, S2 and S1 at 7.014, 7.784 and 11.576 mm, respectively (Figure 5a–f). Positions and local laws are identical in this comparison, so the change of first site follows from the reference mouth orientations.',None),
98:('Across 729 sampled position pairs per pattern, RLRLR keeps S3 first while its release input ranges from 6.245 to 7.758 mm (Figure 5b). RRLRR mainly exchanges S2 and S4, and RRRRR mainly exchanges S1 and S5, with S3-first regions near the centre (Figure 5d,f). Changing the release input and changing the first site are therefore separate outcomes. Earlier slit-beam studies establish position-dependent kinematics [11]; here the shared contact loading supplies the mechanical diagnostic.',None),
100:('The local RLRLR series fixes y4 = 59.2 mm and varies y2 from 33.6 to 36.0 mm. Figure 5g distinguishes first opening, first finite snap and the later S3 return; Figure 5i shows every sampled geometry immediately below the curves. At 33.6, 34.0 and 34.4 mm, the selected path goes directly from CCCCC to COOOC. At the four larger positions it first enters CCOOC and later reaches COOOC, with S3 returning while its aperture increases. The complete physical-parameter comparisons, including neck-width and lower-slit-position studies, are collected in the redrawn Figure S16.','对齐新S16实际参数与可达path；不用新增ratio替代geometry。'),
101:('The S2 moment on CCOOC remains positive and then decreases to zero at the later release (Figure 5h). The earlier event changes the carrier deformation and the retained contact loading; integrating the moment rate, rather than ranking the initial moments, determines the next release. The original fixed-pair-spacing study and coefficient sensitivity controls remain in Section S14 and Figure S16 continued. They provide supplementary controls without redefining the physical variables used in Figure 5.',None),
103:('At y2 = 35.2 mm, the path enters CCOOC at U = 7.089 mm and retains it until 8.798 mm, carrying approximately 0.997–1.050 N on the stated reference material scale over 1.708 mm further shortening. The remaining contacts have positive moments and the constrained curvature stays positive along this interval (Figure S17).',None),
104:('Figure 5j gives the stage span at all seven S2 positions. A finite CCOOC stage occurs at 34.8, 35.2, 35.6 and 36.0 mm, with spans from 0.903 to 3.548 mm. Figure 5k retains full force paths for three of these designs. The stage duration increases as the retained contact takes more shortening to unload, while the subsequent event can return a region whose slit remains open. These are model predictions; corresponding five-slit FEM validation is not available.',None),
108:('Experiments and models answer related questions at different levels. End exchange changes the later opening sequence; specimen 3 crosses a transverse reference during an interval containing a force drop; specimen 5 has decreasing stage means; and six assemblies exhibit different force and spatial responses. One specimen per layout leaves repeatability and cycling unquantified. The effective beam laws explain mechanism and parameter trends, but fitting does not establish transfer: RR–TrBc timing is displaced, the three-slit holdout comparison worsens after fitting, and the narrow-neck Figure 4 force trend is not reproduced by either FEM loading duration. The five-slit force scale is a reference material conversion rather than a silicone calibration. Repeated synchronized force–motion tests and material identification are required for quantitative device design.','讨论汇总各类证据边界一次，尤其新FEM否定了什么、仍支持什么。'),
112:('Opening one slit changes the shared bending geometry and the contact moments holding other slits closed. The studied beams can therefore change the route from release to opening and the interval before the next event. A slit can open further while its mouth returns, with most of the selected lower-mouth return supplied by supporting-geometry translation. A preserved return does not fix the model’s later pre-event force, although the rising-force example remains unconfirmed by continuum FEM. Event loss, net recovery and stage-average force require separate measurements. Geometry and slit orientations affect these quantities, while symmetry relates assemblies only when the whole boundary-value problem transforms. To design a slit beam for sequential actuation, determine which configurations it visits as shortening increases, how far the tracked region moves at each transition, and how much axial force the beam carries between transitions.','采用Ju指定结论句，同时保留新FEM实际限制。'),
119:('The Supporting Information contains the full model derivations and original evidence (Sections S1–S16), a panel-linked kinematic derivation and continuum-check registration (Section S17), Figures S1–S22, and the movie registration. All earlier branch, stationary-energy, parameter-sensitivity and experimental controls are retained.',None),
125:('OpenAI Codex assisted with manuscript editing, derivation organization, analysis code and scientific figure preparation from existing data; Anthropic Claude assisted with critical review and language revision. Figure 1 contains explicitly schematic force and readout curves and model-derived configurations; it does not depict a tested robotic fingertip or measured sensor output. The authors take responsibility for the scientific content and final submission.',None)
}
for i,(text,why) in repl.items():setp(d,el[i],text,why)
# Keep model symmetry statement but update the internal destination after the reorder.
p=Paragraph(el[51],d._body)
setp(d,el[51],p.text.replace('Section 5 as','Section 6 as').replace('RR–RL differences in Figure 2','RR–RL differences in Figure 3'))
# Use the physical names in the remaining prose without changing symbols in equations.
apply_nodes(d,lambda t:t.replace('matched comparison','two-geometry comparison').replace('two matched RL models','two RL geometries'))
order=list(range(0,15))+list(range(74,82))+list(range(29,57))+list(range(57,74))+list(range(15,29))+list(range(94,107))+list(range(82,94))+list(range(107,len(el)))
assert sorted(order)==list(range(len(el)))
for e in list(body):body.remove(e)
for i in order:body.append(el[i])
for i in [80]:
 if el[i].getparent() is not None:el[i].getparent().remove(el[i])
main_fixes(d,apply_nodes)
d.save(ROOT/'Main_revised.docx')

si=Document(SRC/'Sequential_Snapping_SI_crossrefs_matched.docx');els=list(si.element.body);apply_nodes(si,swaprefs)
# Specific updated main-figure destinations; stationary continuum content stays intact.
for i in [131,320,328,459]:
 text=textof(els[i]);text=text.replace('the two transitions of Figure 4','the two transitions in Figure S9').replace('Main Figure 4 uses','Section S12 and Figure S9 use').replace('Figure 4d–g','Section S12.1 and Figure S9')
 setp(si,els[i],text)
setp(si,els[333],'The five silicone specimens have a nominal core of 80 × 10 × 16 mm and differ in slit spacing; one specimen was tested per layout. Specimen 1 was compressed to 16.96 mm jaw travel and specimens 2–5 to about 15 mm. Figure S21 retains the complete five-specimen photographs, force records and marker positions, with main Figure 4i–m highlighting specimens 3 and 5. The records contain 1, 3, 2, 1 and 3 resolved drops. Before/after levels are five-sample medians. Specimens 3 and 5 open in the orders S4–S1 and S2–S1–S5; their first drops are 0.4635 and 0.7941 N.')
for i in [334,335]:
 text=textof(els[i]).replace('gold segments in main Figure 4i','colored stage-mean segments in main Figure 4m').replace('main Figure 4j','main Figure 4j');setp(si,els[i],text)
for i in [326,337,411]:setp(si,els[i],textof(els[i]).replace('Figure 4a–c','Figure 4a–d'))
# Register the new physical-parameter sheets before the existing S16 family.
setp(si,els[503],'Figure S16 continued 4. Reference-position release thresholds and contact moments. The physical-parameter event plots precede this sheet; the following legacy controls retain their original model definitions.')
setp(si,els[506],'Figure S16 continued 5. First-releasing slit for three specified rotational coefficients at S2. This supplementary constitutive sensitivity is distinct from the physical-position controls in main Figure 5.')
setp(si,els[509],'Figure S16 continued 6. Position and rotational coefficient at S2 at fixed S4 position. The coefficient retains its original constitutive meaning and is not an additional geometry variable.')
apply_nodes(si,lambda t:t.replace('Main Text Section 1 and Figure 4','Main Text Section 4 and Figure 4').replace('Section 4 and Figure 1','Section 1 and Figure 1').replace('matched models','two-geometry models'))

# Add native OMML equations with ordinary right-aligned equation-number cells.
xsl=ET.XSLT(ET.parse('C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL'))
def M(s):return '<mi>'+s+'</mi>'
def B(s):return '<mi mathvariant="bold">'+s+'</mi>'
def N(s):return '<mn>'+str(s)+'</mn>'
def O(s):return '<mo>'+s+'</mo>'
def sub(a,b):return '<msub>'+a+b+'</msub>'
def sup(a,b):return '<msup>'+a+b+'</msup>'
def row(*s):return '<mrow>'+''.join(s)+'</mrow>'
def frac(a,b):return '<mfrac>'+a+b+'</mfrac>'
def eq(doc,math,number):
 t=doc.add_table(rows=1,cols=2);t.autofit=False;t.columns[0].width=Inches(5.48);t.columns[1].width=Inches(.7)
 t.cell(0,0).width=Inches(5.48);t.cell(0,1).width=Inches(.7)
 p=t.cell(0,0).paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 ml=ET.fromstring(('<math xmlns="http://www.w3.org/1998/Math/MathML">'+math+'</math>').encode())
 om=deepcopy(xsl(ml).getroot())
 for mathpara in om.iter(qn('m:oMathPara')):
  prop=mathpara.find(qn('m:oMathParaPr'))
  if prop is None:prop=OxmlElement('m:oMathParaPr');mathpara.insert(0,prop)
  jc=prop.find(qn('m:jc'))
  if jc is None:jc=OxmlElement('m:jc');prop.append(jc)
  jc.set(qn('m:val'),'center')
 p._p.append(om);p=t.cell(0,1).paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.RIGHT;p.add_run('('+number+')')
 for c in t.rows[0].cells:
  for p in c.paragraphs:p.paragraph_format.space_after=Pt(6)
 return t
def heading(doc,text):doc.add_heading(text,level=1)
def para(doc,text):return doc.add_paragraph(text)
def append_figure(doc,entry,title=None,newpage=True,width=6.15):
 if newpage:doc.add_page_break()
 p=doc.add_paragraph();p.paragraph_format.space_after=Pt(5);p.add_run().add_picture(str(ROOT/'figures'/(entry['file']+'.png')),width=Inches(width))
 p=doc.add_paragraph((title or '')+entry['caption']);p.style='Caption';p.paragraph_format.keep_together=True
 for r in p.runs:r.font.size=Pt(10)
 return p

append_start=len(si.element.body)-1
si.add_page_break();heading(si,'S17 Panel linked kinematics and continuum checks')
para(si,'This section supplies the derivation behind the event sections in main Figure 2 and registers the continuum comparisons in Figures 3 and 4. The unchanged full energy, compatibility, contact and stability derivations remain in Sections S1–S9. Model ribbons, native FEM in-plane boundaries and photographed specimens represent different levels of description; each figure names its own geometry and observer.')
si.add_heading('S17.1 Root translation and relative lip motion',level=2)
para(si,'For slit i, let rRi± and rSi± be the current vectors to the same two mouth and root material points. Define the mean root vector r̄Si and the lip vectors li± = rRi± − rSi±. The mean mouth position decomposes identically as')
rM=sub(B('r'),M('Mi'));rS=sub('<mover accent="true">'+B('r')+O('¯')+'</mover>',M('Si'));lp=sup(sub(B('l'),M('i')),O('+'));lm=sup(sub(B('l'),M('i')),O('−'))
eq(si,row(rM,O('='),rS,O('+'),frac(row(lp,O('+'),lm),N(2))),'S58')
para(si,'Take the difference between the before and after states at equal imposed shortening and project onto the fixed horizontal unit vector ex. The same reference position cancels from the displacement increment:')
ex=sub(B('e'),M('x'));delta=O('Δ')
eq(si,row(delta,sub(M('x'),M('i')),O('='),ex,O('·'),delta,rS,O('+'),frac(N(1),N(2)),ex,O('·'),O('('),delta,lp,O('+'),delta,lm,O(')')),'S59')
para(si,'For RL 8/8 at U = 11.90387548 mm, the first contribution is −3.110507874 mm and the second is −0.245595973 mm, giving −3.356103847 mm. The aperture increment is +0.192999654. The identity residual is zero at stored numerical precision and root translation accounts for 92.682% of the net mouth return. This percentage is a displacement contribution, not a fraction of released energy. The lower slit remains open while the upper contact releases.')
para(si,'For rigid lips, li± = Q(χi±)li0±, with Q the planar rotation of each reference lip vector and J the 90-degree rotation matrix. On a differentiable branch, the mouth velocity contains the same two physical contributions:')
rp=sup(sub(B('r'),M('Ri')),O('±'));rsp=sup(sub(B('r'),M('Si')),O('±'));chi=sup(sub(M('χ'),M('i')),O('±'));lzero=sup(sub(B('l'),M('i0')),O('±'))
eq(si,row(frac(row(M('d'),rp),row(M('d'),M('U'))),O('='),frac(row(M('d'),rsp),row(M('d'),M('U'))),O('+'),frac(row(M('d'),chi),row(M('d'),M('U'))),B('J'),B('Q'),O('('),chi,O(')'),lzero),'S60')
para(si,'Equations (S58) and (S59) apply directly to the finite saved endpoints. Equation (S60) explains the branch-level components and is not integrated through a discontinuity to invent a transient. A neighboring event can therefore drive return of an already-open slit through motion of the supporting roots and rotations of its lips. Passive describes the absence of a separate local actuator; it does not exclude an instability elsewhere in the beam.')
si.add_heading('S17.2 Contact release stability and force measures',level=2)
para(si,'The contact-moment rate in main Figure 3k is the full relaxed derivative from Equations (S17)–(S19), evaluated on the stable OC branch at U = 6 mm. The direct shortening and opening-induced terms are additive parts of that derivative. Their integral determines when p2 reaches zero. The old-contact tangent and released-cone curvature are then evaluated separately as in Section S6. A negative released direction establishes local energetic instability; the selected same-input equilibria and their displacement increment provide the additional finite-event evidence. L2 remains the counterexample with positive curvature but p2 < 0.')
para(si,'For Figure 4, Equations (S40)–(S42) define event loss, net recovery and stage mean. Subtracting the two definitions in (S40) gives (S41), now main Equation (9). For the model comparison, event 2 is the OC fold and event 3 is upper contact release. The endpoint identity does not order stage means. The root/lip decomposition, the contact loading derivative and the force difference each answer a different question and none substitutes for another.')
si.add_heading('S17.3 Geometry observer and FEM registration',level=2)
para(si,'The two-slit model core is 110 mm long within a 120-mm active grip span, with two 5-mm terminal necks and nominal width 10 mm. Finite-width model sections use the stored reference geometry, exact rigid lips and 8.5-mm mechanical carrier widths; the two terminal widths are set separately. These are beam reconstructions and do not supply the missing two-dimensional junction material. The FEM sections are native X + u boundaries at unit deformation scale, with the actual frame shortening printed beside them. The fixed upper and lower mouth node pairs are used throughout each FEM run; points are not reselected after an event.')
para(si,'The archived RR/RL FEM geometries have upper-neck widths 2, 4, 6 and 8 mm at wB = 8 mm. The new narrow-neck check uses wT = 6.78125 mm with unchanged material and slit geometry. It moves 34 upper-neck nodes; mouth nodes remain unchanged, and the smallest mapped element-area ratio is 0.6431. The models use plane-stress full-integration CPS4 elements with CPS3 transition elements at t = 1 mm, Neo-Hookean C10 = 0.130872 MPa and D1 = 0.153846 MPa−1. Both grips constrain transverse displacement and rotation through their registered boundary node sets. Loading reaches U = 24.2 mm in 12 s with a 1-s hold; the rate check uses 24 s plus 2 s. The implicit HHT parameter is −0.05; no extra physical damping or mass scaling is added. Maximum step and field interval are 0.02 s. These are implicit dynamic calculations, not Abaqus Explicit equilibrium solutions.')
para(si,'The model reaction is converted with the fixed small-strain material-modulus ratio at unit depth, without force refitting. Translation and excess aperture retain the definitions of Figure 2. The FEM contact-force norm is a resultant in N; it is not the angular contact moment p of the reduced energy model. A release diagnostic uses the last positive-contact frame before three consecutive frames below 10−8 N, after contact was established. These dynamic frame values are not substituted for the model’s interior-fold force.')
para(si,'Table S10. Narrow-neck RL FEM release and energy diagnostics. U brackets are mm; forces are N. The force change compares dynamic pre-release frames and differs from the model fold-to-release statistic. Energy ratios exclude U ≤ 1 mm and near-zero internal energy.')
t=si.add_table(rows=1,cols=6);t.style='Table Grid'
for c,v in zip(t.rows[0].cells,['Loading','Upper release U','Lower force','Upper force','Change (%)','Max KE/IE']):c.text=v
for vals in [['12 s','21.47649–21.52073','0.082948','0.074277','−10.454','0.291'],['24 s','21.47631–21.49848','0.082971','0.074273','−10.484','0.347']]:
 for c,v in zip(t.add_row().cells,vals):c.text=v
for row_ in t.rows:
 for cell in row_.cells:
  for p in cell.paragraphs:
   for r in p.runs:r.font.size=Pt(9)
para(si,'Both runs completed. The force discrepancy remains on doubling duration, and kinetic/internal-energy ratios remain appreciable around events. Only one mesh is available. The new geometry therefore provides a useful continuum challenge to the model, while the positive later-force change remains unconfirmed. RL 8/8 contributed to parameter identification and is labeled as a calibration comparison. The five-slit position series has no corresponding FEM validation.')
si.add_heading('S17.4 Physical parameter event definitions',level=2)
para(si,'The redrawn Figure S16 uses the existing 44-design parametric study: seven five-slit S2 positions, fourteen RR upper-neck widths, fourteen RL upper-neck widths and nine RL lower-slit positions. First opening is the first stored C-to-O contact change, finite snap follows the source finite-event classification, and first transverse return uses the registered tracked slit and direction test. Their input values are separate quantities even when they coincide. A missing event remains missing rather than being plotted at zero. All geometries, event criteria and available stroke limits are tabulated in data/event_thresholds.csv. For the five-slit series, the starting prepared state is U = 4 mm; its physical reachability from an unloaded beam is not established.')

appendix=list(si.element.body)[append_start:-1]
reference_anchor=next(e for e in els if textof(e).strip()=='References')
for item in appendix:item.getparent().remove(item);reference_anchor.addprevious(item)
supp=json.loads((ROOT/'data/supplement_manifest.json').read_text(encoding='utf-8'))
# Place the two new S16 sheets immediately before the old S16 figure paragraph.
anchor=els[502]
for e in [s for s in supp if s['file'].startswith('FigureS16')]:
 n=len(si.element.body);ix=int(e['file'].split('_')[-1]);append_figure(si,e,title='Figure S16. ' if ix==1 else f'Figure S16 continued {ix-1}. ')
 added=list(si.element.body)[n-1:-1]
 for item in added:item.getparent().remove(item);anchor.addprevious(item)
for e in [s for s in supp if not s['file'].startswith('FigureS16')]:append_figure(si,e,title=('Figure S19. ' if e['file'].endswith('RR') else 'Figure S19 continued. ' if e['file'].endswith('RL') else 'Figure S20. '))
# Preserve complete original main panels now serving as supplementary evidence.
for number,name,title,caption in [
 (21,'Figure4_h_j_revised.png','Figure S21 Full five specimen experimental cohort','All five original specimen photographs, force histories and material-marker records are retained from the preceding complete figure version. The panel keys in this preserved source plate are h for photographs, i for force and j for marker displacement. Main Figure 4 isolates specimens 3 and 5 using new i–m keys; the source keys here are local to this supporting plate.'),
 (22,'Figure5.png','Figure S22 Full sixteen placement catalogue','The original complete photograph and event-window catalogue retains six physical experiments and ten declared whole-assembly transformations. Source panels a–c correspond to placement definitions, six force traces and the sixteen-entry catalogue. The enlarged measured force/photo comparisons appear in main Figure 6; Figures S13–S14 retain the full motion and numerical covariance tests.')]:
 si.add_page_break();si.add_heading(title,level=2);p=si.add_paragraph();p.add_run().add_picture(str(SRC/'Figures_round3'/name),width=Inches(6.15));si.add_paragraph(caption,style='Caption')

# Consistent number-cell alignment in every display equation table; original OMML retained.
for table in si.tables:
 if len(table.columns)==2 and any(re.fullmatch(r'\(S\d+[a-z]?\)',c.text.strip()) for row_ in table.rows for c in row_.cells):
  for row_ in table.rows:
   row_.cells[-1].paragraphs[0].alignment=WD_ALIGN_PARAGRAPH.RIGHT
for p in si.paragraphs:
 if p.text.startswith('Table S'):p.paragraph_format.keep_with_next=True
si_fixes(si,apply_nodes)
si.save(ROOT/'SI_revised.docx')

figdoc=Document();sec=figdoc.sections[0];sec.page_width=Inches(8.268);sec.page_height=Inches(11.693)
sec.top_margin=sec.bottom_margin=Inches(.45);sec.left_margin=sec.right_margin=Inches(.55)
figdoc.styles['Normal'].font.name='Arial';figdoc.styles['Normal'].font.size=Pt(10)
figdoc.styles['Caption'].font.name='Arial';figdoc.styles['Caption'].font.size=Pt(10)
figdoc.styles['Caption'].font.bold=False;figdoc.styles['Caption'].font.color.rgb=RGBColor(0,0,0)
figdoc.styles['Caption'].paragraph_format.space_after=Pt(0)
entries=json.loads((ROOT/'data/panel_manifest.json').read_text(encoding='utf-8'))
for i,e in enumerate(entries):
 p=append_figure(figdoc,e,newpage=i>0,width=7.12)
 figdoc.add_comment(p.runs[0],text=e['logic'],author='Panel logic',initials='DZ')
figdoc.save(ROOT/'Main_figures_and_captions.docx')

notes=['# 主图与文本改动记录','', '本次版本以 2026-11-22 round3 为基准。旧文件保持原位。','',
'主图顺序：1功能 → 2回程与力学判据 → 3端几何与FEM → 4力下降/恢复/均值 → 5多缝位置 → 6组装等价性。旧Figure6改为5，旧Figure5改为6。', '',
'所有新的主图都使用已有数值/照片重画。模型截面是有限宽度梁重构；FEM截面是原生 X+u 边界；两者在图注中明确区分。没有新增平衡求解或 FEM 运行。','',
'主要字号10–11 pt，面板标题11 pt，图标题13 pt，主要曲线1.8 pt，边界1.1 pt。按7.12英寸插图宽度排版，不以缩小字体解决拥挤。','',
'Main_revised.docx含修改理由批注；Main_figures_and_captions.docx每个图版caption有panel逻辑批注。所有原生显示公式保留，主文公式重排为(1)–(10)，SI新增(S58)–(S60)。', '',
'## 每个图版的逻辑与处理理由','']
for e in entries+supp:notes += ['### '+e['file'],e['logic'],'',e['caption'],'']
notes+=['## 证据保留去向','', '- 原主图2完整分支/20 mm状态：S2–S4。','- 原主图3 k–m区间力斜率：S8；新主图3 k为接触力矩机制，l–o为同观测定义ROM/FEM。','- 原主图4 stationary continuum能量与Q：S9、S10和S12.1；五条回恢复对照及边界：S11。','- 完整五试件：S12和S21；全部16组装：S13、S14和S22。','- 原matching系数敏感性继续保留在S16 continued 3/4；新的S16在前面先讲44个实际几何参数设计。','', '## 必须保留的结果限制','', '- RL 6.78125/8 FEM两种加载时长均没有复现ROM的正向later-force trend。','- 两类force statistic事件定义不同，不能直接把FEM lower release当ROM fold。','- RL 8/8属标定比较；没有mesh convergence。','- specimen3和5支持不同观察；每种布局只有1试件。','- 五缝几何仍为prepared-state模型预测，没有相应FEM。','']
(ROOT/'Panel_logic_and_change_record.md').write_text('\n'.join(notes).replace('S16 continued 3/4','S16 continued 5/6'),encoding='utf-8')
(ROOT/'data/text_changes.json').write_text(json.dumps(change,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(next((ROOT/'data').glob('*_event_thresholds.csv')),ROOT/'data/event_thresholds.csv')
(ROOT/'_tmp/artifact.md').write_text('Reference Main/SI: '+str(SRC)+'\nA4; original Main/SI margins 1 inch; original paragraph and math styles retained. New figure booklet A4 0.55-inch side margins to present all 10–11 pt labels at near-native 7.2-inch width. This is the user-requested readability change. Existing media, equations and references remain in SI; newly relocated complete source plates are labeled as preserved source plates. Full captions carry rationale comments. New output files, never overwrite sources.\n',encoding='utf-8')
for name in ['Main_revised','SI_revised','Main_figures_and_captions']:
 dd=Document(ROOT/(name+'.docx'));root=dd.element
 print(name,'paras',len(dd.paragraphs),'tables',len(dd.tables),'math',len(root.findall('.//'+qn('m:oMath'))),'pictures',len(dd.inline_shapes))
shutil.copy2(__file__,ROOT/'code/revise_documents.py')
