"""Bilingual insertion-ready section and SI; original Main/SI stay unchanged."""
from pathlib import Path
import json,hashlib,sys
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'Manuscripts';DEST.mkdir(exist_ok=True)
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def p(doc,text,style=None):
 a=doc.add_paragraph(text,style);a.paragraph_format.space_after=Pt(7);a.paragraph_format.widow_control=True;return a
def heading(doc,text):return p(doc,text,'Heading 1')
def picture(doc,name,width=6.75):
 path=ROOT/'Figures'/name;a=doc.add_paragraph();a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.keep_with_next=True
 im=a.add_run().add_picture(str(path),width=Inches(width));im._inline.docPr.set('descr',name.replace('_',' '));return im
def atom(text):
 r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);return r
def expr(children):
 e=OxmlElement('m:e')
 for child in children:e.append(child)
 return e
def script(base,index,tag='sSub'):
 s=OxmlElement('m:'+tag);s.append(expr([atom(base)]));q=OxmlElement('m:sub' if tag=='sSub' else 'm:sup');q.append(atom(index));s.append(q);return s
def mathline(doc,children):
 a=doc.add_paragraph();a.alignment=WD_ALIGN_PARAGRAPH.CENTER;o=OxmlElement('m:oMath')
 for child in children:o.append(child)
 a._p.append(o)
def power(children,index):
 s=OxmlElement('m:sSup');s.append(expr(children));q=OxmlElement('m:sup');q.append(atom(index));s.append(q);return s
def page(doc):doc.add_page_break()
def table(doc,headers,rows):
 t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
 for cell,text in zip(t.rows[0].cells,headers):cell.text=text
 for row in rows:
  for c,text in zip(t.add_row().cells,row):c.text=str(text)
 for i,row in enumerate(t.rows):
  for c in row.cells:
   pr=c._tc.get_or_add_tcPr();sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DDE6EE' if i==0 else ('F6F7F9' if i%2==0 else 'FFFFFF'));pr.append(sh)
   borders=OxmlElement('w:tcBorders')
   for edge in ['top','left','bottom','right']:
    b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
   pr.append(borders)
   for a in c.paragraphs:
    a.paragraph_format.space_after=Pt(4);a.paragraph_format.space_before=Pt(4)
    for r in a.runs:r.font.size=Pt(9);r.bold=i==0
 return t

def main():
 native=read('native_summary.json');coupling=read('initial_coupling_mesh_audit.json');b=native['B_short_ends'];c=native['C_short_middle'];checks=read('contact_control_summary.json') if (ROOT/'contact_control_summary.json').exists() else {}
 b2=b['final']['gaps_mm'][1];c2=c['final']['gaps_mm'][1];b3=b['final']['gaps_mm'][2];c3=c['final']['gaps_mm'][2]
 main_paras=[
 'We tested whether rearranging the axial spacings of identical slits changes which openings participate in the output. We compared five-slit RLRLR strips with the same outer dimensions, slit depth, kerf, head radius, material and complete end-face constraints. Two layouts contain exactly the same four inter-slit distances, 10, 10, 20 and 20 mm, but distribute them as [10, 20, 20, 10] and [20, 10, 10, 20] mm from bottom to top. Their mean spacing, slit-direction code and end margins are therefore unchanged.',
 'The held output shapes differ substantially. With the longer spans in the middle, S2, S3 and S4 open together, giving final mouth distances of %.2f, %.2f and %.2f mm. Moving the same longer spans to the outside leaves the opening concentrated at S3: the corresponding distances are %.2f, %.2f and %.2f mm. These are native Abaqus configurations after the same compression and final hold, rather than shapes inferred from a reaction drop. The common material point Q moves by (%.2f, %.2f) mm in the first layout and (%.2f, %.2f) mm in the second. Thus, preserving the slit code and the spacing histogram does not preserve the aperture pattern or transverse output.'%(b2,b3,b2,c2,c3,c2,*b['final']['Q_displacement_mm'],*c['final']['Q_displacement_mm']),
 'The compatible relaxation underlying this difference can be quantified before loading. Condensing the internal continuum degrees of freedom onto the five mouth distances gives a normalized S2–S4 cross stiffness of %.3f for the short-end-span layout and %.3f for the short-middle-span layout on the finer mesh. The difference persists under mesh refinement and is obtained without refitting a slit or hinge law. This conditional cross stiffness measures how prescribing one aperture changes the resistance at another while the carrier relaxes; its sign or magnitude alone is not a finite-transition criterion. The complete contact-constrained path is still needed to identify the reached output.'%(coupling['B_short_ends']['S2_S4_fine'],coupling['C_short_middle']['S2_S4_fine']),
 'These controls extend the multislit result from an architecture count to an output specification. In this symmetric family, the allocation of inner and outer spans changes the distribution of relaxed interactions and the reached opening pattern. A separate two-direction exchange at fixed uniform spacing moves the dominant opening from S3 to S2 over a common loading interval, while retaining three right-facing and two left-facing slits. We describe this as geometry-programmed transverse output under fixed end constraints. Arbitrary sequence programming and changes to the imposed transverse boundary conditions are not established by these comparisons.'
 ]
 doc=Document();s=doc.sections[0];s.page_width=Inches(8.5);s.page_height=Inches(11);s.left_margin=s.right_margin=Inches(.72);s.top_margin=Inches(.60);s.bottom_margin=Inches(.58)
 for name,size in [('Normal',11),('Title',19),('Heading 1',14),('Heading 2',12),('Caption',9.5)]:
  st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0);st.font.italic=False;st.font.underline=False;st.font.bold=name.startswith('Heading')
  st.paragraph_format.line_spacing=1.04;st.paragraph_format.space_after=Pt(7)
  rp=st.element.get_or_add_rPr();rf=rp.find(qn('w:rFonts'))
  if rf is None:rf=OxmlElement('w:rFonts');rp.append(rf)
  rf.set(qn('w:eastAsia'),'SimSun')
  for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme','csTheme']:rf.attrib.pop(qn('w:'+key),None)
  for borders in list(st.element.xpath('.//w:pBdr')):borders.getparent().remove(borders)
  if name.startswith('Heading'):st.paragraph_format.keep_with_next=True
 footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT;footer.add_run('Controlled multislit study  |  ')
 field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
 p(doc,'Controlled multislit spacing and output shapes','Title')
 p(doc,'用于今天论文整合的主结果：同样的 RLRLR、同样的间距集合，只重新分配间距，就能把最终形态从三个 slit 共同打开改为以中间 slit 打开为主。证据重点是实际形态和输出，压缩量只用于注册加载状态。')
 heading(doc,'Suggested Main section')
 p(doc,'建议放在当前 Main 第 2.6 节末尾的多 slit 与界面兼容性讨论之后；可作为新小节。以下英文可直接移入正文，图与方法见后页。')
 for text in main_paras:p(doc,text)
 page(doc);heading(doc,'Controlled output shapes')
 picture(doc,'08_Paper_Controlled_Spacing.png',6.75)
 p(doc,'Figure 7 candidate. Spatial allocation of the same axial-spacing multiset selects a different opening pattern. Both strips have five slits with the RLRLR direction code, numbered S1–S5 from bottom to top. The profiles are actual native ODB coordinates X + u with displacement scale one after U = 14 mm and a 3 s hold. Colored endpoints mark the fixed lower and upper mouth nodes. The star marks the same material point Q, initially at (6.25, 19.85) mm. Bars report actual mouth distances. The two layouts have identical 100 × 12.5 mm envelopes, 20 mm end margins, 0.30 mm kerfs, 10.7 mm cut depths and 0.20 mm circular head radii. The design change is the placement of the four carrier spans.','Caption')
 p(doc,'论文含义：这里控制的不是“slit 多就更复杂”，而是相同局部单元怎样通过 carrier 重新分配开口。间距分布必须与开口方向一起注册，单独报告平均间距或 slit 数量不足以说明输出。')
 page(doc);heading(doc,'Actual configurations around the rapid changes')
 picture(doc,'09_Paper_ODB_Stages.png',6.35)
 p(doc,'Supporting figure candidate. Direct ODB sections before and after the observed rapid-opening interval, and after the final hold. The upper row opens S2–S4 collectively; the lower row is dominated by S3. The transient before/after states were not separately held. A rapid-change label is observational and is not an independently certified equilibrium critical point. Frame identifiers and physical times permit direct source retrieval.','Caption')
 page(doc);heading(doc,'Direction exchange at unchanged spacing')
 picture(doc,'11_Native_Direction_Control.png',6.75)
 p(doc,'Supporting figure candidate. All four axial spacings are 15 mm. Exchanging the S2 and S3 directions changes RLRLR to RRLLR while preserving three R and two L slits. The actual saved inputs are 11.0000 and 11.0307 mm; no coordinate interpolation is used. Over the sampled common interval U = 10–11.1 mm, the largest aperture is consistently S3 in RLRLR and S2 in RRLLR. This is a loading-state comparison, not a comparison of final held endpoints. The later RRLLR continuation was deliberately stopped after the selected interval when contact increments became very small.','Caption')
 p(doc,'这一组适合放在 SI：它排除了“只是 R/L 数量不同”的解释，说明排列可改变主要输出位置。它没有证明任意指定 snap 序列，也不能把尚未完成的 RRLLR 末端保持写成稳定终态。')
 page(doc);heading(doc,'Relaxed coupling and the span allocation variable')
 p(doc,'Let a collect the five Euclidean mouth distances. The free displacement vector contains all in-plane nodal displacements remaining after imposing both complete end faces. At the unloaded equilibrium, all kerfs are open. The free continuum energy Hessian is positive definite, and D maps free nodal-displacement increments to aperture increments. Minimizing the quadratic energy over internal displacement changes at prescribed aperture increments gives the relaxed stiffness below, where the subscript f denotes the free nodal tangent.')
 mathline(doc,[script('K','rel'),atom(' = '),power([atom('('),atom('D '),power([script('H','f')],'−1'),atom(' '),script('D','T','sSup'),atom(')')],'−1')])
 p(doc,'The normalized entry is obtained by dividing each cross stiffness by the geometric mean of its two diagonal stiffnesses. Positive and negative entries respectively increase and decrease the conjugate resistance at a held neighboring aperture under the specified local perturbation. This conditional statement does not determine the full loading derivative or a finite landing. The zero-load comparison avoids the nonsmooth contact switches encountered later in the path.')
 picture(doc,'10_Paper_Span_Coupling.png',6.75)
 p(doc,'Supporting figure candidate. In the tested symmetric family, the inner-to-outer span allocation is (ℓ₂ + ℓ₃)/(ℓ₁ + ℓ₄), taking values 2, 1 and 0.5. The left panel shows the S2–S4 conditional coupling on two meshes; points are not a fitted universal law. The right panel retains the full change of the five-aperture interaction matrix. The largest change in any normalized entry upon mesh refinement is 0.01083 over the five layouts.','Caption')
 p(doc,'The spacing multiset control rules out an explanation based solely on mean density or the available local slit dimensions. It supports spatial allocation as a mechanical design variable. It does not isolate one matrix entry as the unique cause of the finite shape change; contact, diagonal resistance and the other cross terms remain part of the common energy.')
 page(doc);heading(doc,'Numerical methods and evidence limits')
 p(doc,'All native controls use the paper material, C10 = 0.130872 MPa and D1 = 0.153846 MPa⁻¹, density 1.12 × 10⁻⁹ tonne/mm³ and unit out-of-plane thickness. The models are two-dimensional plane stress with CPS3 elements; there is no reduced-integration hourglass mode. Axial spacing means the difference between adjacent slit center heights, independently of the fixed 0.30 mm kerf. The source polygon uses the same 0.20 mm round head in every case. Each complete bottom face is fixed in x and y, and each complete top face is fixed in x and translated in y. No interior clamped band or T-clamp stem is included.')
 p(doc,'Abaqus/Standard implicit dynamics with the QUASI-STATIC application uses a 12 s smooth ramp to 14 mm followed by a 3 s hold, with a 0.05 s maximum increment. General contact includes all exterior surfaces with frictionless normal contact. Field output is requested at 0.025 s intervals with time marks disabled, so actual saved times are retained. The procedure is numerically dissipative and does not reproduce transient-fidelity dynamics. Native energy histories and contact penetration are reported rather than using completion alone as a physical validation.')
 rows=[]
 for n,label in [('A_uniform','Uniform'),('B_short_ends','Short ends'),('C_short_middle','Short middle')]:
  a=native[n];rows.append([label,a['frame_count'],'%.4f'%a['maximum_KE_IE_meaningful'],'%.4g'%a['minimum_COPEN_mm'],'%.3g'%max(a['final_hold_aperture_range_mm'])])
 table(doc,['Native case','Frames','Peak KE/IE','Min COPEN mm','Hold drift mm'],rows)
 p(doc,'Energy ratios use |IE| above 1% of its peak. Transient kinetic energy is not hidden by the settled final ratio: the collective-opening case reaches KE/IE ≈ 0.217 during its event. All three completed default-contact cases have negligible final kinetic energy. Uniform spacing retains some non-neighbor surface crossings at the default penalty tolerance and is supplementary evidence rather than the primary held-shape comparison. Nonlocal crossings are absent from the two primary held endpoints.')
 if checks:
  p(doc,'Normal-contact penalty sensitivity was tested with a tenfold stiffness increase, holding all other native input cards fixed. The short-end-span case completed and retained its output. The other two stricter-contact continuations required repeatedly small increments and were stopped within the same-day scope; their held endpoints are unavailable. They are not counted as passed controls.')
  table(doc,['Case','Completed','Max mouth change mm','Pattern retained'],[[n,'Yes' if v.get('completed') else 'No',('%.4g'%v['max_final_aperture_difference_mm']) if 'max_final_aperture_difference_mm' in v else 'Not assessed','Yes' if v.get('pattern_retained') else 'Not assessed'] for n,v in checks.items()])
 else:p(doc,'The tenfold normal-contact stiffness controls were still in progress when this draft was built. Do not describe the finite output as contact-converged until their separate results are included.')
 p(doc,'The analytic tangent kernel passes material and smooth-contact directional derivative checks and exact mirror covariance. At a reached contact-switch state, a finite-difference step can cross facets and differ from a single-chart tangent. Therefore only the open-reference condensed operator is used as a quantitative coupling result here. The finite path has not received a complete mesh, rate or basin-selection convergence study. These are registered numerical controls, not experimental validation of the printed 3D specimens.')
 page(doc);heading(doc,'Discussion and conclusion inserts')
 p(doc,'Discussion insert','Heading 2')
 p(doc,'The multislit controls show why an activation code alone is not an output specification. Keeping the slit directions and even the multiset of inter-slit distances does not keep the compatible carrier relaxation unchanged. The same local apertures can therefore participate in different collective shapes. In the tested family, span allocation modifies the relaxed interaction matrix and changes whether the neighboring inner apertures share a large opening with the central slit. This extends the design specification from which slit can release to where opening is distributed and how a registered material point moves. The corresponding general statement is architectural control of transverse output under fixed end constraints; externally programmable transverse boundary conditions would require a separate boundary actuation or constraint-selection mechanism.')
 p(doc,'Conclusion insert','Heading 2')
 p(doc,'Controlled five-slit comparisons further show that the spatial allocation of identical inter-slit distances changes both relaxed aperture coupling and the reached opening pattern. Slit count, direction count and mean spacing are therefore insufficient descriptors of the transverse output in the tested geometries.')
 p(doc,'How this supplements the existing abstract','Heading 2')
 p(doc,'The current abstract already connects compatible carrier bending, relaxed coupling, event selection and finite motion. This section supplies a controlled multislit example of that chain. It strengthens the evidence for selecting an output shape; it does not require a new claim of universal sequence programmability. The original Main and SI have been preserved. Recommended placement is after Section 2.6, with full geometry, contact controls and ODB stage records in SI.')
 p(doc,'读图词汇与当前证据','Heading 2')
 p(doc,'source 是所讨论变化之前实际到达的状态；event 在这里仅指已保存数据中的快速形态变化窗口。λ 若代表能量曲率，必须来自该状态的约束切线分析；critical point 必须有相应的平衡与稳定性证据。本组 ODB 截面因此直接写“变化前／变化后／保持后”，不把每一次力下降都命名为临界点或独立 snap。')
 p(doc,'Source and reproducibility record','Heading 2')
 p(doc,'Figures use NativeData/B_short_ends and NativeData/C_short_middle, plus the bounded Direction_Control records. Initial operators and mesh checks are in initial_coupling_mesh_audit.json. Native ODB paths, frame indices, input decks, SHA-256 hashes and energy histories are retained with the companion data. The exploratory local-contact pilot is kept separately and is not used to certify its self-intersecting post-change shapes.')
 out=DEST/'Controlled_Multislit_Main_and_SI_Section.docx';doc.save(out)
 (ROOT/'Audit').mkdir(exist_ok=True)
 content=dict(main_section=main_paras,document=str(out),native_source_summary_sha256=sha(ROOT/'native_summary.json'),figures={f:sha(ROOT/'Figures'/f) for f in ['08_Paper_Controlled_Spacing.png','09_Paper_ODB_Stages.png','10_Paper_Span_Coupling.png','11_Native_Direction_Control.png']},original_main='Writing_V7_Equation_Citation_Repair_20261018/Manuscripts/V7_Main_Clean.docx',original_main_sha256=sha(ROOT.parent/'Writing_V7_Equation_Citation_Repair_20261018/Manuscripts/V7_Main_Clean.docx'))
 (ROOT/'Audit/authoring_sources.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
 print(str(out))
if __name__=='__main__':main()
