"""Input-matched BC sensitivity: actual RGB sections and quantitative residuals."""
from pathlib import Path
import sys,json,csv
sys.dont_write_bytecode=True
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from boundary_pose_solver import ROOT,OLD,rotation,dump,sha
sys.path.insert(0,'F:/CodexOutputs/五样件定量叠图/Code')
from comparison_core import load,pose_metrics,COL
from plot_native_quantitative import photo
from quantify_output_states import experimental_internal_boundary,point_segment_distance
from native_2d_api import load_case
from audit_bc_geometry_and_crossings import crossing_screen
VIDEOS={'s10':'IMG_4069','span12':'IMG_4068','staggered6':'IMG_4070','s6':'IMG_4071','s24':'IMG_4072'}
COLOR={'clamp_same_vertical':'#247ba5','grip_replay':'#ca7127','My_reflected':'#7a62a4','My_symmetric':'#278b76'}
NAME={'clamp_same_vertical':'Ideal core clamp','grip_replay':'Metal-pose → core-end limit','My_reflected':'Reflected grip BC ($M_y$)','My_symmetric':'Symmetrised grip BC ($M_y$)'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(fig,name):
 for ext in ['png','pdf','svg']:fig.savefig(ROOT/'Figures'/f'{name}.{ext}',dpi=230,bbox_inches='tight',facecolor='white')
 plt.close(fig)
def csvwrite(p,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with Path(p).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def restore_frame(xy,row):
 pose=np.array(row['prescribed_pose']);mid=(pose[:2]+pose[2:4])/2;g=row['gauge']
 return (xy-mid)@rotation(g['angle_rad']).T+g['midpoint_xy_mm']
def load_run(case,mode):
 folder=ROOT/'Runs'/case/mode
 if not(folder/'curve.json').exists():return None
 rows=read(folder/'curve.json');z=np.load(folder/'states.npz');mesh=np.load(folder/'mesh.npz');n=min(len(rows),len(z['xy']));rows=rows[:n];xy=z['xy'][:n]
 data=load_case(case);reg=data['registration'];ids=np.array([r['node_indices']for r in reg['ink_registration']]);w=np.array([r['barycentric_weights']for r in reg['ink_registration']]);ink=np.sum(xy[:,ids]*w[None,:,:,None],axis=2)
 centers=mesh['X'][mesh['mouth'],1].mean(axis=1)
 audits=[crossing_screen(mesh['X'],mesh['boundary_edges'],xx,centers)for xx in xy]
 chart=np.array([r['converged']and r['positive_definite']for r in rows]);valid=chart&np.array([r['proper_nonlocal_boundary_crossing_count']==0 for r in audits])
 return dict(case=case,mode=mode,folder=folder,rows=rows,xy=xy,ink=ink,mesh={k:mesh[k]for k in mesh.files},chart_qualified=chart,qualified=valid,crossing=audits)
def initial_ink(run):return restore_frame(run['ink'][0],run['rows'][0])
def interval_rms(value,lo,hi):
 v=np.asarray(value);lo=np.asarray(lo,float);hi=np.asarray(hi,float);ok=np.isfinite(lo)&np.isfinite(hi)
 return float(np.sqrt(np.mean(np.maximum(np.maximum(lo[ok]-v[ok],v[ok]-hi[ok]),0.)**2)))
def stage_metrics(d,run,k,ex):
 r=run['rows'][k];ke=ex['native_frame'];exp=d['exp_xy'][ke];ink=restore_frame(run['ink'][k],r);xy=restore_frame(run['xy'][k],r);shift=exp[0]-ink[0]
 pm=pose_metrics(exp,ink,d['exp_xy'][0],initial_ink(run));ints=ex['intervals_mm'];lo=[ints[s][0]for s in ['g1','g2','g3','g4','g5','d24']];hi=[ints[s][1]for s in ['g1','g2','g3','g4','g5','d24']];val=list(r['gaps'])+[r['d24_mm']]
 pts,el,_=experimental_internal_boundary(d,ke);be=run['mesh']['boundary_edges'];ref=run['mesh']['X'];mouth=run['mesh']['mouth'];ylo=ref[mouth[0],1].mean();yhi=ref[mouth[4],1].mean();inside=(ref[be].mean(axis=1)[:,1]>=ylo-.13)&(ref[be].mean(axis=1)[:,1]<=yhi+.13);dist=point_segment_distance(pts,xy[be[inside]]+shift)
 met=dict(video=d['video'],case=d['name'],mode=run['mode'],model_state_index=k,experiment_native_frame=ke,boundary_native_frame=r['input_native_frame'],boundary_time_s=r['input_time_s'],experiment_time_s=float(d['exp_time'][ke]),input_time_offset_s=float(r['input_time_s']-d['exp_time'][ke]),input_role=r['input_role'],prescribed_end_vertical_shortening_mm=r['U'],assumption='Hidden core ends follow adjacent metal rigidly; stem/interface compliance and slip omitted.',qualified=bool(run['qualified'][k]),state_status=r['state_status'],equilibrium_residual_inf_N=r['residual'],current_contact_chart_positive_LDL=r['positive_definite'],minimum_LDL_pivot_N_per_mm=r.get('minimum_LDL_pivot'),negative_LDL_pivots=r.get('negative_LDL_pivots'),min_local_contact_gap_mm=r['min_contact_gap'],active_contact_samples=r['active_contact_samples'],material_energy_Nmm=r['material_energy'],contact_energy_Nmm=r['contact_energy'],min_detF=r['min_detF'],six_output_interval_RMS_mm=interval_rms(val,lo,hi),independent_S1anchored_material_mark_RMS_mm=pm['S1_anchored_absolute_shape_RMS_mm'],independent_chord_rotation_RMS_deg=pm['gauge_chord_rotation_RMS_deg'],visible_internal_boundary_RMS_mm=float(np.sqrt(np.mean(dist*dist))),visible_internal_boundary_P95_mm=float(np.quantile(dist,.95)),g5_minus_g1_mm=r['gaps'][4]-r['gaps'][0],g4_minus_g2_mm=r['gaps'][3]-r['gaps'][1],g5_minus_g1_exp_lower_mm=ints['g5'][0]-ints['g1'][1],g5_minus_g1_exp_upper_mm=ints['g5'][1]-ints['g1'][0],g4_minus_g2_exp_lower_mm=ints['g4'][0]-ints['g2'][1],g4_minus_g2_exp_upper_mm=ints['g4'][1]-ints['g2'][0],S1_translation_only_dx_mm=float(shift[0]),S1_translation_only_dy_mm=float(shift[1]),selection='Input time and fixed observed phase; no slit, marker or contour used to select model state.')
 for i,g in enumerate(r['gaps']):met[f'g{i+1}_mm']=g
 met['d24_mm']=r['d24_mm'];return met,xy,ink,shift,el
def experiment_panel(ax,d,ex):
 ke=ex['native_frame'];photo(ax,d,ke);_,el,_=experimental_internal_boundary(d,ke);ax.add_collection(LineCollection(el,color='#fff449',lw=.8,zorder=3))
 for q in range(5):ax.scatter(*d['exp_xy'][ke,q],s=22,color=COL[q],edgecolors='white',linewidths=.5,zorder=6)
 ax.set(xlim=(-32,23),ylim=(-12,63));return el
def overlay_panel(ax,d,ex,run,k):
 met,xy,ink,shift,el=stage_metrics(d,run,k,ex);experiment_panel(ax,d,ex);c=COLOR[run['mode']]
 ax.add_collection(LineCollection(xy[run['mesh']['boundary_edges']]+shift,color=c,lw=1.05,zorder=4,linestyles='solid'if met['qualified']else'dashed'))
 for q in range(5):ax.scatter(*(ink[q]+shift),s=26,color=COL[q],marker='x',linewidths=1.1,zorder=7)
 cross=run['crossing'][k]['proper_nonlocal_boundary_crossing_count'];met['proper_nonlocal_boundary_crossing_count']=cross
 met['chart_qualified_before_crossing_screen']=bool(run['chart_qualified'][k])
 label=('FLAG: nonlocal crossing'if cross else'chart minimum; no nonlocal crossing')if run['chart_qualified'][k]else'PROVISIONAL / unconverged'
 ax.set_title(NAME[run['mode']]+f'\n$U_{{end}}$={met["prescribed_end_vertical_shortening_mm"]:.2f} mm\n{label}\noutput RMS {met["six_output_interval_RMS_mm"]:.2f}; mark RMS {met["independent_S1anchored_material_mark_RMS_mm"]:.2f} mm',fontsize=7.8)
 return met
def compare_case(case,all_rows):
 video=VIDEOS[case];d=load(case,video);constraints=read(Path('F:/CodexOutputs/五样件定量叠图/Experiment/Data/Output_State_Interval_Constraints.json'))['rows'];exs=sorted([r for r in constraints if r['video']==video],key=lambda r:r['native_frame']);ex=exs[1]
 runs={mode:load_run(case,mode)for mode in COLOR};runs={k:v for k,v in runs.items()if v is not None}
 selected={}
 for mode,run in runs.items():
  hits=[k for k,r in enumerate(run['rows'])if r['input_role']=='A_after_observed_change']
  if hits:selected[mode]=(run,hits[0])
 if not all(mode in selected for mode in ['clamp_same_vertical','grip_replay']):return
 fig,ax=plt.subplots(1,3,figsize=(8.0,5.3));experiment_panel(ax[0],d,ex);ax[0].set_title(f'{video} | observed after change\nframe {ex["native_frame"]}; $U_{{jaw}}$={float(d["exp_Ujaw"][ex["native_frame"]]):.2f} mm\nYellow: actual RGB boundary',fontsize=8)
 for a,mode in zip(ax[1:],['clamp_same_vertical','grip_replay']):all_rows.append(overlay_panel(a,d,ex,*selected[mode]))
 fig.suptitle(f'{video}: same input stage, different core-face boundary assumptions',fontsize=12)
 fig.text(.5,.018,'Experimental dots / model crosses: independent material marks. Fixed S1 translation only; no output-state search.\nCrossing-flagged states are DIAGNOSTIC, not accepted physical outputs. No-slip metal→core transfer omits handles/interface slip; no dynamic snap is resolved.',ha='center',fontsize=7.5)
 fig.tight_layout(rect=[0,.08,1,.94],w_pad=.2);save(fig,video+'_Input_Matched_Core_BC_Section_Overlay')
 # Evaluate pre/after photo phases only at their independently selected input times.
 for mode,run in runs.items():
  for j,exj in enumerate(exs[:2]):
   role=['P_pre_observed_change','A_after_observed_change'][j];hits=[k for k,r in enumerate(run['rows'])if r['input_role']==role]
   if hits:
    r=stage_metrics(d,run,hits[0],exj)[0]
    r['proper_nonlocal_boundary_crossing_count']=run['crossing'][hits[0]]['proper_nonlocal_boundary_crossing_count'];r['chart_qualified_before_crossing_screen']=bool(run['chart_qualified'][hits[0]])
    if not any(a['case']==case and a['mode']==mode and a['model_state_index']==hits[0]for a in all_rows):all_rows.append(r)
 if case=='s10':
  fig,ax=plt.subplots(3,2,figsize=(8.0,8.3))
  for mode,run in runs.items():
   rr=run['rows'];U=np.array([r['U']for r in rr]);g=np.array([r['gaps']for r in rr]);c=COLOR[mode];ls='-'if mode!='clamp_same_vertical'else'--'
   if mode in ['clamp_same_vertical','grip_replay']:
    for i in range(5):ax[0,0].plot(U,g[:,i],c=COL[i],ls=ls,lw=1.2)
   ax[0,1].plot(U,g[:,3]-g[:,1],color=c,ls=ls,marker='o',ms=3,label=NAME[mode]);ax[1,0].plot(U,g[:,4]-g[:,0],color=c,ls=ls,marker='o',ms=3)
   ax[1,1].semilogy(U,np.maximum([r['residual']for r in rr],1e-13),color=c,ls=ls,marker='o',ms=3)
   ax[2,0].plot(U,-np.array([r['min_contact_gap']for r in rr]),color=c,ls=ls,marker='o',ms=3)
   ax[2,1].plot(U,[r.get('minimum_LDL_pivot',np.nan)for r in rr],color=c,ls=ls,marker='o',ms=3)
  ax[0,0].set_ylabel('Fixed same-slit mouth distance $g_i$ (mm)');ax[0,0].legend([Line2D([],[],c=c,label=f'S{i+1}')for i,c in enumerate(COL)], [f'S{i+1}'for i in range(5)],ncol=3,fontsize=7)
  ax[0,1].set_ylabel('Odd output $g_4-g_2$ (mm)');ax[0,1].legend(fontsize=7,loc='best');ax[1,0].set_ylabel('Odd output $g_5-g_1$ (mm)');ax[1,1].set_ylabel('Free-DOF residual $||r||_∞$ (N)');ax[1,1].axhline(2e-5,c='#888',ls=':',lw=.8)
  ax[2,0].set_ylabel('Maximum local penalty overlap (mm)');ax[2,1].set_ylabel('Minimum LDL pivot (N/mm)');ax[2,1].axhline(0,c='#888',lw=.7)
  first_cross=[r['U']for run in runs.values()for r,q in zip(run['rows'],run['crossing'])if q['proper_nonlocal_boundary_crossing_count']]
  for a in ax.flat:
   a.set_xlabel('Prescribed core-end vertical shortening (mm)');a.grid(alpha=.15)
   if first_cross:a.axvspan(min(first_cross),max(r['U']for run in runs.values()for r in run['rows']),color='#bf4e43',alpha=.07,zorder=0)
  fig.suptitle('4069 | fixed input chronology, mouth outputs and numerical qualification',fontsize=12)
  fig.text(.5,.006,'Mouth panel: dashed ideal clamp, solid grip replay. Lines join sampled states, not resolved dynamic events.\nShading begins at the first detected nonlocal crossing: later shapes are diagnostic. LDL pivots refer only to the local smooth-contact chart.',ha='center',fontsize=8)
  fig.tight_layout(rect=[0,.045,1,.965]);save(fig,'IMG_4069_Core_BC_Process_and_Qualification')
  if all(mode in selected for mode in COLOR):
   fig,ax=plt.subplots(1,4,figsize=(10.4,5.4))
   for a,mode in zip(ax,COLOR):overlay_panel(a,d,ex,*selected[mode])
   fig.suptitle('4069 | measured-grip BC and reflected/symmetric controls on the same geometry',fontsize=12)
   fig.text(.5,.018,'Controls transform only prescribed end poses in the mean-grip rigid gauge; geometry, material, contact and selector stay fixed.\n$M_y$ is a nominal symmetry of s10. These static sampled-state probes do not certify spontaneous symmetry breaking or a dynamic landing.',ha='center',fontsize=8)
   fig.tight_layout(rect=[0,.08,1,.94],w_pad=.2);save(fig,'IMG_4069_BC_Reflection_Symmetrisation_Control_Sections')

def main():
 rows=[]
 for case in VIDEOS:compare_case(case,rows)
 csvwrite(ROOT/'Data/Input_Matched_Phase_Comparison.csv',rows);dump(ROOT/'Data/Input_Matched_Phase_Comparison.json',rows)
 pathrows=[]
 for case in VIDEOS:
  for mode in COLOR:
   run=load_run(case,mode)
   if run is None:continue
   for k,r in enumerate(run['rows']):
    out=dict(case=case,video=VIDEOS[case],mode=mode,state=k,native_frame=r['input_native_frame'],time_s=r['input_time_s'],role=r['input_role'],Uend_mm=r['U'],residual_inf_N=r['residual'],converged=r['converged'],chart_positive_LDL=r['positive_definite'],min_LDL_pivot_N_per_mm=r.get('minimum_LDL_pivot'),min_contact_gap_mm=r['min_contact_gap'],active_contact_samples=r['active_contact_samples'],reaction_top_y_N=r['top_reaction_xy_N'][1],reaction_top_x_N=r['top_reaction_xy_N'][0],material_energy_Nmm=r['material_energy'],contact_energy_Nmm=r['contact_energy'],min_detF=r['min_detF'],g5_minus_g1_mm=r['gaps'][4]-r['gaps'][0],g4_minus_g2_mm=r['gaps'][3]-r['gaps'][1],d24_mm=r['d24_mm'],state_status=r['state_status'])
    out.update({f'g{i+1}_mm':g for i,g in enumerate(r['gaps'])});out['proper_nonlocal_boundary_crossing_count']=run['crossing'][k]['proper_nonlocal_boundary_crossing_count'];out['qualified_after_crossing_screen']=bool(run['qualified'][k]);pathrows.append(out)
 csvwrite(ROOT/'Data/All_BC_Paths_Observables_and_Qualification.csv',pathrows)
 print([(r['video'],r['mode'],r['input_role'],round(r['six_output_interval_RMS_mm'],3),round(r['independent_S1anchored_material_mark_RMS_mm'],3),r['qualified'])for r in rows],flush=True)
if __name__=='__main__':main()
