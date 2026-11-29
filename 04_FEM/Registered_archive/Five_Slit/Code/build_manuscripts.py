"""Integrate the full manuscript and SI; preserve all original math and figures."""
from pathlib import Path
from copy import deepcopy
import sys,json,re,hashlib,zipfile
import numpy as np
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree
sys.path.insert(0,r'C:/Users/Dell/AppData/Local/Temp/codex-v7-science-deps')
from latex2mathml.converter import convert
from manuscript_prose import *
OUT=Path(__file__).resolve().parents[1];ROOT=OUT.parent
SRC=ROOT/'Writing_V7_Equation_Citation_Repair_20261018'/'Manuscripts'
NS={'m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
XSL=etree.XSLT(etree.parse(r'C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL'))
def clean(t):
 t=re.sub(r'\b(exceeding|exceeds|below|is|not|than|above|at|and|on|within|only|uniform|includes|with|two|from|to|are|of|the|aperture|final|registered|Across|across|for|For|over|comprising)(?=[+\-]?\d)',r'\1 ',t)
 t=t.replace('and(c)','and (c)').replace('and(b)','and (b)')
 t=t.replace('all19','all 19').replace('15-mm','15-mm')
 return t
def hashes(d):
 return [hashlib.sha256(d.part.related_parts[s._inline.graphic.graphicData.pic.blipFill.blip.embed]._blob).hexdigest() for s in d.inline_shapes]
def maths(d):
 return [hashlib.sha256(etree.tostring(x,method='c14n')).hexdigest() for x in d._element.xpath('.//m:oMath')]
def para(anchor,text,style='Normal'):
 p=anchor.insert_paragraph_before(clean(text),style);p.paragraph_format.widow_control=True
 match=re.match(r'^(Table S\d+\.)\s*(.*)',p.text) if style=='Caption' else None
 if match:p.text='';p.add_run(match[1]).bold=True;p.add_run(' '+match[2])
 return p
def equation(anchor,latex,number,template):
 p=anchor.insert_paragraph_before()
 if template._p.pPr is not None:p._p.insert(0,deepcopy(template._p.pPr))
 p.add_run('\t')
 math=deepcopy(XSL(etree.fromstring(convert(latex,display='block').encode())).getroot())
 if math.tag==qn('m:oMathPara'):math=math.find('m:oMath',NS)
 for run in math.findall('.//m:r',NS):
  pr=OxmlElement('w:rPr');f=OxmlElement('w:rFonts');f.set(qn('w:ascii'),'Cambria Math');f.set(qn('w:hAnsi'),'Cambria Math');pr.append(f)
  s=OxmlElement('w:sz');s.set(qn('w:val'),'21');pr.append(s);run.insert(0,pr)
 p._p.append(math);p.add_run('\t('+number+')')
 p.paragraph_format.keep_with_next=True
 return p
def figure(anchor,filename,caption,width=6.15):
 p=anchor.insert_paragraph_before();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(OUT/'Figures'/filename),width=Inches(width))
 p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(9);p.paragraph_format.space_after=Pt(4)
 image=p._p.xpath('.//wp:docPr')[0];image.set('descr',caption)
 c=para(anchor,caption,'Caption');c.paragraph_format.keep_together=True;c.paragraph_format.keep_with_next=False
 match=re.match(r'^(Figure S?\d+\.)\s*(.*)',c.text)
 if match:
  c.text='';c.add_run(match[1]).bold=True;c.add_run(' '+match[2])
 return p,c
def table(doc,anchor,headers,rows,widths):
 t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
 for c,w in zip(t.columns,widths):c.width=Inches(w)
 for c,h in zip(t.rows[0].cells,headers):c.text=h
 for vals in rows:
  for c,v in zip(t.add_row().cells,vals):c.text=clean(str(v))
 pr=t._tbl.tblPr;b=OxmlElement('w:tblBorders')
 for edge in ['top','left','bottom','right','insideH','insideV']:
  e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
 pr.append(b)
 for i,row in enumerate(t.rows):
  for c,w in zip(row.cells,widths):
   c.width=Inches(w);tcpr=c._tc.get_or_add_tcPr();sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE6EF' if i==0 else ('F5F7F9' if i%2==0 else 'FFFFFF'));tcpr.append(sh)
   margins=OxmlElement('w:tcMar')
   for k in ['top','left','bottom','right']:
    e=OxmlElement('w:'+k);e.set(qn('w:w'),'80');e.set(qn('w:type'),'dxa');margins.append(e)
   tcpr.append(margins)
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.05
    for r in p.runs:r.font.size=Pt(9);r.font.bold=i==0
  trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
 repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
 anchor._p.addprevious(t._tbl);return t
def set_plain(p,text):
 assert not p._p.xpath('.//m:oMath')
 p.text=clean(text)
def append_reference(doc,text):
 template=next(p for p in doc.paragraphs if re.match(r'^\[\d+\]',p.text))
 p=doc.add_paragraph(text,template.style)
 if p._p.pPr is not None:p._p.remove(p._p.pPr)
 if template._p.pPr is not None:p._p.insert(0,deepcopy(template._p.pPr))
 if template.runs and template.runs[0]._r.rPr is not None:
  for r in p.runs:r._r.insert(0,deepcopy(template.runs[0]._r.rPr))
 return p

def add_reference(doc):
 append_reference(doc,'[56] E.-H. Kim, M. Kim, H. Yoon, K. Park. Programmable Sequential 4D Actuation in Multistable Kirigami Metamaterials. Advanced Science 2026, e77412. https://doi.org/10.1002/advs.77412')
def main():
 d=json.loads((OUT/'analysis.json').read_text());ref=json.loads((OUT/'reference_transfer.json').read_text())
 controls=json.loads((OUT/'endpoint_controls.json').read_text());status={}
 for fn in ['campaign_status.json','retry_status.json']:
  if (OUT/fn).exists():status.update(json.loads((OUT/fn).read_text()))
 main=Document(SRC/'V7_Main_Clean.docx');si=Document(SRC/'V7_Supporting_Information.docx')
 before={name:dict(images=hashes(doc),math=maths(doc)) for name,doc in [('Main',main),('SI',si)]}
 set_plain(si.paragraphs[1],TITLE)
 set_plain(si.paragraphs[5],si.paragraphs[5].text.replace('six Results sections','seven Results sections').replace('(1)–(25)','(1)–(27)')+' Sections S11–S14 supply the controlled five-slit extension and its output-based interpretation.')
 cp=si.paragraphs[122]
 set_plain(cp,cp.text.replace('A newer independently regenerated integer-width campaign','A current integer-width campaign, comprising24 reused archived paths and138 newly calculated paths,').replace('campaign, comprising24 reused archived paths and138 newly calculated paths, contains','campaign, comprising24 reused archived paths and138 newly calculated paths, contains').replace('a mouth jump above 0.01 mm','a change above0.01 mm in at least one signed lateral mean-mouth coordinate'))
 p=list(main.paragraphs);set_plain(p[0],TITLE);set_plain(p[5],ABSTRACT);set_plain(p[9],INTRO9);set_plain(p[11],INTRO11)
 for oldp in p:
  if 'independently generated 162-path' in oldp.text:
   set_plain(oldp,oldp.text.replace('an independently generated 162-path integer-width campaign','a 162-path integer-width campaign comprising24 archived and138 newly calculated paths'))
  if oldp.text.startswith('Core code and supporting research data are deposited'):
   set_plain(oldp,oldp.text+' The added five-slit inputs, extracted fields and analysis scripts are retained in the accompanying manuscript data package for inclusion in the final release.')
 set_plain(p[111],CONCLUSION1);set_plain(p[112],CONCLUSION2);para(p[113],CONCLUSION3)
 anchor=p[110];eqtemplate=p[108]
 para(anchor,'2.7. Ordered slit layouts and transverse output','Heading 2');para(anchor,MAIN_OPEN)
 first_result=para(anchor,
  'Figure 7 compares three distinct held outputs with the same slit-side word and the same spacing multiset under the same imposed shortening. The spacing vector [6,24,24,6] mm develops distributed bending while the central slit remains nearly closed. Rearranging those spacings to [6,24,6,24] mm concentrates the large openings at S2 and S3, with final mouth distances of13.68 and20.47 mm. At [24,6,6,24] mm, the large opening is concentrated at S3 alone, with a final distance of15.81 mm. The full spacing family and its incomplete or contact-flagged cases are retained in Figures S13 and S14 and Table S1. These outcomes distinguish the distribution of aperture from the global shape, rather than reducing the response to a critical compression.')
 s6=d['s6'];s24=d['s24']
 para(anchor,
  'The strongest matched comparison exchanges only the order of two6-mm and two24-mm spacings: [6,24,24,6] and [24,6,6,24] mm. The slit-side word and spacing histogram are identical. Yet the central mouth distances at the final hold are %.3f and%.2f mm, and the transverse displacement of the same lower mouth point Q changes from %.2f to%+.2f mm. The difference is therefore not an effect of adding slits, changing the material or increasing the total span. It shows that the spatial order of the carrier segments is required to specify the reached output in this loading protocol. The tested contact-penalty and mesh controls retain the distributed and localized output classes, respectively (Section S13).'%(s6['last']['gaps_mm'][2],s24['last']['gaps_mm'][2],s6['last']['Q_displacement_mm'][0],s24['last']['Q_displacement_mm'][0]))
 figp,figc=figure(anchor,'Fig7_Ordered_Layouts.png',
  'Figure 7. Ordered slit spacing selects different held outputs. All three five-slit strips have the RLRLR side word, identical local cuts, material and end constraints, and two6-mm and two24-mm spacings. Their ordered spacing vectors in millimetres are (a) [6,24,24,6], (b) [6,24,6,24] and(c) [24,6,6,24]. Sections are actual ODB coordinates plus displacement at U=14 mm after the3-s hold, with unit magnification and a common viewport. Gray outlines show the reference; colored mouth pairs identify S1–S5 from bottom to top, and the star identifies Q. Bars give Euclidean mouth distances; Nopen measures participation of excess opening, not a number of snaps. The complete-field crossing checks, kinetic histories and numerical controls are in Section S13.')
 first_result._p.addprevious(figp._p);first_result._p.addprevious(figc._p)
 sequence_first=para(anchor,
  'The intermediate spacings distinguish the reached shape from the motion sequence used to reach it. Layouts [8,22,22,8], [10,20,20,10] and [12,18,18,12] mm all end with large central-three-slit openings. Their paths are nevertheless different. The [10,20,20,10]-mm layout has one detected collective interval. The [12,18,18,12]-mm layout first opens predominantly S3, then opens S2 and S4 together while S3 opens further (Figure 8). Across the two saved intervals, Q moves rightward/downward by (1.06,−0.69) mm and then leftward/upward by (−1.94,2.43) mm; both intervals reduce the compressive reaction. The same count of two intervals is obtained at each of the three visualization thresholds in Section S13.')
 para(anchor,
  'Thus a similar final aperture pattern can conceal a different sequence of delivered motions. The normalized final aperture patterns of the 10-mm and12-mm layouts differ by only0.0084 in Euclidean norm, but the latter introduces an intermediate localized-opening state and a reversal of the finite output increment. Between its intervals, the native kinetic-to-internal energy ratio falls below2.9×10⁻⁶ over the inspected loading window. This supports two separated dynamic changes under the stated protocol. The calculation does not establish rate-independent transition loads or certify the intermediate state by an equilibrium stability analysis. For design, it shows why the target must include the path of the output, rather than only its final shape.')
 sequence_fig,sequence_caption=figure(anchor,'Fig8_Different_Motion_Sequences.png',
  'Figure 8. Similar final opening patterns reached through different motion sequences. All cuts open on the same RLRLR sides. Top: [10,20,20,10]-mm spacing after its collective opening interval, during subsequent loading and at the final hold. Bottom: [12,18,18,12]-mm spacing after its first interval, after its second interval and at the final hold. Sections are direct ODB fields at unit magnification. Each post-interval section is the second saved field after the identified interval; the upper middle field is nearest to the input of the lower middle field. The star is the same registered material point Q. The first lower interval predominantly opens S3; the second opens S2 and S4 together and reverses the signed increment at Q. These are observed native paths, with equilibrium and rate limitations stated in Section S13. Exact source frames and finite increments are retained in the data register.')
 sequence_first._p.addprevious(sequence_fig._p);sequence_first._p.addprevious(sequence_caption._p)
 para(anchor,
  'Direction exchanges provide a second controlled intervention. At uniform15-mm spacing, the words RRLRL, RRLLR and RLRRL retain three right-opening and two left-opening cuts. At approximately the same imposed shortening, RRLRL has large openings at S1, S3 and S4, with mouth distances of10.16,22.10 and12.86 mm. In the other two layouts, every mouth distance remains below1.19 mm and S3 remains nearly closed (Figure S16). These are comparisons within the reached loading paths; the incomplete direction runs do not supply final held endpoints. The side arrangement therefore changes which aperture pattern is accessed, while spacing order additionally changes how that pattern develops and moves the selected output.')
 para(anchor,MAIN_MECHANISM1)
 equation(anchor,r'\mathbf K_{\mathrm{rel}}=(\mathbf D\mathbf H^{-1}\mathbf D^{\mathsf T})^{-1}','26',eqtemplate)
 equation(anchor,r'\mathbf J_{Qa}=\mathbf Q_r\mathbf H^{-1}\mathbf D^{\mathsf T}\mathbf K_{\mathrm{rel}}','27',eqtemplate)
 para(anchor,MAIN_MECHANISM2)
 para(anchor,
  'For the symmetric spacing family [s,30−s,30−s,s] mm, the normalized conditional coupling K₂₄ increases from%.3f at s=6 mm to%.3f at s=24 mm and remains positive across the sampled layouts. In contrast, the transverse transfer from a prescribed increment of aperture4 to Q changes from%+.3f to%+.3f mm/mm (Figure 9). Refining the reference meshes preserves both signs. Thus a change in transmitted motion need not coincide with a reversal of the corresponding opening interaction. These reference operators explain what information is required by an output specification; their signs alone are not used to predict the finite dynamic landing.'%(ref['s6']['normalized_K'][1][3],ref['s24']['normalized_K'][1][3],ref['s6']['J_Qa_mm_per_mm'][0][3],ref['s24']['J_Qa_mm_per_mm'][0][3]))
 figure(anchor,'Fig9_Interaction_and_Transfer.png',
  'Figure 9. Opening interaction and motion transmission are distinct local operators. The same RLRLR family has ordered spacings [s,30−s,30−s,s] mm. (a) K₂₄ normalized by the geometric mean of its diagonal stiffnesses. (b) The transverse transfer from aperture4 to the material point Q. (c) The complete row of JQa for Qx, with all other aperture increments prescribed to zero in each column. Calculations use the unloaded, finite-kerf elastic reference with fixed end displacements. Positive stiffness coupling persists while one motion-transfer coefficient changes sign. Section S12 gives the constrained-minimization derivation, independent block-system check and reference-mesh refinement. These are local operators rather than finite-snap predictions.')
 para(anchor,MAIN_SCOPE)
 para(p[116],
  'Five-slit extension: Separate native plane-stress CPS3 calculations use C10=0.130872 MPa, D1=0.153846 MPa⁻¹, unit depth and frictionless all-exterior contact. Full bottom and top faces are registered, with top shortening ramped to14 mm over12 s and held for3 s using Abaqus/Standard implicit dynamics with the QUASI-STATIC application setting. Native fields supply unscaled sections, fixed mouth distances and the signed output at Q. Section S11 defines the geometry and protocol; Sections S12 and S13 report the reference transfer calculation, event selection, contact checks, refinements and all attempted outcomes.')
 set_plain(p[119],p[119].text+' The five-slit extension includes the ordered-layout registry, native event sections, reference motion-transfer derivation and all completed and incomplete numerical controls.')
 add_reference(main)
 # SI: preserve S1–S10 verbatim and insert the complete extension before references.
 a=next(q for q in si.paragraphs if q.text=='References');eqs=next(q for q in si.paragraphs if q.text.strip()=='(S58)')
 para(a,'S11. Controlled five slit configurations','Heading 1')
 for t in [SI_GEOMETRY,SI_PROTOCOL,SI_REGISTER,SI_LEGACY,SI_OBSERVERS,SI_MEASURES]:para(a,t)
 equation(a,r'N_{\mathrm{open}}=\frac{(\sum_i{a_i})^2}{\sum_i{a_i^2}},\qquad c_{\mathrm{open}}=\frac{\sum_i{i a_i}}{\sum_i{a_i}}','S59',eqs)
 para(a,'Table S1. All registered native layouts and controls. “Incomplete” means that the final3-s hold was not reached. A completed case with nonlocal crossings remains flagged. New retry attempts retain their unchanged input decks and original memory-failure records; neither a failed launch nor a reference-only stiffness calculation is counted as a completed nonlinear simulation.','Caption')
 order=['s6','span8','s10','span12','s15','s20','s24','grouped6','staggered6','RRLLR_partial','RRRLL_partial','dir_RRLRL','dir_RLRRL','ends6_P10','middle6_P10','ends6_fine','middle6_fine','ends6_seed_plus','ends6_seed_minus','grouped6_P10']
 manifest=json.loads((OUT/'campaign_manifest.json').read_text());rows=[]
 for n in order:
  v=d.get(n);reg=manifest.get(n,{})
  state=('Completed' if v['completed'] else 'Incomplete') if v else ('Running' if status.get(n,{}).get('state')=='running' else 'No usable fields')
  if v and not v['completed'] and v.get('closure_reason') in ['registered time limit','increment convergence']:
   state+=': '+('time limit' if v['closure_reason']=='registered time limit' else 'convergence')
  if v and v['max_nonlocal_crossings']:state+='; crossings'
  side=v['sides'] if v else reg.get('sides','RLRLR');spans=v['spans_mm'] if v else reg.get('spans','')
  outcome=('Qx=%+.2f mm; Nopen=%.2f'%(v['last']['Q_displacement_mm'][0],v['aperture_participation'])) if v and v['completed'] else ('Last U=%.2f mm'%v['last']['U_mm'] if v else 'No endpoint')
  rows.append([n,side,str(spans),state,outcome])
 table(si,a,['Record','Sides','Spacings (mm)','Native result','Output or reached state'],rows,[1.08,.62,1.23,1.15,2.07])
 for num,filename in [(13,'SI_Spacing_1.png'),(14,'SI_Spacing_2.png')]:
  figure(a,filename,
   'Figure S%d. Native spacing-family sections. Each panel retains its actual endpoint and identifies whether the final hold was reached. Mouth distances are listed from S1 to S5. Gray reference and blue deformed boundaries use unit magnification and a common viewport. Contact-crossing cases are shown as diagnostic outcomes and are not used as affirmative shape or sequence evidence. The applied input and source frame remain in the data register.'%num,width=5.7)
 para(a,'S12. Relaxed opening stiffness and motion transmission','Heading 1')
 para(a,SI_TRANSFER)
 equation(a,r'\mathbf H\delta\mathbf r-\mathbf D^{\mathsf T}\boldsymbol\lambda=\mathbf0,\qquad\mathbf D\delta\mathbf r=\delta\mathbf a','S60',eqs)
 para(a,SI_TRANSFER2)
 equation(a,r'\delta\mathbf r=\mathbf H^{-1}\mathbf D^{\mathsf T}\mathbf K_{\mathrm{rel}}\delta\mathbf a','S61',eqs)
 equation(a,r'\delta Q=\mathbf J_{Qa}\delta\mathbf a,\qquad\mathbf J_{Qa}=\mathbf Q_r\mathbf H^{-1}\mathbf D^{\mathsf T}\mathbf K_{\mathrm{rel}}','S62',eqs)
 para(a,SI_TRANSFER3)
 errs=[v['relative_direct_constrained_solution_error'] for v in ref.values()]
 para(a,'Across the13 reference calculations, the largest relative difference from the independent saddle-point displacement solution is%.2e. The reference free-force residual is zero at the represented precision. For s=6 mm, refining h from2.0 to1.2 mm changes normalized K₂₄ from%.4f to%.4f and JQx,a4 from%+.4f to%+.4f. For s=24 mm, the corresponding pairs are%.4f/%.4f and%+.4f/%+.4f. The positive coupling and opposite motion-transfer signs therefore persist in this local refinement.'%(max(errs),ref['s6']['normalized_K'][1][3],ref['s6_fine']['normalized_K'][1][3],ref['s6']['J_Qa_mm_per_mm'][0][3],ref['s6_fine']['J_Qa_mm_per_mm'][0][3],ref['s24']['normalized_K'][1][3],ref['s24_fine']['normalized_K'][1][3],ref['s24']['J_Qa_mm_per_mm'][0][3],ref['s24_fine']['J_Qa_mm_per_mm'][0][3]))
 para(a,'S13. Native shape intervals and numerical controls','Heading 1')
 for t in [SI_EVENT,SI_CRITICAL,SI_CONTACT,SI_ENERGY]:para(a,t)
 seq=json.loads((OUT/'sequence_comparison.json').read_text())
 para(a,'The two rapid intervals of [12,18,18,12] mm are separated in the native record. Over the inspected inter-event window t=6.10–6.45 s, the maximum native KE/IE is%.3g across%d saved history samples. Loading continues during this window, so it is not an independent fixed-displacement hold. The final normalized excess-aperture vectors of [10,20,20,10] and [12,18,18,12] mm have Euclidean distance%.6f. This metric quantifies their similar terminal opening distribution while the actual outlines and signed increments distinguish their motion sequences.'%(seq['inter_event_max_KE_IE'],seq['inter_event_native_samples'],seq['normalized_aperture_pattern_distance']))
 figure(a,'SI_Event_Sections.png',
  'Figure S15. Actual sections before and after rapid opening intervals and at the final hold. The upper row is the [10,20,20,10]-mm layout and the lower row is [24,6,6,24] mm, both RLRLR. Frame labels identify the saved ODB fields; no section is interpolated or reconstructed from a scalar aperture. The middle column is the second saved frame after the identified interval, not an independently certified equilibrium. S1–S5 mouth distances and Q are registered consistently.')
 eventrows=[]
 for n in ['s10','s20','s24','span8','span12','s15','RRLLR_partial','RRRLL_partial','dir_RRLRL','dir_RLRRL','staggered6','grouped6','grouped6_P10']:
  if n not in d:continue
  v=d[n]
  for j,e in enumerate(v['events']):
   eventrows.append([n+' / '+str(j+1),str(e['before'])+' → '+str(e['after']),', '.join('%+.2f'%x for x in e['delta_g_mm']),'(%+.2f, %+.2f)'%tuple(e['delta_Q_mm']),('Contact flagged' if v['max_nonlocal_crossings'] else ('Observed interval' if v['completed'] else 'Incomplete path'))])
 para(a,'Table S2. Finite changes across detected native intervals. Δg gives mouth-distance increments for S1–S5 in millimetres; ΔQ gives transverse and axial increments in millimetres. A positive axial value is upward. The label reports an observed interval, not an independent stability certificate.','Caption')
 table(si,a,['Record / interval','Frames','Δg₁ … Δg₅ (mm)','ΔQx, ΔQy (mm)','Scope'],eventrows,[1.1,.7,2.05,1.2,1.1])
 figure(a,'SI_Direction_Sections.png',
  'Figure S16. Direction controls at a common requested input within the reached portions of all displayed paths. All layouts have uniform15-mm axial spacing and three R/two L slits. Each panel uses the nearest stored field and prints its actual U; fields are not interpolated. These loading states compare the spatial opening pattern. An incomplete path is not assigned a final held output, and a common requested input does not imply identical actual saved shortening.')
 para(a,'Direction changes also modify the local elastic transfer. For example, the reference JQx,a2 is%+.3f for RLRLR and%+.3f for RRLRL at uniform15-mm spacing. This sign change follows the controlled direction exchange and its compatible deformation. Figure S16 tests the corresponding native shape diversity over the common reached loading interval; the completion status of each full path remains separate in Table S1.'%(ref['s15']['J_Qa_mm_per_mm'][0][1],ref['RRLRL']['J_Qa_mm_per_mm'][0][1]))
 figure(a,'SI_Flagged_Sequence.png',
  'Figure S17. Retained multistage candidate with contact crossings. The RLRLR layout [6,6,24,24] mm shows two descriptive rapid intervals. Native post-interval sections are retained, but nonlocal boundary crossings occur and the case is not accepted as evidence of a verified two-stage shape sequence. Strengthened-contact results are reported separately in Table S1. Solver completion alone does not resolve geometric infeasibility.')
 figure(a,'SI_Endpoint_Controls.png',
  'Figure S18. Completed endpoint controls for the two extreme spacing permutations. Plots compare the baseline mouth vector with tenfold normal-penalty or h=1.2-mm mesh controls. Missing held endpoints are identified explicitly. A small endpoint difference checks only the listed observable under that intervention; it does not certify equilibrium stability, rate convergence or all contact constraints.')
 for c in controls:
  para(a,'For %s versus %s, the largest held mouth-distance difference is%.5f mm and the Euclidean difference in Q displacement is%.5f mm. The complete-field contact flags are%d and%d, respectively.'%(c['base'],c['control'],c['max_mouth_difference_mm'],c['Q_vector_difference_mm'],d[c['base']]['max_nonlocal_crossings'],d[c['control']]['max_nonlocal_crossings']))
 para(a,'The imperfection controls shift the reference x coordinate by ε sin(2πy/H), with ε=±0.02 mm, leaving both end faces unchanged. Mouth identities are preserved. Their actual reached states and failure statuses are retained; incomplete runs cannot establish robustness of the held output. Input-processor and solver allocation failures in the initial parallel launch were retried with unchanged physics and smaller, staggered solver allocations. A 12-minute wall-time limit was used for retries. While the refined central-spacing and staggered-spacing runs were still advancing, their limits were extended to15 minutes to permit the final hold; this scheduling change did not alter either input deck. Attempts that exhausted their window were recorded as incomplete, without substituting the last field for the held endpoint.')
 checkrows=[]
 for n in order:
  if n not in d:continue
  v=d[n];dr=max(v['hold_aperture_range_mm']) if v['hold_aperture_range_mm'] is not None else None
  checkrows.append([n,str(v['frames']),str(v['max_nonlocal_crossings']),'%.4g'%v['native_peak_KE_IE'],('%.3g'%dr if dr is not None else 'No hold'),('%.4f'%v['min_COPEN_mm'] if v['min_COPEN_mm'] is not None else 'Unavailable')])
 para(a,'Table S3. Native field and energy diagnostics. Crossings is the maximum number of nonlocal intersections in any stored field. Peak KE/IE uses the internal-energy gate described above; hold range is the largest mouth-distance range over the final0.5 s. Minimum COPEN is over all valid stored contact fields. Values are diagnostics rather than universal pass thresholds.','Caption')
 table(si,a,['Record','Fields','Crossings','Peak KE/IE','Hold range (mm)','Min COPEN (mm)'],checkrows,[1.2,.52,.65,.84,1.4,1.64])
 atlas=json.loads((OUT/'additional_interval_figures.json').read_text())
 if atlas:para(a,'Figures S19–S%d complete the native section register for the additional intervals in Table S2. Each row identifies the actual configuration and interval. Together with Figures S15 and S17, these panels show every reported interval; a contact flag or incomplete endpoint is retained in the panel rather than concealed by the selection of a favorable frame.'%atlas[-1]['figure_number'])
 for item in atlas:
  labels='; '.join(e['record']+', interval '+str(e['interval']) for e in item['entries'])
  figure(a,item['filename'],
   ('Figure S%d. Additional native interval sections: %s. Columns show the saved field before the detected interval, the second saved field after it, and the held endpoint or last available field. '%(item['figure_number'],labels)
   + ('For dir_RLRRL, no later field exists: the middle panel instead shows the interval-end field 148. ' if item['figure_number']==23 else '')
   + 'Sections use X+u at unit magnification; the mouth vector and signed Qx accompany each section. A post-interval field is a transient observation, not a certified equilibrium. The row labels retain contact flags, and incomplete paths do not supply held endpoints.'),width=5.7)
 para(a,'S14. Scope of output programming','Heading 1')
 for t in [SI_PRIOR,SI_BOUNDARY,SI_DESIGN]:para(a,t)
 # SI references reuse Main numbering; add the cited records absent from old SI.
 mainrefs={int(re.match(r'^\[(\d+)\]',q.text)[1]):q.text for q in main.paragraphs if re.match(r'^\[\d+\]',q.text)}
 sirefs={int(re.match(r'^\[(\d+)\]',q.text)[1]) for q in si.paragraphs if re.match(r'^\[\d+\]',q.text)}
 for n in [16,19,56]:
  if n not in sirefs:append_reference(si,mainrefs[n])
 refhead=next(q for q in si.paragraphs if q.text=='References')
 ordered_refs=sorted([q for q in si.paragraphs if re.match(r'^\[\d+\]',q.text)],
   key=lambda q:int(re.match(r'^\[(\d+)\]',q.text)[1]))
 for q in reversed(ordered_refs):refhead._p.addnext(q._p)
 report={}
 for name,doc,filename in [('Main',main,'Complete_Main_20261020.docx'),('SI',si,'Complete_Supporting_Information_20261020.docx')]:
  doc.styles['Title'].font.color.rgb=RGBColor(0,0,0)
  for style in ['Heading 1','Heading 2']:doc.styles[style].font.color.rgb=RGBColor(0,0,0)
  newimages=hashes(doc);newmath=maths(doc)
  assert all(h in newimages for h in before[name]['images'])
  assert all(h in newmath for h in before[name]['math'])
  out=OUT/'Manuscripts'/filename;candidate=out.with_suffix('.candidate.docx');doc.save(candidate)
  same=False
  if out.exists():
   with zipfile.ZipFile(out) as old,zipfile.ZipFile(candidate) as new:
    same=sorted(old.namelist())==sorted(new.namelist()) and all(old.read(n)==new.read(n) for n in old.namelist())
  if same:candidate.unlink()
  else:candidate.replace(out)
  report[name]=dict(path=str(out),paragraphs=len(doc.paragraphs),tables=len(doc.tables),old_figures_preserved=len(before[name]['images']),
    figures=len(newimages),old_math_preserved=len(before[name]['math']),math=len(newmath),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
  (OUT/'Sources'/(name+'_integrated.txt')).write_text('\n'.join(p.text for p in doc.paragraphs),encoding='utf-8')
 (OUT/'QA'/'preservation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
