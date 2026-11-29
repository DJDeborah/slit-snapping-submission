"""Use real same-frame RGB and material marks before nonlocal crossings.

Select the latest common input station passing each local numerical screen,
never the station with best experimental output agreement. All five cases are
tabulated, including any earlier provisional path segment.
"""
from plot_boundary_comparison import *
import plot_native_quantitative as photos
photos.ROOT=ROOT

def same_frame_metrics(d,run,k):
 r=run['rows'][k];ke=int(r['input_native_frame']);ink=restore_frame(run['ink'][k],r);xy=restore_frame(run['xy'][k],r);pm=pose_metrics(d['exp_xy'][ke],ink,d['exp_xy'][0],initial_ink(run));shift=d['exp_xy'][ke,0]-ink[0]
 q=dict(video=d['video'],case=d['name'],mode=run['mode'],state=k,exp_native_frame=ke,input_native_frame=ke,exp_time_s=float(d['exp_time'][ke]),boundary_time_s=r['input_time_s'],exp_optical_Ujaw_mm=float(d['exp_Ujaw'][ke]),prescribed_core_end_U_mm=r['U'],same_native_video_frame=True,qualified_chart_and_no_detected_nonlocal_crossing=bool(run['qualified'][k]),equilibrium_residual_inf_N=r['residual'],local_contact_penalty_overlap_mm=-r['min_contact_gap'],min_LDL_pivot_N_per_mm=r.get('minimum_LDL_pivot'),chart_positive_LDL=r['positive_definite'],proper_nonlocal_boundary_crossing_count=run['crossing'][k]['proper_nonlocal_boundary_crossing_count'],earlier_provisional_state_indices=[j for j in range(k)if not run['chart_qualified'][j]],independent_S1anchored_material_mark_RMS_mm=pm['S1_anchored_absolute_shape_RMS_mm'],independent_chord_rotation_RMS_deg=pm['gauge_chord_rotation_RMS_deg'],S1_translation_dx_mm=float(shift[0]),S1_translation_dy_mm=float(shift[1]),g3_model_mm=r['g3_mm'],d24_model_mm=r['d24_mm'],g4_minus_g2_model_mm=r['gaps'][3]-r['gaps'][1],g5_minus_g1_model_mm=r['gaps'][4]-r['gaps'][0],scope='Pointwise numerical screening only. Earlier provisional states, if any, prevent certifying a continuously connected stable branch. No dynamic event resolved.',mouth_error='No independent mouth picking at these newly selected times unless separately recorded; do not substitute late phase mouth data.')
 q.update({f'g{i+1}_model_mm':g for i,g in enumerate(r['gaps'])});return q,xy,ink,shift

def frame_panel(a,d,k):
 ke=int(k);photo(a,d,ke)
 for q in range(5):a.scatter(*d['exp_xy'][ke,q],s=24,color=COL[q],edgecolors='white',linewidths=.5,zorder=6)
 a.set(xlim=(-32,23),ylim=(-12,63))

def model_panel(a,d,run,k):
 q,xy,ink,shift=same_frame_metrics(d,run,k);frame_panel(a,d,q['exp_native_frame']);c=COLOR[run['mode']]
 a.add_collection(LineCollection(xy[run['mesh']['boundary_edges']]+shift,color=c,lw=1.05,zorder=4))
 for j in range(5):a.scatter(*(ink[j]+shift),s=28,color=COL[j],marker='x',linewidths=1.1,zorder=7)
 a.set_title(NAME[run['mode']]+f'\nmark RMS={q["independent_S1anchored_material_mark_RMS_mm"]:.2f} mm; '+f'$g_3$={q["g3_model_mm"]:.2f} mm\nres={q["equilibrium_residual_inf_N"]:.1e} N; nonlocal crossings=0',fontsize=8)
 return q

def draw_row(ax,d,runs,indices):
 k=indices[0];ke=runs[0]['rows'][k]['input_native_frame'];frame_panel(ax[0],d,ke);ax[0].set_title(f'{d["video"]}: actual same-frame observation\nframe {ke}; $U_{{jaw}}$={float(d["exp_Ujaw"][ke]):.2f} mm\n$U_{{end}}$={runs[0]["rows"][k]["U"]:.2f} mm under no-slip limit',fontsize=8)
 return [model_panel(a,d,run,j)for a,run,j in zip(ax[1:],runs,indices)]

def main():
 summary=[];selections=[];special=[]
 for case,video in VIDEOS.items():
  runs=[load_run(case,mode)for mode in ['clamp_same_vertical','grip_replay']]
  if any(r is None for r in runs):continue
  pair=[]
  for k,r in enumerate(runs[0]['rows']):
   matches=[j for j,s in enumerate(runs[1]['rows'])if s['input_native_frame']==r['input_native_frame']]
   if matches and runs[0]['qualified'][k]and runs[1]['qualified'][matches[0]]:pair.append((k,matches[0]))
  if not pair:continue
  indices=max(pair,key=lambda ij:runs[0]['rows'][ij[0]]['U']);d=load(case,video)
  fig,ax=plt.subplots(1,3,figsize=(8.0,5.5));q=draw_row(ax,d,runs,indices);summary+=q;selections.append(dict(case=case,selection='Largest prescribed vertical shortening among COMMON input stations passing both residual/LDL/no-proper-nonlocal-crossing screens. No experimental agreement criterion.',clamp_state=indices[0],grip_state=indices[1],native_frame=q[0]['exp_native_frame']))
  fig.suptitle(f'{video} | latest common input state passing the specified numerical screens',fontsize=11)
  fig.text(.5,.016,'Independent material dots / model crosses. S1 translation only; same actual video frame, no output-state selection.\nFull core ends follow metal as a no-slip limit. Zero detected nonlocal crossings and local chart LDL do not establish global contact or dynamic validity.',ha='center',fontsize=7.5)
  fig.tight_layout(rect=[0,.08,1,.94],w_pad=.2);save(fig,video+'_Last_Common_Screened_Input_Overlay')
  if case=='s10':
   pairs=[]
   for target in [6.,8.4]:pairs.append(min(pair,key=lambda ij:abs(runs[0]['rows'][ij[0]]['U']-target)))
   fig,ax=plt.subplots(2,3,figsize=(8.0,9.5))
   for aa,ij in zip(ax,pairs):special+=draw_row(aa,d,runs,ij)
   fig.suptitle('4069 | same-input observations before the first nonlocal crossing',fontsize=12)
   fig.text(.5,.013,'Both models pass free-DOF residual<2×10⁻⁵ N and current-chart positive LDL at these stations; no proper nonlocal crossing detected.\nUpper/lower rows retain the measured input chronology. Material marks are independent; mouth distances printed in model captions are not experimental measurements.\nNo-slip metal→core displacement transfer is assumed. No output-state optimisation, rotation/scale fit, or dynamic event-time claim.',ha='center',fontsize=7.5)
   fig.tight_layout(rect=[0,.065,1,.96],h_pad=1.4,w_pad=.2);save(fig,'IMG_4069_Screened_Window_True_SameFrame_Sections')
 csvwrite(ROOT/'Data/Last_Common_Screened_Input_Comparison.csv',summary);dump(ROOT/'Data/Last_Common_Screened_Input_Selection.json',selections);csvwrite(ROOT/'Data/IMG_4069_Screened_Window_True_SameFrame_Comparison.csv',special)
 print([(r['video'],r['mode'],r['exp_native_frame'],round(r['independent_S1anchored_material_mark_RMS_mm'],3),r['g3_model_mm'])for r in summary],flush=True)
if __name__=='__main__':main()
