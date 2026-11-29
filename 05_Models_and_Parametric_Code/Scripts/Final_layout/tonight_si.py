from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from tonight_common import *
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_BREAK
import shutil
from tonight_comments import si as english_notes
jr=Document(JS);jp=jr.paragraphs;sc=Document(SHORT)
basecaps=json.loads((OLD/'Evidence/caption_change_log.json').read_text('utf8'))
sirows=[z for z in basecaps if z['figure_page'].startswith('S')]
r2caps=[p.text for p in Document(next(R2.glob('02*.docx'))).paragraphs if p.style.name=='Caption']
r2caps=dict(zip([r['figure_page'] for r in sirows],r2caps))
titles=['Mouth opening, transverse motion and threshold readout','Coexisting equilibria in RR and RL beams','Contact release, fold and transverse return','Effect of upper-neck width on release and fold','How lower opening loads the upper contact','Carrier curvature and reference inclination','Opening sequences across the two neck widths','Force and motion across lower-neck widths','Slit-opening relaxation and axial softening','Energy barriers at fixed shortening','Loss and recovery on two RL paths','Marker motion and spacing controls','Six measured assembly histories','Numerical force histories of all sixteen placements','Interface motion in connected units','Slit positions, mouth directions and first release','Contact competition and stable intermediate stages','Continuum transfer and numerical controls']
def num(key):return int(key[1:3])
keep=['S01b','S02','S03','S04a','S05','S06','S07a','S08','S09','S10','S11','S12','S13','S14a','S15','S16a','S16b','S17','S18c']
def art(key):
 if (PL/(key+'.png')).exists():return PL/(key+'.png')
 q=R2/'_tmp/plates'/(key+'.png')
 return q if q.is_file() else OLD/'Figures'/(key+'.png')
def caption(key):
 v=r2caps[key]
 if key=='S01b':
  v=v.replace('in Figure 1','illustrated in Figure 1').replace(' The aperture histories in (a,b) correspond to the branches in Figure 2d,e.','')
 if key=='S14b':
  v=v.replace('the Main Figure 5 RL summary','the RL summary in Figure 6b').replace('Main Figure 5','Figure 6d')
 if key=='S07b':v=v.replace(' The detailed sequence map replaces the redundant event-count map while preserving its event information.','')
 if key=='S18c':v=v.replace('C(d,e):','C(d,e).')
 if key=='S04b':v=v.replace('original reduced-model study','reduced-model study')
 return us(v)
def prepare(out):
 for style,sz in [('Normal',10.4),('Caption',10),('Heading 1',16),('Heading 2',12.2),('Title',19)]:
  st=out.styles[style];st.font.name='Calibri';st.font.size=Pt(sz);st.font.color.rgb=RGBColor.from_string('172B36');st.font.italic=False
  pf=st.paragraph_format;pf.space_before=Pt(2);pf.space_after=Pt(4);pf.line_spacing=1.04;pf.keep_with_next=style.startswith('Heading');pf.keep_together=False;pf.first_line_indent=Pt(0)
 s=out.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.top_margin=Mm(14);s.bottom_margin=Mm(14);s.left_margin=Mm(16);s.right_margin=Mm(16);s.header_distance=Mm(6);s.footer_distance=Mm(6)
 for hf in [s.header,s.footer]:
  for p in hf.paragraphs:p.clear()
 fp=s.footer.paragraphs[0];fp.alignment=Align.RIGHT;r=fp.add_run('Supporting Information   ·   ');r.font.size=Pt(8);fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');fp._p.append(fld)
def standalone():
 d=Document(JS);body=d.element.body
 for x in list(body):
  if x.tag!=qn('w:sectPr'):body.remove(x)
 prepare(d)
 count=0;eqorig={}
 def head(t,newpage=False,lvl=2):
  p=d.add_paragraph(style='Heading '+str(lvl));p.paragraph_format.page_break_before=newpage;p.add_run(t);return p
 def para(t,idx=None,why=None):
  p=d.add_paragraph()
  if idx is not None:revision(p,t,tx(jp[idx]))
  else:shade(p.add_run(t))
  if why:note(d,p,why)
  return p
 def origtext(i):
  p=d.add_paragraph();p._p.getparent().replace(p._p,deepcopy(jp[i]._p));nn=d.paragraphs[-1];nn.style='Normal';compact(nn);patch_text_nodes(nn,[]);return nn
 def eq(ids):
  nonlocal count
  count+=1
  tab=d.add_table(rows=1,cols=2);tab.autofit=False;tab.alignment=WD_TABLE_ALIGNMENT.CENTER
  for col,w in zip(tab.columns,[157,19]):col.width=Mm(w)
  c,r=tab.rows[0].cells;c.width=Mm(157);r.width=Mm(19);r.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  for j,i in enumerate(ids):
   p=c.paragraphs[0] if j==0 else c.add_paragraph();compact(p);p.paragraph_format.space_after=Pt(0);p.alignment=Align.CENTER
   ex=jp[i]._p.xpath('.//m:oMath');assert ex,i
   for block in ex:p._p.append(deepcopy(block))
  p=r.paragraphs[0];compact(p);p.alignment=Align.RIGHT;rr=p.add_run('(S'+str(count)+')');rr.font.size=Pt(10)
  eqorig[count]=[ids,tx(jp[ids[-1]])[-12:]]
  trpr=tab.rows[0]._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
 def table(id,no,title,widths):
  orig=sc.tables[id];cap=d.add_paragraph(style='Caption');cap.add_run(f'Table S{no}. '+title).bold=True;cap.paragraph_format.keep_with_next=True
  dt=d.add_table(rows=0,cols=len(widths));dt.autofit=False;dt.alignment=WD_TABLE_ALIGNMENT.CENTER
  for col,ww in zip(dt.columns,widths):col.width=Mm(ww)
  for j,row in enumerate(orig.rows):
   cells=dt.add_row().cells
   for k,(cell,prev,ww) in enumerate(zip(cells,row.cells,widths)):
    cell.width=Mm(ww);p=cell.paragraphs[0];compact(p);p.paragraph_format.space_after=Pt(1);p.alignment=Align.LEFT if k<2 else Align.RIGHT
    v=prev.text.replace('catalogue','catalog');r=p.add_run(v);r.font.name='Calibri';r.font.size=Pt(9.2);r.bold=j==0
    if j==0:r.font.color.rgb=RGBColor.from_string('FFFFFF')
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'355867' if j==0 else 'F1F5F6' if j%2 else 'FFFFFF');cell._tc.get_or_add_tcPr().append(sh)
  return dt
 p=d.add_paragraph(style='Title');p.add_run('Supporting Information').bold=True
 p=d.add_paragraph();p.add_run(tx(jp[1])).bold=True;d.add_paragraph(tx(jp[2])+'   |   Global College, Shanghai Jiao Tong University')
 head('S1. Beam geometry and slit orientations')
 para('A positive U shortens the distance between the grips. The 110-mm core has 5-mm terminal necks at each end. The nominal core width is 10 mm, and the effective carrier width is 8.5 mm. Slits are numbered upward from the base. R and L specify the reference mouth side. On each lip C, S and R identify the carrier attachment, root and mouth. Superscripts + and − distinguish the upper and lower lips.',11)
 para('The lip rotation increments χᵢ± have mean τᵢ and oriented difference ϑᵢ. The relative lip-to-carrier rotation αᵢ± in (S1) is denoted ωᵢ± in the main text. The contact clearance is θᵢ = ϑᵢ − ϑᵢᶜ, where ϑᵢᶜ is the first valid contact angle on closing.',16)
 eq([17])
 para('Let mᵢ be the current mouth-to-mouth vector, dᵢ⁰ the reference cut depth and nᵢ a specified current lip normal. The two-lip mean xᵢ measures translation, ηᵢ measures the vertical separation increment, Aᵢ is the dimensionless excess aperture and aᵢⁿ is the normal separation. Aᵢ can decrease as the finite initial gap closes. The angular clearance determines contact.',152)
 eq([153])
 head('S2. Finite rotation and strain energy')
 para('For a segment of length Lₑ, ξ = s/Lₑ. The polynomial director increment interpolates the two end rotations and has mean βₑ. Integrating the current tangent gives the centerline and differentiating the director gives curvature.',23)
 eq([24]);eq([28])
 para('For axial extension aₑ, εₑ = aₑ/Lₑ. At distance y⊥ from the centroid, the axial fiber strain is εₑ − y⊥κₑ. Integrating over the section gives the element energy. For depth b and in-plane width wₑ, Aₑ = bwₑ and Iₑ = bwₑ³/12.',31)
 eq([30]);eq([32,33])
 para('Adjacent elements share each nodal director. The terminal necks also store energy. The two-slit model has 29 generalized coordinates, including eight axial strains, eight mean or terminal directors, nine shared nodal directors and four slit rotation coordinates.')
 p=d.add_paragraph();capture_image(p,PL/'geometry_scheme.png',169,60)
 p=d.add_paragraph(style='Caption');p.add_run('Geometry of the clamped beam and its slit. The reference and current lip diagrams locate the material points used in (S1) and (S2).');compact(p,9)
 head('S3. Compatible assembly and local slit energy',True)
 para('The reference attachment-to-mouth vector is dᵢ±, the root-to-mouth vector is ℓᵢ₀±, and hᵢ⁰ joins the two roots. The rotation matrix R transports each reference vector. Advancing through a slit from the lower attachment gives the upper attachment. The root bridge rotates with τᵢ in the effective model.',46)
 eq([47])
 para('The registered element energies, lip-to-carrier springs, direct opening matrix Kdir and finite-opening correction Vᵢ form a single energy. The coefficients stay fixed across a contact change. Substituting (S1) gives the orientation-dependent cross derivative between opening and carrier rotation.',49)
 eq([50]);eq([53,54])
 head('S4. Equilibrium and contact admissibility')
 para('Let c(q,U) = 0 enforce grip compatibility, J = c,q and A = θ,q. The contact multiplier pᵢ is a compressive moment (N mm/rad), conjugate to angular clearance. At prescribed U the reaction is an output. A closed slit must have a nonnegative moment. An open slit must have zero moment.',61)
 eq([62,63])
 para('The signed second variation uses the full Lagrangian Hessian Hᴸ, including curvature of compatibility. The linearized equilibrium and constraint equations are solved together. Continuation traces each contact chart. The search at U = 20 mm enumerates the recovered candidates and tests their admissibility (Figure S2).',65)
 eq([66,67])
 head('S5. Relaxed interaction and moment transfer')
 para('On a compatible branch write the energy as Φ(θ,z,U), with internal coordinates z stationary. Eliminating z requires positive-definite Hzz. Differentiating Φ,z = 0 gives the relaxed opening tangent K and input coupling cθU. Along a branch, the already-open set O has zero moment and the closed set A has fixed clearance.',76)
 eq([82,83,84]);eq([88,89])
 para('On the OC branch, dp₂/dU = c₂U + K₂₁ dθ₁/dU. Lower opening reinforces upper contact when its contribution is positive and unloads it when negative. Integration to p₂ = 0 locates release (Figures 4d and S5).')
 head('S6. Release, feasible curvature and finite motion',True)
 para('A strictly compressed contact imposes zero angular increment. At zero moment, a nonnegative opening increment becomes feasible. Positive curvature along every nonzero feasible direction gives strict local stability under regular constraints. A negative feasible direction establishes instability. At zero curvature, higher-order terms are needed.',105)
 eq([107]);eq([109]);eq([112]);eq([113])
 para('At RR lower release E1 the admitted stiffness is positive. At RL lower release E2 it is negative. The later RL fold F occurs within OC. At upper release E3, the lower mouth returns while the lower slit remains open. Contact-held curvature and opening-admitted curvature in Figure S3d use the same displacement metric. Equal-input candidate states bound a finite motion. A connector between them does not resolve a transient.',114)
 head('S7. Force, energy and stage means')
 para('On a regular stationary branch the compression-positive reaction is the derivative of the equilibrated energy with respect to shortening. Holding the two physical opening increments a = (η₁,η₂) gives the conditional axial tangent Kb. Releasing those increments subtracts a nonnegative relaxation term Λ when Haa is positive definite (Figure S9).',134)
 eq([135]);eq([141])
 para('At event m, the two one-sided model reactions define the drop Dₘ. The net change from the landing to the next pre-event point defines recovery Cₘ. These quantities use endpoints. The mean on a loading stage instead uses an integral over the specified interval.',173)
 eq([174,175]);eq([178])
 para('A smooth negative dP/dU is a branch slope. A force drop compares two equilibria at one U. An experimental drop uses neighboring recorded samples, and a stage average uses every force sample in its interval. For an ideal parallel spring under prescribed U, Ptotal = P + kₘU and Ktotal = Kᵤ + kₘ. This additive force changes the slope and cancels in an equal-input force difference.')
 p=d.add_paragraph();capture_image(p,PL/'parallel_control.png',157,49)
 p=d.add_paragraph(style='Caption');p.add_run('Parallel spring on the post-event branch. The same recorded path gives the force and tangent for the three indicated spring stiffnesses.');compact(p,9)
 head('S8. Continuum calculations and event registration',True)
 para('The stationary calculations use a compressible neo-Hookean law. The deformation gradient is F, J = det F and I₁ = F:F. A local thickness stretch enforces plane stress. The conservative contact penalty is differentiated with both the normal and closest-point geometry updated.',189)
 eq([190])
 para('For the stationary RL reference, the active region is 110 × 10 × 1 mm with 570 nodes and 873 triangles. Both end sections are fixed against rotation and transverse motion. The penalty coefficient is 40 N/mm³. Q is lower-lip material node 225. During the refined first event near U = 4.919456 mm, equal-input endpoints give ΔxQ = +1.933 mm, ΔP = −14.212 mN and ΔE = −1.057 μJ. The later saved bracket, 12.87550–12.87561 mm, gives ΔxQ ≈ −1.091 mm and ΔP ≈ −33.230 mN.',205)
 para('The narrow-neck RL transfer uses frictionless contact, unit depth, CPS4 elements with CPS3 transitions, C₁₀ = 0.130872 MPa and D₁ = 0.153846 MPa⁻¹. Mapping the upper neck to 6.78125 mm leaves the mouth nodes fixed. The implicit dynamic HHT parameter is −0.05. The maximum step and field output interval are 0.02 s. Ramps to 24.2 mm last 12 and 24 s, followed by 1- and 2-s holds. The last positive-contact frame before three consecutive frames below 10⁻⁸ N defines the release bracket (Figure S18).',206)
 para('The explicit simulations of the printed end-exchange specimens in Figure 3 use a separate fixture geometry and loading protocol. Their time-dependent head displacements are compared at the prescribed normalized travel. The dynamic transfer runs and stationary event calculations above answer different questions.')
 head('S9. Transforming the complete boundary-value problem')
 para('Transform the beam geometry, local frames, contact normals, loading and observer together. Reflection in the axial line reverses signed transverse displacements. Reflection across the horizontal midline exchanges the sites. For equivalent ends, a half-turn and a horizontal reflection also exchange the lower and upper units. Sections with unequal fixed ends retain only site-preserving operations.',235)
 eq([249]);eq([266]);eq([239])
 para('The four fixed-point counts sum to 24 (16, 0, 4 and 4), giving six classes among sixteen ordered placements. With fixed unequal ends the two admissible operations give eight classes. Equation (10) of the main text gives the same energy and gap covariance for the assembled geometry.')
 head('S10. Calibration and scope of parameter transfer',True)
 para('Each family has a separate calibration. RR uses the 2/4- and 8/8-mm upper/lower neck geometries. The objective includes aperture thresholds of 0.02, 0.05 and 0.10, mouth motion, amplitudes and path completion. RL uses the 8/8- and 6/6-mm geometries with event-input and motion scales of 0.12 and 1.5 mm. Parameters stay fixed in each family’s width scan. The RR barrier amplitude reaches its lower bound, leaving its width poorly identified.',295)
 table(47,1,'Effective two-slit parameters used in the width studies.',[30,72,24,24,27])
 para('ηᵢ scales the CAD attachment offset, fᵢ scales the opening stiffness, and ρ enters the direct coupling as ρ√(k₁k₂). The root vectors remain fixed. The modulus scale is effective. In the separate three-slit fitting test, the four fitted TcBr trajectories improve, while held-out TrBc motion and unfitted forces worsen. The seven-kerf comparison gives opposing model and continuum trends at a common sustained 0.25-mm opening criterion.',296)
 head('S11. End exchange and rectangular necks')
 para('TrBc places the rectangular neck at the top and the crossbar at the base. TcBr exchanges them. The four printed specimens all open first at the lower slit. For rectangular necks the 17 × 17 width grid covers 2–10 mm in 0.5-mm steps, with complete histories classified at detectable opening Aᵢ = 0.05. At U = 6 mm, only stable occupied OC states enter the moment-rate comparison (Figures S5 and S7).',314)
 head('S12. Force endpoints and the experimental windows')
 para('The two RL upper-neck widths in Figure S11 preserve the sequence of releases and fold. Their later pre-event forces lie 6.39% above and 9.80% below their respective preceding levels. The narrow-neck continuum’s later pre-release force instead falls by 10.45% and 10.48% at the two rates (Figure S18). The two tests use different earlier events.',352)
 table(49,2,'Specimen 5 stage means from trapezoidal integration over jaw travel.',[43,45,45,44])
 head('S13. Assembly measurements and transformed records',True)
 para('Six measured specimens represent the six classes in Figure 6. Their source recording numbers are A = 11, B = 17, C = 8, D = 5, E = 2 and F = 14. The ten other records transform the measured site labels by the stated symmetry and retain the same input and time coordinates. Paired changes in classes A and D occur within adjacent 30-frame/s images, which leave within-pair order unresolved (Figure S13).',427)
 para('The C0 continuum independently solves all sixteen placements with 100-mm height, 8-mm width, 0.30-mm gap and 10-mm depth. End exchange requires the corresponding reaction boundary. Its maximum residuals are 7.94 × 10⁻⁵ and 6.40 × 10⁻⁴ N for A and B (Figure S14). The 0.577% within-class RMS in Figure 6c is a separate numerical cohort.')
 head('S14. Five-slit position, stiffness and stage verification')
 para('The 80 × 10 × 16-mm core has fixed ends, a 0.191-mm kerf, a 0.579-mm root-hole radius and a 1.021-mm remaining ligament. The common effective local laws use k = 0.000476843, kα,ref = 0.338226, η = 1.37285, ρ = 0.185225, βV = 1.45488, ω₀ = 0.0169191 and modulus scale 0.00313467 in the registered units. Stations are [16, y₂, 40, y₄, 64] mm. Starting from stable CCCCC at Ucore = 4 mm, the model follows each branch to first release or 18 mm. The 27 × 27 position grid varies y₂ from 17.6 to 38.4 mm and y₄ from 41.6 to 62.4 mm in 0.8-mm steps.',384)
 para('kα₂/kα,ref multiplies the root-to-carrier relative-rotation energy at slit 2. At y₄ = 59.2 mm, seven local y₂ values span 33.6–36 mm. Four exhibit a finite CCOOC interval, from 0.903 to 3.548 mm. Step halving preserves the seven itineraries with largest paired event-input difference 1.44 × 10⁻¹⁰ mm (Figures S16 and S17).',397)
 head('S15. Interface constraints in connected units')
 para('In series, two units share interface translation and rotation. Imposing the complete isolated interface history reproduces 111 isolated states to 7.46 × 10⁻¹⁴ mm. The passive series connection redistributes shortening and suppresses the upper-mouth return over the tested stroke (Figure S15).',405)
 head('S16. Specimens, force recording and optical tracking')
 para('TPU 95A specimens were printed with their slit gaps. The five-slit silicone cores were cast with molded root holes and cut from the side after curing. An MTS C45 measured machine travel and force at approximately 15 Hz. Inferred crosshead speeds were 20 mm/min for three- and four-slit specimens and 10 mm/min for five-slit silicone. One specimen was tested per layout. The speed was unavailable for the four end-exchange specimens.',417)
 para('Front-view five-slit videos were synchronized with machine travel. Each ink mark was located at six verified positions, after subtracting lower-grip translation. The error bars measure registration and picking sensitivity. Five-sample medians on each side of a detected force drop estimate experimental endpoint forces. Specimen 3 supplies the crossing, and specimen 5 supplies Table S2. The two-slit motion and force records used separate clocks.',419)
 for key in keep:
  n=num(key);head(f'Figure S{n}'+(' (continued)' if key=='S16b' else '')+'. '+titles[n-1],True,lvl=1)
  p=d.add_paragraph();capture_image(p,art(key),178,198 if key in ['S18c','S07b'] else 207)
  source=next(r for r in sirows if r['figure_page']==key);cp=d.add_paragraph(style='Caption');revision(cp,caption(key),source['old_caption']);compact(cp,10);cp.paragraph_format.keep_together=True
  note(d,cp,english_notes[n-1]+'\n\nNovember 29 caption before revision\n'+source['old_caption'])
  if key=='S01b':para('On the RL upper-mouth path the threshold is 4.708954 mm. The saved endpoints bracketing the forward crossing are 4.659575 and 4.758333 mm, a symmetric margin of 49.379 μm. This is a computed displacement margin. The robotic fingertip in Figure 1 is a proposed application.',299)
  if key=='S18c':para('At wT = 6.78125 mm, the 12-s lower/upper pre-release reactions are 0.082948/0.074277 N. At 24 s they are 0.082971/0.074273 N. The continuum retains upper-mouth return. The reduced-model event pair compares the fold to upper release.')
 save(d,'02_Supporting_Information_Ju_Blue_Revision.docx');(T/'SI_equations.json').write_text(json.dumps(eqorig,indent=2,ensure_ascii=False),'utf8')
if __name__=='__main__':standalone()

