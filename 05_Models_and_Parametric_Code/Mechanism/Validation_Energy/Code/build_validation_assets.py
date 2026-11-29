from pathlib import Path
import os,sys,json,hashlib,shutil
OUT=Path(r'F:\CodexOutputs\日常小问题\Claude_Review_Implemented_20261112\Analysis\Validation_Energy')
for p in [OUT/'Code',OUT/'Data',OUT/'Figures',OUT/'Writing',OUT/'Sources']:
 p.mkdir(parents=True,exist_ok=True)
os.environ['MPLCONFIGDIR']=str(OUT/'Code/mpl')
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':11,'axes.titlesize':11,'legend.fontsize':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','axes.linewidth':.7,'mathtext.fontset':'stix'})
BASE=Path(r'F:\CodexOutputs\Slit_Geometry_Transition_Maps_20261103\later')
REC=[]
def freeze(p,stem=None):
 p=Path(p);dst=OUT/'Sources'/(stem or p.name);shutil.copy2(p,dst)
 REC.append(dict(source=str(p),copy=str(dst),sha256=hashlib.sha256(p.read_bytes()).hexdigest()));return dst
def js(path,obj):
 Path(path).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
def save(fig,name):
 for ext in ['png','pdf','svg']:fig.savefig(OUT/'Figures'/(name+'.'+ext),dpi=400,bbox_inches='tight',pad_inches=.08)
 plt.close(fig)
def label(ax,s):ax.text(-.13,1.05,s,transform=ax.transAxes,fontweight='bold',fontsize=13)

I=pd.read_csv(freeze(BASE/'force_intervals.csv'));S=pd.read_csv(freeze(BASE/'path_sources.csv'))
q=I[(I.plane=='width')&(I.architecture=='RL')&(I.wB_mm==8)&(I.native_event_signature=='R1>L_OC>R2')&(I.first_order==2)].sort_values('wT_mm').copy()
series=[];events=[];paths={}
for rec in q.to_dict('records'):
 p=Path(S[S.sample_id==rec['sample_id']].iloc[0].path);d=pd.read_csv(freeze(p));paths[rec['wT_mm']]=d
 pre=d[d.sample_role=='event_before'].reset_index(drop=True);post=d[d.sample_role=='event_after'].reset_index(drop=True)
 ev=[]
 for a,b in zip(pre.to_dict('records'),post.to_dict('records')):
  qa=np.fromstring(a['q'],sep=';');qb=np.fromstring(b['q'],sep=';');dq=float(np.linalg.norm(qb-qa))
  if dq<1e-5:continue
  ev.append(dict(wT_mm=rec['wT_mm'],event=len(ev)+1,U_mm=a['U'],chart_before=a['chart'],chart_after=b['chart'],P_pre=a['reaction_model'],P_post=b['reaction_model'],energy_pre=a['energy'],energy_post=b['energy'],delta_x1_mm=b['x1']-a['x1'],delta_x2_mm=b['x2']-a['x2'],x2_before=a['x2'],x2_after=b['x2'],A1_pre=a['A1'],A1_post=b['A1'],A2_pre=a['A2'],A2_post=b['A2'],lambda_before=a['lambda_min'],lambda_after=b['lambda_min'],kkt_before=a['kkt'],kkt_after=b['kkt'],q_before=a['q'],q_after=b['q'],source=str(p)))
 assert len(ev)==3,ev
 events.extend(ev);mid,last=ev[1:];D=mid['P_pre']-mid['P_post'];C=last['P_pre']-mid['P_post'];ratio=C/D
 assert abs(ratio-rec['B_over_D_previous'])<1e-8
 series.append(dict(wT_mm=rec['wT_mm'],wB_mm=8.,itinerary='release1 > fold_OC > release2',U2_mm=mid['U_mm'],U3_mm=last['U_mm'],P2_pre=mid['P_pre'],P2_post=mid['P_post'],P3_pre=last['P_pre'],P3_post=last['P_post'],D2=D,C2=C,C2_over_D2=ratio,peak_difference=last['P_pre']-mid['P_pre'],peak_difference_percent=100*(last['P_pre']/mid['P_pre']-1),upper_force_drop_percent=100*(last['P_pre']-last['P_post'])/last['P_pre'],upper_x2_before=last['x2_before'],upper_x2_after=last['x2_after'],upper_dx2=last['delta_x2_mm'],upper_sign_reversal=bool(last['x2_before']>0>last['x2_after']),max_KKT=float(d.kkt.max()),all_admissible=bool(d.admissible.all()),source=str(p)))
df=pd.DataFrame(series);df.to_csv(OUT/'Data/recovery_complete_effect_sizes.csv',index=False)
ev=pd.DataFrame(events);ev.to_csv(OUT/'Data/recovery_events.csv',index=False)
T=pd.read_csv(freeze(BASE/'recovery_root_track.csv'));root=json.loads(freeze(BASE/'recovery_root.json').read_text());sens=json.loads(freeze(BASE/'recovery_local_sensitivity.json').read_text())
freeze(BASE/'recovery_local_track.csv');freeze(BASE/'refine_width.py')

colors={6.78125:'#217C87',6.8125:'#53A494',6.875:'#978BB8',7.:'#BA6945',8.:'#923F64'}
# Main-ready paired response: all axes shared across designs, all recorded states preserved.
fig,axs=plt.subplots(1,3,figsize=(10.9,3.1));fig.subplots_adjust(left=.065,right=.985,bottom=.22,top=.87,wspace=.36)
for w in [6.78125,8.]:
 d=paths[w];c=colors[w];lab=r'$w_T$ = '+str(w)+' mm'
 axs[0].plot(d.U,d.reaction_model*1e4,c=c,lw=1.6,label=lab)
 rr=ev[ev.wT_mm==w]
 axs[0].scatter(rr.U_mm,rr.P_pre*1e4,c='white',s=21,edgecolor=c,zorder=4)
 axs[0].scatter(rr.U_mm,rr.P_post*1e4,c=c,s=14,zorder=4)
 for e in rr.to_dict('records'):
  if e['event']>=2:axs[0].annotate(str(e['event']),xy=(e['U_mm'],e['P_pre']*1e4),xytext=(3,4 if w==6.78125 else -13),textcoords='offset points',color=c,fontsize=9)
 axs[1].plot(d.U,d.x2,c=c,lw=1.6)
 axs[1].scatter(rr.iloc[-1].U_mm,rr.iloc[-1].x2_before,c='white',s=22,edgecolor=c,zorder=4)
 axs[1].scatter(rr.iloc[-1].U_mm,rr.iloc[-1].x2_after,c=c,s=15,zorder=4)
 s=df[df.wT_mm==w].iloc[0]
 axs[2].plot([0,1,2],[s.P2_pre,s.P2_post,s.P3_pre]/np.array([s.P2_pre]*3),'o-',c=c,lw=1.5,ms=4)
 axs[2].text(2.04,s.P3_pre/s.P2_pre,f'{s.peak_difference_percent:+.2f}%',color=c,fontsize=9,va='center')
axs[0].set(xlabel=r'Compression $U$ (mm)',ylabel=r'Reaction $10^4 P/E_*$ (mm$^{-1}$)',xlim=(0,24.5),ylim=(0,2.9));axs[0].legend(frameon=False,loc='lower right',fontsize=8.5)
axs[1].axhline(0,c='0.65',lw=.8);axs[1].set(xlabel=r'Compression $U$ (mm)',ylabel=r'Upper-mouth motion $x_2$ (mm)',xlim=(0,24.5),ylim=(-17,15))
axs[2].axhline(1,c='0.65',lw=.8);axs[2].set(xticks=[0,1,2],xticklabels=[r'$P_2^-$',r'$P_2^+$',r'$P_3^-$'],ylabel=r'Force relative to $P_2^-$',xlim=(-.15,2.7),ylim=(.85,1.09));axs[2].text(.5,.85,'preceding jump      recovery',transform=axs[2].transAxes,ha='center',fontsize=8)
for ax,ch in zip(axs,'abc'):label(ax,ch)
save(fig,'Main4_recovery_pair')

fig,axs=plt.subplots(2,3,figsize=(11.4,6.3));fig.subplots_adjust(left=.072,right=.985,bottom=.105,top=.945,wspace=.39,hspace=.51)
for w,d in paths.items():
 c=colors[w];lab=f'{w:g}'
 axs[0,0].plot(d.U,d.reaction_model*1e4,c=c,lw=1.25,label=lab)
 rr=ev[ev.wT_mm==w];axs[0,0].scatter(rr.U_mm,rr.P_pre*1e4,facecolor='white',edgecolor=c,s=12,zorder=3)
 axs[0,1].plot(d.U,d.x2,c=c,lw=1.25)
 axs[0,2].plot(d.U,d.A1,c=c,lw=1.2);axs[0,2].plot(d.U,d.A2,c=c,lw=1.2,ls='--')
axs[0,0].legend(title=r'$w_T$ (mm)',frameon=False,fontsize=8,ncol=2,loc='lower right');axs[0,0].set(xlabel=r'$U$ (mm)',ylabel=r'$10^4 P/E_*$ (mm$^{-1}$)',xlim=(0,24.5))
axs[0,1].axhline(0,c='0.65',lw=.7);axs[0,1].set(xlabel=r'$U$ (mm)',ylabel=r'$x_2$ (mm)',xlim=(0,24.5));axs[0,2].set(xlabel=r'$U$ (mm)',ylabel=r'Opening $A_i$',xlim=(0,24.5));axs[0,2].text(.05,.9,'solid: lower S1\ndashed: upper S2',transform=axs[0,2].transAxes,fontsize=9)
allr=pd.concat([pd.DataFrame(dict(wT_mm=df.wT_mm,ratio=df.C2_over_D2)),pd.DataFrame(dict(wT_mm=T.wT_mm,ratio=T.criterion+1))]).drop_duplicates('wT_mm').sort_values('wT_mm')
axs[1,0].axhline(1,c='0.5',ls='--',lw=.8);axs[1,0].axhline(0,c='0.65',lw=.7);axs[1,0].plot(allr.wT_mm,allr.ratio,'o-',c='#217C87',ms=3);axs[1,0].axvline(root['root_mm'],c='#923F64',ls=':',lw=1);axs[1,0].set(xlabel=r'Upper-neck width $w_T$ (mm)',ylabel=r'Net recovery ratio $C_2/D_2$');axs[1,0].annotate('pre-event equality\n6.97458 mm',xy=(root['root_mm'],1),xytext=(7.32,1.1),arrowprops=dict(arrowstyle='-',color='.5'),fontsize=9)
axs[1,1].axhline(0,c='0.5',lw=.8);axs[1,1].plot(df.wT_mm,df.peak_difference_percent,'o-',c='#923F64',ms=4);axs[1,1].set(xlabel=r'$w_T$ (mm)',ylabel=r'Pre-event change $(P_3^-/P_2^- -1)$ (%)')
axs[1,2].plot(df.wT_mm,df.U3_mm,'o-',c='#BA6945',ms=4);axs[1,2].set(xlabel=r'$w_T$ (mm)',ylabel=r'Upper-release input $U_3$ (mm)')
for ax,ch in zip(axs.flat,'abcdef'):label(ax,ch)
save(fig,'S16_complete_recovery_series')

# Near-boundary sensitivity is additional numerical evidence, separate from the stronger contrast.
lo,hi=root['step01_width_bracket'];val=root['step01_bracket_values']
checks=dict(recovery_root=root,local_sensitivity=sens,near_boundary_ratio_derivative_per_mm=(val[1]-val[0])/(hi-lo),strong_pair=df[df.wT_mm.isin([6.78125,8.])].to_dict('records'),near_pair=df[df.wT_mm.isin([6.875,7.])].to_dict('records'),interpretation='Archived quasistatic ROM results on the same frozen RL parameter family; new analysis/replot, not a new physical experiment. The C/D=1 boundary marks equal adjacent pre-event force levels; C/D=0 marks zero net force recovery. Neither classifies every intermediate tangent.')
js(OUT/'Data/recovery_analysis_summary.json',checks)

# Actual family-specific parameter table; read-only source code defines the mapping.
modeldir=Path(r'F:\CodexOutputs\Transverse_Decoupling_Validation_20261031\Sources')
names=['eta1','eta2','log10_f1','log10_f2','rho_effective','log10_alpha1_scale','log10_alpha2_scale']
meaning=['effective lower section-offset multiplier','effective upper section-offset multiplier','log10 lower opening-stiffness scale','log10 upper opening-stiffness scale','signed normalized off-diagonal opening coupling','log10 lower port-alignment-stiffness scale','log10 upper port-alignment-stiffness scale']
mods={k:json.loads(freeze(modeldir/(k+'_T8_B8_model.json')).read_text()) for k in ['RR','RL']}
tab=[]
for i,(n,m) in enumerate(zip(names,meaning)):tab.append(dict(parameter=n,meaning=m,RR=mods['RR']['parameters']['params'][i],RL=mods['RL']['parameters']['params'][i],units='dimensionless'))
for n,m,u in [('barrier_b','effective local barrier amplitude','dimensionless'),('barrier_w','effective local barrier angular scale','rad'),('emod','inherited normalized beam modulus; not measured Young modulus','native normalized'),('S','internal coordinate scale','mm')]:tab.append(dict(parameter=n,meaning=m,RR=mods['RR'][n],RL=mods['RL'][n],units=u))
for i in [0,1]:tab.append(dict(parameter='root_k'+str(i+1),meaning='effective opening stiffness in frozen normalized energy',RR=mods['RR']['root_k'][i],RL=mods['RL']['root_k'][i],units='native normalized'))
pd.DataFrame(tab).to_csv(OUT/'Data/RR_RL_actual_parameters.csv',index=False)
srcbase=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-8')
for p in [srcbase/'coarse_geometry_validation/rr_calibration/RR_CALIBRATION_REPORT.md',srcbase/'coarse_geometry_validation/rr_calibration/rr_fit.py',srcbase/'coarse_geometry_validation/rr_calibration/FROZEN_RR.json',srcbase/'corrected_matched_model/fit_forward_events.py',srcbase/'corrected_matched_model/forward_fit/FITTED.json',srcbase/'coarse_geometry_validation/analytical/RL_frozen/FROZEN_PARAMETERS.json']:freeze(p)
snap=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-10\boundary_map_recheck\code\source_snapshot')
for n in ['013__flexible_port_model.py','014__independent_study.py','021__local_root_energy.py']:freeze(snap/n)

text='''MAIN: Force recovery is independent of the sign of local snapping

The direction of a local jump does not determine the force level reached before the next event. To separate these properties, we varied only the upper-neck width within the frozen RL model, retaining the lower-neck width of 8 mm. The five available widths from 6.78125 to 8 mm preserve the same three-event itinerary: lower contact release, a fold on the lower-open branch, and upper contact release. Each also retains the sign reversal of the upper-mouth displacement at the final event. Yet the net recovered force changes continuously from 1.811 to -0.030 times the preceding force loss. At the two ends of this series, the next pre-event force is respectively above and below the previous pre-event force. Thus, identical event order and an upper snap-back can coexist with different force-level sequences.

We quantify this distinction by D2=P2minus-P2plus and C2=P3minus-P2plus. Consequently, P3minus-P2minus=C2-D2. The boundary C2/D2=1 marks equal successive pre-event force levels; C2/D2=0 marks zero net recovery from the preceding landing. A negative C2 is a net endpoint decrease and does not require a negative tangent at every intermediate state. This force-level characterization supplements the local kinematics and the equilibrium stability test.

SI: Upper-neck recovery series, effect size and sensitivity

All five complete trajectories were reanalysed using the archived event-before and event-after states at identical imposed displacement for each jump. The parameters, slit geometry, carrier geometry and lower-neck width were unchanged within the frozen RL family. The only varied dimension was upper-neck width. All saved states passed the archived admissibility flag. Event 1 denotes lower contact release, event 2 the OC fold, and event 3 upper contact release; the two earlier contact formations are continuous changes and are excluded from these three finite events. The complete trajectories retain both of these initial contact formations.

The refined boundary is wT=6.97457749 mm at wB=8 mm. Independently continued full-stroke trajectories with a 0.1-mm nominal input step give C2/D2-1=+0.0052543 and -0.0052188 at widths 6.97257749 and 6.97657749 mm. The criterion at the estimated root is -2.27e-11. These figures measure numerical consistency within this reduced model, not experimental dimensional precision. The local derivative with respect to upper-neck width is -2.6183 per mm. The derivative with respect to lower-neck width is +1.2066 per mm, calculated with centered 0.005-mm perturbations; halving the perturbation from 0.01 mm changes this derivative by 0.0047%. The local slope of the equal-pre-event-force boundary is therefore dwT/dwB=0.4608. Boundary conditions at both ends influence recovery, even though the displayed one-dimensional sweep varies only the upper neck.

The widths 6.875 and 7 mm remain useful near-boundary controls. Their recovery ratios are 1.3167 and 0.9362. A wider separation, 6.78125 versus 8 mm, makes the difference visible without changing the event itinerary or losing upper-mouth sign reversal. Exact effect sizes, jump magnitudes and residuals are provided in recovery_complete_effect_sizes.csv and recovery_events.csv. These are a reanalysis of existing simulations; no new physical tests are implied.

MAIN FIGURE INSERT CAPTION: Identical snapping order does not fix force recovery. a, Complete quasistatic reactions for upper-neck widths 6.78125 and 8 mm at a fixed lower-neck width of 8 mm; open and filled markers indicate states before and after each finite event. Labels 2 and 3 identify the lower-open fold and upper contact release. The original normalized reaction is retained, with E* denoting the model energy scale. b, Upper-mouth displacement in the same two trajectories; both final jumps reverse its sign. c, Force levels immediately before and after event 2 and immediately before event 3, normalized by P2minus separately for each design. Percentages give the change in successive pre-event levels. Lines between equilibrium endpoints indicate state changes and do not represent resolved dynamic trajectories.

SUPPLEMENTARY FIGURE S16 CAPTION: Complete same-itinerary upper-neck recovery series. a-c, Reaction, upper-mouth displacement and lower/upper opening for all five available complete trajectories, with wT=6.78125, 6.8125, 6.875, 7 and 8 mm and wB=8 mm. Solid and dashed curves in c denote lower and upper opening, respectively. The three finite events are lower contact release (1), the OC fold (2), and upper contact release (3). Two initial contact formations are retained in the trajectories but are not counted as finite jumps. d, C2/D2 across the series, supplemented by the refined equal-pre-event-force boundary. e, Relative change of successive pre-event force levels. f, Input at upper contact release. C2/D2=1 denotes equal pre-event force levels and C2/D2=0 denotes zero net recovery. The curves connect sampled designs and do not imply a globally exhaustively searched parameter domain. All results use the same frozen RL constitutive parameters and unchanged source geometry apart from the declared neck-width variation.

METHODS / SI: Identification and transfer of the reduced-model parameters

The reduced model is a calibrated effective energy representation. Its seven structural parameters are eta1, eta2, log10(f1), log10(f2), rho, log10(a1) and log10(a2). The factors eta_i multiply the fixed CAD section-to-mouth offsets; physical mouth coordinates, slit-root vectors and slit lengths remain fixed during identification. The factors f_i multiply the baseline opening stiffnesses, and the off-diagonal stiffness is rho sqrt(k1 k2). The factors a_i scale the port-alignment stiffnesses. A local energy enrichment, sum_i b k_i w^2 z_i^4 exp(-z_i), with z_i=max(theta_i,0)/w, supplies an additional effective finite-opening barrier. It is conservative, vanishes through third order at zero opening and is not an independently derived material constitutive law. The complete numerical parameters are listed in RR_RL_actual_parameters.csv and the frozen stiffness matrices accompany the source data.

RR and RL were identified as separate families. RR used RR_T2_B4 and RR_T8_B8. Its objective included sustained opening thresholds A=0.02, 0.05 and 0.10, lower/upper mouth displacements, opening amplitudes, completion of the loading interval and the observed lower-opening reduction after upper opening. Displacements were compared at predeclared native-frame windows of half-width 0.18 mm; frames with ALLKE/ALLIE<0.003 were preferred, with dynamic windows downweighted when necessary. The final baseline used a bounded search and Nelder-Mead refinement. These two curves are calibration records rather than held-out tests. The fitted barrier amplitude b=0.001 reaches the lower bound, making its width w poorly identified; a separate finite-barrier alternative was inspected and retained in the archive.

RL used RL_T8_B8 and RL_T6_B6. The final refinement evaluated the loading path itself, so inaccessible stationary roots could not improve the loss. A bounded least-squares fit compared the first and upper-event inputs with scales of 0.12 mm, lower-event displacement increments, and lower/upper mouth displacements at U=6 and 10 mm for RL_T8_B8 and U=6 and 14 mm for RL_T6_B6, with a 1.5-mm displacement scale. The final step varied eta1, eta2, log10(f1), log10(f2) and log10(b), retaining the other fitted values from the preceding stage. The identified family parameters were subsequently held fixed for width variants. Their transfer tests should therefore be distinguished from the fitted baseline curves. Because the RR and RL frozen models have different effective parameters and reference offsets, comparing those two archives alone does not isolate slit orientation.

METHODS / SI: Continuum event cohort

The continuum energy check uses the N2 RL specimen cropped to a 110-mm active height, nominal 10-mm width and 1-mm out-of-plane depth, with complete top and bottom sections fixed and their relative shortening prescribed. Its registered slit positions are y/H=0.3333333 and 0.7. The stored mesh has 570 nodes and 873 triangular elements at a nominal 2.5-mm mesh setting. The compressible neo-Hookean parameters are C10=0.130872 MPa and D1=0.153846 MPa^-1. The in-plane continuum energy includes a locally relaxed thickness stretch and its consistent Schur complement. Normal contact is represented by the archived conservative closest-surface penalty with coefficient 40; no tangential-friction potential is present. The total stored energy reported here is material plus normal-contact energy. Equilibria are obtained by displacement-controlled stationary continuation using Newton iteration, descent regularization and line search, with an L-BFGS fallback. This solver has no physical loading duration, mass or damping. It must not be conflated with the separate Abaqus dynamic simulations or with measured specimen material properties.

The first archived event initially spanned U=4.84 to 5.06 mm. The positive stored-energy difference over that interval includes work from the additional imposed shortening and cannot establish whether the actual transition releases stored energy. The local fixed-input comparison at U=4.84 mm contains two stable states separated by an index-one saddle; the second minimum is lower by 2.9386e-5 N mm and the barrier from the first is 1.3393e-4 N mm. This is a stationary candidate comparison, not a dynamically certified landing. The new continuation refinement is reported separately in E1_summary.json when available, and concerns input resolution on this exact mesh, not mesh convergence.
'''
if (OUT/'Data/E1_summary.json').exists():
 er=json.loads((OUT/'Data/E1_summary.json').read_text());fin=er['final'];fixed=er['same_input']
 text+='\n\nMAIN/SI INSERT: Refined first continuum event\n\n'
 text+=f"Refining the first continuum transition resolves a decrease of stored energy that was obscured by the original loading interval. The archived U=4.84-to-5.06-mm endpoints gave a net increase of {er['old_delta_energy']:.6f} N mm, which includes work done during the intervening compression. Continuing the same mesh and constitutive/contact model with 0.002-mm steps, and bisecting the transition while excluding residual-converged negative-curvature states, brackets the loss of the preceding stable branch between {fin['pre']['U']:.9f} and {fin['post']['U']:.9f} mm. A stable candidate evaluated at exactly U={fixed['U_mm']:.9f} mm has a reaction lower by {-fixed['delta_P']:.8f} N, stored energy lower by {-fixed['delta_energy']:.8f} N mm, and a positive displacement increment of {fixed['delta_x_Q']:.6f} mm at the registered material point Q (node225). The final input bracket is {fin['bracket_mm']:.3g} mm. The stationary residuals are below 1e-9 N and the source and candidate both have positive constrained curvatures. This resolves input-step contamination of the energy comparison. It does not provide a transient trajectory, a unique dynamic landing or mesh convergence. The source curvature remains positive up to a change of the discretized contact active set; the transition should therefore not be described as a demonstrated smooth zero-eigenvalue fold.\n"
 text+='\nSUPPLEMENTARY E1 AUDIT CAPTION: Refinement of the first continuum transition on the exact archived mesh. The lowest constrained stiffness curvature on the preceding branch remains positive up to its contact-set change. The energy difference between successive numerical states changes sign as the input bracket narrows from 0.22 mm; the final panel enlarges the refined values. The dotted line is the source-to-candidate energy difference evaluated at identical imposed shortening. These checks isolate event energy from the work performed between widely separated loading frames.\n'
else:
 text+='\nE1 execution output not yet present: insert only after validate_events.py completes and its summary has been inspected.\n'
(OUT/'Writing/Validation_Revisions.txt').write_text(text,encoding='utf-8')
material=[dict(cohort='Continuum energy N2 RL',material='Compressible neo-Hookean',C10_MPa=.130872,D1_inverse_MPa=.153846,mu_MPa=.261744,height_mm=110,width_mm=10,depth_mm=1,slit_positions='0.3333333 H; 0.7 H',mesh='570 nodes; 873 triangles; nominal h=2.5 mm',boundary='prescribed relative shortening; fixed full end sections',solver='stationary continuation, Newton+line search/L-BFGS',contact='conservative normal penalty coefficient40; closest-surface registration',physical_time='not applicable'),dict(cohort='RR/RL reduced model',material='calibrated effective beam/port energy',C10_MPa=None,D1_inverse_MPa=None,mu_MPa=None,height_mm=None,width_mm=None,depth_mm=None,slit_positions='cohort-specific frozen geometry',mesh='29 generalized variables at pr=2',boundary='registered compliant necks and imposed end shortening',solver='KKT root solve, constrained Hessian, continuation, local stable candidate selection',contact='explicit slit active sets',physical_time='not applicable')]
pd.DataFrame(material).to_csv(OUT/'Data/Material_Solver_Cohort_Register.csv',index=False)
js(OUT/'Data/source_manifest.json',REC);shutil.copy2(Path(__file__),OUT/'Code'/Path(__file__).name)
print(df[['wT_mm','C2_over_D2','peak_difference_percent','upper_dx2']].to_string(index=False),flush=True)
print('ASSETS DONE',OUT,flush=True)
