from pathlib import Path
import sys,shutil,ast
sys.path.insert(0,str(Path(__file__).parent));from plot_support import *
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap,LinearSegmentedColormap
BASE=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Ju29b_Revision_20261129')
code=(BASE/'Code/build_figures.py').read_text(encoding='utf-8')
(O/'_tmp/SI').mkdir(exist_ok=True)
shutil.copy2(BASE/'_tmp/SI/image40.png',O/'_tmp/SI/image40.png')
# The previous raster originals remain source evidence; analytical panels are re-exported.
def no(*args,**kwargs):pass
save_state=no
row2=no
original_combine=combine
combine=no
def jf(s):return next((J/"Data").glob("*_"+s))
CAPP=[]
import plot_support as support
_uncached_export=support.export
SHARED={}
def cached_export(f,key,w,h,record=None):
 if key in ['pretilt_compare','pretilt_shift','rateRR','rateRL']:
  for lg in list(f.legends):
   if key in ['pretilt_compare','rateRL']:SHARED[key]=(lg.legend_handles,[t.get_text() for t in lg.get_texts()])
   lg.remove()
  for a in f.axes:
   if a.get_visible() and a.axison:a.set_position([.21,.19,.73,.70])
  return _uncached_export(f,key,w,h,record)
 if key in ['relax_fields','partition5','partition10','kinkmap','kink_height']:
  return _uncached_export(f,key,w,h,record)
 if (P/(key+'.png')).exists() and (P/(key+'.pdf')).exists():
  PANELS[key]={'w':w,'h':h,**(record or {})};plt.close(f);return key
 return _uncached_export(f,key,w,h,record)
support.export=cached_export
export=cached_export

def plate(n,title,ps,cap,context,at,layout=None,letters=True,old=[]):
 key=f'Figure_S{n:02d}';original_combine(key,title,ps,layout=layout,letters=letters)
 FIGS[-1].update(number=n,caption=cap,context=context,insert_before=at,old=old)
 (O/'Evidence/partial_manifest.json').write_text(json.dumps(FIGS,ensure_ascii=False,indent=2),encoding='utf-8');print('FINAL',n,title,flush=True)
def N(n,i,key,h=79,w=82,**kw):return native(n,i,key,h=h,w=w,**kw)
def lbl(x=None,y=None):
 def fix(f,aa):
  if x is not None:aa[0].set_xlabel(x)
  if y is not None:aa[0].set_ylabel(y)
 return fix
# 1-2. Explicitly restore both earlier figures. Their source is preserved verbatim.
a=raster(OLD/'Figures/geometry.png','restored_geometry',166)
plate(1,'Reference geometry and measured quantities',[a],
'The restored reference plate defines the RR and RL spans, terminal necks, five-slit positions, section dimensions and mouth observers. All stated dimensions are in millimetres. The two-slit outlines come from the registered input meshes; the enlarged slit detail and the five-slit diagram define variables.',
'This is the geometric reference for Main Figures 2 and 4 and Sections S1–S3. The width sweep changes terminal necks; the five-slit position study uses a separate 80-mm core. The schematics define variables and are not additional simulated configurations.', 'S2 ',letters=False,old=['restored old S1'])
a=raster(OLD/'Figures/kinematics.png','restored_kinematics',166)
plate(2,'Finite lip and carrier kinematics',[a],
'The restored lip construction gives the attachment C, root S and mouth R, and separates the two lip rotations from the carrier rotation. The lower construction integrates the material director to recover the compatible carrier centreline.',
'This construction supplies the coordinates and compatibility relations used in Main Figure 2. Sections S1–S3 retain the finite-rotation derivation; the corresponding root and interaction tests are Figures S3 and S4.', 'S3 ',letters=False,old=['restored old S2'])
# 3. Remove repeated reference geometry; retain only the root diagnostics.
plate(3,'Curvature and energy of recovered equilibria',[
 N('SI_01',[6],'roots_curvature',fix=lbl(y='Curvature (scaled)')),
 N('SI_01',[7],'roots_energy',fix=lbl(y='Energy (scaled)'))],
'(a) Minimum admissible curvature of the recovered RR and RL roots at U = 20 mm; values retain the original scaling by 10⁵ mm⁻². (b) Stored energy of those same roots, with the source scaling 10³Π/E*. Root labels and admissibility classes match Main Figure 2f,g.',
'Main Figure 2 shows branch positions and sections. These two diagnostics establish why geometrically distinct roots have different energetic status. The recovered roots are not asserted to form a complete global catalogue.', 'S5 ',old=[1])
# 4. Exactly the requested surviving carrier panels, paired with interaction.
ps=[N('Figure_S02',[i],f'int{i}',legend=[0,1,2,3],labels=['Total','Energy','Constraint','Local'],title=ar,fix=lbl('$U$ (mm)','Interaction (scaled)')) for i,ar in enumerate(['RR','RL'])]
ps += [N('SI_S7_continued_carrier_control',[i],f'carrier{i}',legend='global',labels=['Full','One element','No curvature'],fix=lbl('$U$ (mm)','Normalized moment' if i==0 else '$x_2$ (mm)')) for i in [0,1]]
plate(4,'Shared deformation and slit interaction',ps,
'(a,b) RR and RL relaxed interaction K₁₂, multiplied by 10⁴, resolved into energy-Hessian and constraint-curvature terms, with the direct local term as a reference. (c,d) Upper contact moment and upper-mouth motion for the full RL carrier, one curved element per span, and suppressed carrier curvature. The local slit laws and the 8/8-mm necks are fixed. The reference moment is the maximum upper contact moment on the full RL path over U = 0–24.2 mm.',
'This is the controlled mechanical test behind Main Figure 4d: changing the permitted carrier deformation changes the contact loading even when local slit laws are fixed. Section S5 derives the condensed interaction; Section S9.3 defines the curvature restriction. A single interaction entry is not a criterion for finite-event order.', 'S6 ',old=[2,'3ab'])
def fieldfix(f,aa):
 aa[0].set_position([.025,.22,.95,.73]);aa[1].set_position([.21,.16,.58,.022]);aa[1].set_xlabel('')
 f.text(.5,.018,'Energy rate',ha='center',fontsize=11)
 for t in aa[0].texts:
  if 'B1' in t.get_text():t.set_text('B1')
  elif 'B2' in t.get_text():t.set_text('B2')
 aa[1].set_xticks([-10,0,10])
# 5. One field plate and one exact energy channel; remove redundant decomposition curves.
plate(5,'Continuum opening relaxation and conditional energy',[
 N('S5_fields',[0,1],'relax_fields',geometry=True,legend=False,fix=fieldfix),
 N('S5_tangent',[0],'relax_tangent',fix=lbl('$U$ (mm)','Tangent (mN/mm)')),
 N('SI_13',[0],'energy2_shapes',geometry=True),
 N('SI_13',[1],'energy2',fix=lbl(y='Energy (nJ)'))],
'(a) Original continuum energy-rate fields at B1 (U = 12.871 mm) and B2 (U = 13.024 mm); the symmetric-log colour scale represents dψ/dU in mN mm⁻³. (b) Axial tangent with openings free or constrained. (c,d) The original two-slit RL conditional sections A, S and B and their energy channel. A and B are minima along the channel and S is the intervening saddle. The states in c are registered to d; they are a separate calculation from the rate fields in a.',
'This supports the force–energy interpretation of Main Figure 5b–g. Releasing internal opening coordinates reduces the relaxed axial tangent, while a finite barrier and the energy difference between minima remain distinct quantities. Sections S6–S8 give the stability and energy definitions. The RRR and RLLR extensions are not part of the Main symmetry evidence.', 'S9.',old=['10ab',11])
# 6. Reflow the actual saved cells onto a square grid. Never rotate specimen shapes.
im=Image.open(BASE/'Figures/Figure_S29.png').convert('RGB')
# Crop registered cell rectangles from the original complete-unit catalogue.
xs=[.168,.408,.648,.888];ys=[.12,.338,.556,.775];cw=.109;ch=.205
f=plt.figure(figsize=(166/25.4,150/25.4))
for row in range(4):
 for col in range(4):
  box=(round(xs[col]*im.width),round(ys[row]*im.height),round((xs[col]+cw)*im.width),round((ys[row]+ch)*im.height))
  cell=im.crop(box);a=f.add_axes([.115+col*.216,.065+(3-row)*.221,.205,.21]);a.imshow(cell);a.axis('off')
for i,t in enumerate(['e','R₂','mᵥ','mₕ']):
 f.text(.2175+i*.216,.976,t,ha='center',va='top',fontsize=12);f.text(.058,.17+(3-i)*.221,t,ha='center',va='center',fontsize=12)
a=export(f,'rr_matrix',166,150)
plate(6,'RR unit placements',[a],
'Rows specify the lower-unit placement and columns the upper-unit placement. Identity e, half-turn R₂, vertical reflection mᵥ and horizontal reflection mₕ generate the sixteen ordered placements. The letter in each cell identifies its equivalence class. Original section shapes are retained.',
'The grid visualizes the action derived in Section S9.B. It classifies complete boundary-value problems; it is not a set of sixteen independent experiments. Cell centres and borders are aligned. Inclination within an individual section is part of that section geometry.', 'S9.3',letters=False,old=[29])
# 7. Keep width/depth mechanism as a compact model control, not another Main result.
plate(7,'One-slit width and cut-depth control',[
 N('Figure_01_Geometry_Normalized',[2,3,4],'single_fields',h=85,geometry=True,legend=False),
 N('Figure_01_Geometry_Normalized',[0],'single_map',h=85,legend='global',labels=['Smooth opening','Release then snap','Unstable release'],fix=lbl('Width ratio','Depth ratio'))],
'(a) Original continuum sections and displacement fields for the one-slit control. (b) The saved width–cut-depth parameter map, with its original sampled branches and regimes. The axes are W/H and S/W, where W is body width, H is height and S is slit depth. The field colour is normalized lateral displacement.',
'This control tests the local opening law used by the finite-kinematics model in Main Figure 2. It varies body width and slit depth, whereas Main Figure 4 varies end necks. It therefore belongs with model validation, not with the experimental force histories. Additional single-path stress, gap and energy traces have been removed.', 'S10.3',old=[18])
# 8. Recover both the map and its height cut from the original model.
D=O/'Data/kink_original';dd=csv(D/'analytical_switch_horizon_audit_to_40pct.csv');anchors=csv(D/'FE_anchor_traceability.csv')
f,a=empty('kinkmap',h=83);xs=np.sort(dd.physical_kink_x_mm.unique());ys=np.sort(dd.physical_kink_y_mm.unique())
classes=list(dd.horizon_class.unique());names=['release_within_FE_window_le_0p08','release_only_in_analytical_extrapolation_0p08_to_0p40','no_analytical_release_found_through_0p40','centered_reference_unclassified']
zz=dd.assign(code=dd.horizon_class.map(dict(zip(names,range(4))))).pivot(index='physical_kink_y_mm',columns='physical_kink_x_mm',values='code').reindex(index=ys,columns=xs).to_numpy()
cols=[TEAL,GOLD,'#deded8','#faf6e9'];a.pcolormesh(xs,ys,zz,shading='nearest',cmap=ListedColormap(cols),vmin=-.5,vmax=3.5)
a.axvline(0,c=INK,ls='--',lw=1);a.axvline(-4.374433,c=INK,ls=':',lw=1);a.axhline(0,c=GRAY,lw=.8)
for r in anchors.itertuples():
 marker='o' if r.objective_FE_outcome=='tip_reopens' else '^' if 'flares' in r.objective_FE_outcome else 'X'
 a.plot(r.physical_kink_x_mm,r.physical_kink_y_mm,marker,c=GOLD if marker=='^' else WINE if marker=='X' else INK,mec='white',ms=6)
 off=(-17,-3) if r.FE_ID=='F3' else (6,-7) if r.FE_ID=='F4' else (5,2)
 a.annotate(r.FE_ID,(r.physical_kink_x_mm,r.physical_kink_y_mm),xytext=off,textcoords='offset points',fontsize=10)
a.set(xlabel='$x_k$ (mm)',ylabel='$y_k$ (mm)',xlim=(-11.25,11.25),ylim=(-22.5,26.8));a.set_xticks([-10,0,10]);a.set_yticks([-20,0,20]);a.set_position([.21,.24,.72,.69]);f.legend([Patch(fc=x) for x in cols],['By 8%','8–40%','None to 40%','Reference'],loc='lower center',ncol=2,fontsize=10)
ps=[export(f,'kinkmap',82,83)]
f,a=empty('kink_height',h=83);height=csv(O/'Data/kink_height_recomputed.csv');a.plot(height.y_k,height.epsilon,c=INK,label='Model');a.axhline(.08,c=GRAY,ls='--');a.set(xlabel='$y_k$ (mm)',ylabel='Release strain',xlim=(-20,25.5),ylim=(0,.115))
for r in anchors[anchors.physical_kink_x_mm<0].itertuples():
 marker='o' if r.objective_FE_outcome=='tip_reopens' else '^' if 'flares' in r.objective_FE_outcome else 'X';a.plot(r.physical_kink_y_mm,r.objective_event_epsilon_or_horizon,marker,c=GOLD if marker=='^' else WINE if marker=='X' else TEAL,ms=6)
 a.annotate(r.FE_ID,(r.physical_kink_y_mm,r.objective_event_epsilon_or_horizon),xytext=(-17,5) if r.FE_ID=='F3' else (-14,-15) if r.FE_ID=='F4' else (3,-13),textcoords='offset points',fontsize=10)
ps.append(export(f,'kink_height',82,83))
SPL=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-7-15\17_theta12_coarse_kink_xy_objective_Abaqus_20260719')
for yy in [5,10]:
 f,a=empty('partition'+str(yy),h=83);a.set_position([.18,.26,.63,.65]);b=a.twinx()
 for suffix,col,ls,ky,lab in [('theta3_reachable',TEAL,'-','theta','Collective'),('theta12_reachable',WINE,'--','Theta','Split-angle')]:
  z=csv(SPL/'tables'/f'yplus{yy:02d}_kink_left_{suffix}.csv');z=z[z.ok.astype(str).str.lower()=='true'];a.plot(z.eps,z[ky],c=col,ls=ls,label=lab)
 z=csv(SPL/'fe_evidence'/f'yplus{yy:02d}_kink_left_objective_gap_timeseries.csv')
 for phase,ls in [('loading','-'),('unloading',':')]:
  q=z[z.phase==phase];b.plot(q.epsilon,q.tip_normal_opening_over_depth,c=GOLD,ls=ls,label='FE '+('load' if phase=='loading' else 'unload'))
 a.set(xlabel='Strain',ylabel='$Θ$ (rad)',xlim=(0,.1));b.set_ylabel('Tip opening');hh,ll=a.get_legend_handles_labels();h2,l2=b.get_legend_handles_labels();f.legend(hh+h2,ll+l2,loc='lower center',ncol=2,fontsize=10);f.text(.22,.985,f'$y_k={yy}$ mm',va='top',fontsize=11)
 ps.append(export(f,'partition'+str(yy),82,83))
plate(8,'Kink position and the opening constraint',ps,
'(a) Original 90-point reduced-model map over x_k = −10 to 10 mm and y_k = −20 to 24.5 mm. Fill distinguishes release by 8%, release only at 8–40%, no release found to 40%, and the unclassified centred reference. Circles mark FEM tip reopening, the triangle mouth flare with a closed tip, and crosses closed tips. (b) Height sweep at x_k = −4.374433 mm, recomputed with the original model; the dashed line is the FEM loading horizon. F1–F4 are FEM observations or terminal horizons, not all release events. (c,d) Collective and constrained split-angle predictions at y_k = 5 and 10 mm. Model angle uses the left axis; objective FEM tip aperture divided by slit depth uses the right axis.',
'These one-slit controls test the admissible coordinates behind Main Figure 2, before interpreting interaction between two slits. The split-angle constraint changes the predicted path. Near the upper end, crossing the reduced release condition does not guarantee objective tip opening: F3 and F4 remain tip-closed. The 8–40% map extension is model-only. The full derivation distinguishes contact release, finite opening and instability.', 'S10.3',old=[20,21])
# 9. Signed pretilt with the genuine Abaqus field montage.
leg=Path(r'H:\OneDriveTemp\D2\Research\slide6\slit snapping writing\Data and codes\Si')
exec(code[code.index("pre=leg/"):code.index("# Real exported input meshes")])
# Re-export the plots with simple readable quantities, preserving source values.
pre=leg/'model/tilted_full_hessian_derivation_2026_06_23_explicit_calibration/jmps_calibration_pretilt_combined_20260723';dt=csv(pre/'jmps_calibration_pretilt_combined_source_data_20260723.csv')
f=plt.figure(figsize=(166/25.4,17/25.4));handles,labels=SHARED['pretilt_compare']
labels=[x.replace('FEM loading','FE load').replace('FEM unloading','FE unload').replace('Model','model') for x in labels]
f.legend(handles,labels,loc='center',ncol=3,fontsize=10,handlelength=1.7,columnspacing=1.5)
sharedpre=export(f,'legend_pretilt',166,17)
plate(9,'Signed pretilt and transfer of fitted parameters', ['pretilt_fields','pretilt_paths','pretilt_compare','pretilt_shift',sharedpre],
'(a) Original Abaqus fields for the opposed signed-pretilt controls. (b) Saved opening-angle paths for the stated pretilts. (c) Model and FEM paths at +5° and −5°, using the same fitted constitutive parameters. (d) The shifted-slit control at y = 5 mm. Solid and dotted FEM curves distinguish loading and unloading; model curves are dashed. The x coordinate is the original normalized lateral coordinate.',
'This comparison tests the signed reference geometry used in Main Figure 2. It belongs after the finite-rotation and unilateral-contact derivation: changing pretilt alters geometry and branch selection while the fitted local parameters are held fixed. Agreement here is distinct from calibration, and does not validate every multi-slit dynamic landing.', 'S10.3',layout=[(0,0,82,79),(84,0,82,79),(0,82,82,79),(84,82,82,79),(0,162,166,17)],old=[22])
# 10. Narrow-neck a,c and the complete RR/RL convergence force histories.
exec(code[code.index("fs={dt:"):code.index("# Additional measured observables")].replace("'$100 K/E_{int}$ (%)'","'Kinetic energy (%)'"))
f=plt.figure(figsize=(166/25.4,18/25.4));handles,labels=SHARED['rateRL']
labels=[x.replace('Third-mesh window','Third mesh').replace('α=0, coarse 24 s','Zero damping') for x in labels]
f.legend(handles,labels,loc='center',ncol=3,fontsize=10,handlelength=1.7,columnspacing=1.3)
sharedrate=export(f,'legend_rate',166,18)
plate(10,'Loading-rate and mesh checks',['narrow_force','narrow_energy','rateRR','rateRL',sharedrate],
'(a,b) Narrow-neck RL force and kinetic-to-internal-energy ratio (100 K/Eint) at 12- and 24-s loading times; the necks are 6.78125/8 mm. (c,d) Separately registered RR and RL core-clamped force histories for the archived rate and mesh controls. The RL panel also includes its third-mesh event window and zero-damping control. All oscillations are retained.',
'These checks qualify the FEM comparisons in Main Figures 2 and 4. The narrow-neck dynamic transients are not resolved into a unique equilibrium landing by slowing the loading. Panels c,d assess a different core-clamped registration and cannot be used to erase the discrepancy in a. Section S8 states the numerical protocol.', 'S11 ',layout=[(0,0,82,69),(84,0,82,69),(0,72,82,80),(84,72,82,80),(0,153,166,18)],old=['14ac',15])
# 11. End geometry and photos before the experimental comparison.
exec(code[code.index('# Original input-mesh'):code.index('pbase=')])
plate(11,'Physical end arrangements and grips',['physical_outlines','physical_photo1','physical_photo2'],
'(a) Original RR–TcBr, RR–TrBc, RL–TcBr and RL–TrBc outlines, retaining the rectangular and crossbar ends. (b,c) Original photographs of the grip arrangements. TcBr and TrBc exchange which physical end carries the crossbar.',
'This is the specimen and fixture reference for Main Figure 3. It precedes the comparison of the four measured head histories. The aperture overlays repeated from the Main comparison have been removed; this physical end exchange is distinct from the rectangular-neck sweep in Main Figure 4.', 'S11.1',layout=[(0,0,166,58),(0,61,82,79),(84,61,82,79)],old=[4])
# 12. Finite-event maps, distinct from the Main visible-aperture classification.
ps=[N('SI_itineraries_resolution_corrected',[i],f'positionmap{i}',h=83,legend=False,title='RR' if i==2 else 'RL',fix=lbl('$s$ (mm)','$w_T$ (mm)')) for i in [2,3]]
f=load('SI_itineraries_resolution_corrected');lg=f.legends[0];ff=plt.figure(figsize=(166/25.4,50/25.4));ff.legend(lg.legend_handles,[t.get_text().replace('0 registered finite events\nin tested range','No finite event') for t in lg.get_texts()],loc='center',ncol=2,fontsize=10);plt.close(f);ps.append(export(ff,'legend_position_events',166,50))
plate(12,'Finite-event sequences under neck and position changes',ps,
'(a,b) RR and RL finite-event sequences as the lower module is shifted and the upper neck width is varied. The lower neck is fixed at 10 mm. The fixed reference profiles and slit positions are defined in Figure S1; s is the lower-module shift relative to that reference. R₁ and R₂ denote finite events at contact release; L with its contact-state subscript denotes a finite event associated with loss of branch stability. Unresolved histories are marked separately.',
'This directly supplements Main Figure 4a,b. The Main maps classify visible aperture crossings; these maps classify finite equilibrium events. The two classifications answer different questions. Sections S6 and S11 define the event registration and contact words. No additional geometry family is introduced.', 'S11.3',layout=[(0,0,82,83),(84,0,82,83),(0,86,166,50)],old=[7])
# 13. Keep the useful sweeps; remove repeat geometry and low-information singleton plots.
ps=[N('SI6a_all_nine_stress_input',[0],'lower_all',h=78,legend='global',fix=lbl('$U/H$','Normalized stress')),
 N('SI6b_aperture_onsets_and_finite_events',[0],'lower_onsets',h=78,labels=['Lower onset','Upper onset','Finite event'],fix=lbl('Neck ratio','Normalized input')),
 N('S16_complete_recovery_series',[0],'upper_forces',w=166,h=71,fix=lbl('$U$ (mm)','Normalized force'))]
plate(13,'Neck width and force recovery',ps,
'(a) Complete nine-width lower-neck stress sweep. (b) Aperture-onset and finite-event inputs for the same series. (c) Five complete RL force paths as the upper neck varies from 6.78125 to 8 mm at lower-neck width 8 mm. Force in c retains the source normalization 10⁴P/E*, with units mm⁻¹; the legend gives upper-neck width in mm.',
'Panels a,b extend the three selected widths in Main Figure 5h,i. Panel c addresses recovery between consecutive force drops: the five net-recovery ratios are 1.811, 1.609, 1.317, 0.936 and −0.030 in increasing-width order. Equality lies between 6.875 and 7 mm. This is a comparison of pre-event force levels, distinct from stage means. Geometry is shared with Main Figure 4 and Figure S1.', 'S12.4',layout=[(0,0,82,78),(84,0,82,78),(0,81,166,71)],old=['8ab','9b'])
# 14. Keep original profiles and three uniform-law maps together.
shutil.copy2(BASE/'_tmp/panels/five_reference.png',P/'five_reference.png');shutil.copy2(BASE/'_tmp/panels/five_reference.pdf',P/'five_reference.pdf');PANELS['five_reference']={'w':82,'h':73}
ps=['five_reference']+[N('M7_site_'+ar,[0],'site_'+ar,h=73,legend=False,title=ar,fix=lbl('$y_2/L$','$y_4/L$')) for ar in ['RLRLR','RRLRR','RRRRR']]
f=load('M7_site_RLRLR');co=f.axes[0].collections[0].get_cmap().colors;plt.close(f);lab=['S1','S2','S3','S4','S5','Simultaneous','No release','No start'];hh=[Patch(fc=co[i]) for i in [0,1,2,3,4,5,7,8]]
f=plt.figure(figsize=(166/25.4,17/25.4));f.legend(hh,lab,loc='center',ncol=4,fontsize=10);lp=export(f,'legend_sites',166,17)
plate(14,'Five-slit positions at identical local laws',ps+[lp],
'(a) Original model profiles for RLRLR, RRLRR and RRRRR; slits run from S1 at the bottom to S5 at the top. The 80-mm core has slit positions [16, y₂, 40, y₄, 64] mm. (b–d) First-release site in 729 sampled position pairs per architecture. All local laws are identical, r = 1. Each design starts from its own admissible all-closed state at U = 4 mm and is followed to 18 mm.',
'This extends the shared-carrier mechanism in Main Figure 2: changing positions changes the competing contact moments without changing the local slit laws. The result is a site-selection map, not a monotonic release-time law. The prepared-state model is not fitted to the silicone specimens in Main Figure 5. Section S14 gives the event and stability derivations.', 'S14.2',layout=[(0,0,82,73),(84,0,82,73),(0,76,82,73),(84,76,82,73),(0,150,166,17)],old=[25])
# 15. Replace the three repeated four-panel matching plates by common cuts.
ps=[N('S4_slice_'+ar,[0],'slice_'+ar,h=76,legend=False,title=ar,fix=lbl('$y_2/L$','$r$')) for ar in ['RLRLR','RRLRR','RRRRR']]
allrows=csv(Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Redesign_20261129\Data\five_slit_all_solved_samples.csv'));f,a=empty('matching_inputs',h=76);summ=[]
for ar,col,mk in [('RLRLR',TEAL,'o'),('RRLRR',WINE,'s'),('RRRRR',GOLD,'^')]:
 z=allrows[(allrows.arch==ar)&(allrows.target==2)&np.isclose(allrows.y4,59.2)&np.isclose(allrows.y2,32.8)].drop_duplicates('alpha_ratio').sort_values('alpha_ratio');good=z.status=='release';y=z.Uc.where(good,np.nan)
 a.plot(z.alpha_ratio,y,c=col,marker=mk,ms=3.5,label=ar);a.plot(z.loc[~good,'alpha_ratio'],np.full((~good).sum(),19),linestyle='',marker='x',c=col,ms=4)
 summ.append({'arch':ar,'n':len(z),'events':int(good.sum()),'Uc_min':float(z.loc[good,'Uc'].min()),'Uc_max':float(z.loc[good,'Uc'].max()),'first_sites':z.loc[good,'first'].unique().tolist()})
a.axhline(18,c=GRAY,ls=':',lw=1);a.set(xscale='log',xlabel='$r$',ylabel='$U_c$ (mm)',ylim=(3,20));a.set_position([17/82,15/76,59/82,52/76]);a.legend(loc='upper right',ncol=1,fontsize=10,frameon=True,facecolor='white',edgecolor='none',framealpha=.95);ps.append(export(f,'matching_inputs',82,76))
plate(15,'Position and local rotational stiffness',ps+[lp],
'(a–c) First-release site versus y₂/L and the S2 rotational-matching ratio r, at y₄ = 59.2 mm, for the three geometries in Figure S14a. (d) Release input at y₂ = 32.8 mm and y₄ = 59.2 mm. Colour and marker shape in d identify architecture; crosses above the 18-mm limit denote no admissible prepared start. Maps use the same site colours as Figure S14. Lines connect solved samples only.',
'Comparing these common cuts with the r = 1 maps separates a positional intervention from a local-stiffness intervention. The ratio scales the S2 root-to-carrier rotational-matching coefficient; it is not a geometric thickness. Site changes make a single monotonic trend inappropriate. Section S14 derives the event condition and explains why first release alone does not guarantee a stable intermediate stage.', 'S14.3',layout=[(0,0,82,76),(84,0,82,76),(0,79,82,76),(84,79,82,76),(0,156,166,17)],old=[26,27,28])
(O/'Evidence/matching_summary.json').write_text(json.dumps(summ,indent=2),encoding='utf-8')
# 16. Actual mesh extremes, matched line colours, and explicit neck/gap legends.
gcols=['#087984','#9b3f70','#b56b18'];gforce=['#087984','#527ea5','#9b3f70','#b56b18']
def meshfix(f,aa):
 for t in list(f.texts):t.remove()
 for j,a in enumerate(aa):
  f.text((j+.5)/2,.99,['$g_0=0.03$ mm','$g_0=0.24$ mm'][j],ha='center',va='top',color=[gforce[0],gforce[3]][j],fontsize=10)
ps=[N('SI_32_revised',[6,9],'gap_meshes',h=80,geometry=True,legend=False,fix=meshfix)]
def gapfix(kind):
 def fix(f,aa):
  a=aa[0];lines=[l for l in a.lines if len(l.get_xdata())>3]
  for i,l in enumerate(lines):l.set_color((gforce if kind=='force' else gcols)[i]);l.set_marker(['o','s','^','D'][i]);l.set_markevery(max(1,len(l.get_xdata())//9));l.set_markersize(3.3)
  if kind=='force':a.set(xlabel='$U$ (mm)',ylabel='Normalized force');labels=['0.03 mm','0.06 mm','0.12 mm','0.24 mm']
  else:a.set(xlabel='$g_0$ (mm)',ylabel='$U_c$ (mm)' if kind=='event' else 'Normalized tangent');labels=['1.92 mm','2.56 mm','3.20 mm']
  for lg in list(f.legends):lg.remove()
  a.set_position([.21,.24,.73,.67]);f.legend(lines,labels,loc='lower center',ncol=2,fontsize=10,title='$g_0$' if kind=='force' else '$w_n$')
 return fix
for idx,key,kind in [(1,'gap_event','event'),(2,'gap_force','force'),(3,'gap_tangent','tangent')]:ps.append(N('SI_32_revised',[idx],key,h=80,legend=False,fix=gapfix(kind)))
plate(16,'Initial gap and three-slit release',ps,
'(a) Actual exported input meshes at the two extreme gaps, 0.03 and 0.24 mm. (b) S2 event input versus initial gap for neck widths 1.92, 2.56 and 3.20 mm. Colours and markers in b,d identify neck width. (c) Force paths at the fixed reference neck width; colours identify the four labelled gaps and match the mesh labels at the extremes. Force is divided by the original reference force. (d) Post-event tangent divided by pre-event force, in mm⁻¹. All saved designs retain the S2 event and the COC destination.',
'This complements the unilateral-contact derivation underlying Main Figure 2 and tests an independent three-slit LLL geometry. Gap changes both the reference geometry and the contact bound. Section S16.1 differentiates the equilibrium and release equations with respect to gap; the same sensitivity need not determine the post-event tangent. The geometry–curve key is explicit so gap and neck width are not conflated.', 'S16.2',old=[23,24])
(O/'Evidence/final_manifest.json').write_text(json.dumps(FIGS,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/panel_manifest.json').write_text(json.dumps(PANELS,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/sources.json').write_text(json.dumps(SOURCE,ensure_ascii=False,indent=2),encoding='utf-8')
for start in range(0,len(FIGS),4):
 out=Image.new('RGB',(2000,2100),'white');dr=ImageDraw.Draw(out)
 for j,z in enumerate(FIGS[start:start+4]):
  im=Image.open(z['file']).convert('RGB');im.thumbnail((970,980));x=j%2*1000;y=j//2*1050;out.paste(im,(x+(1000-im.width)//2,y+45));dr.text((x+10,y+5),f'S{z["number"]} '+z['title'],font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20),fill='black')
 out.save(O/'_tmp'/f'contact_{start//4+1}.jpg',quality=94)
print('COMPLETE',len(FIGS))
