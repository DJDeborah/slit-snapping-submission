from pathlib import Path
import json,csv,hashlib,numpy as np
from scipy.ndimage import median_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path('F:/CodexOutputs/对称破缺机制与实验边界20261024/ExperimentBC');P=Path('F:/CodexOutputs/五样件截面与Snap过程核查');CAL=Path('F:/CodexOutputs/2026-10-22实验校正与模型对照');TR=Path('F:/CodexOutputs/2026-10-22实验视频后处理');EX=Path('F:/CodexOutputs/五样件定量叠图/Experiment/Data');C=['#1676a7','#dd8b24','#4f9947','#c75852','#9163b0'];SUM=[];ALLSTAGES=[]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,v):
 def clean(a):
  if isinstance(a,dict):return {k:clean(v) for k,v in a.items()}
  if isinstance(a,(tuple,list)):return [clean(x) for x in a]
  if isinstance(a,np.ndarray):return clean(a.tolist())
  if isinstance(a,np.generic):return a.item()
  return a
 p.write_text(json.dumps(clean(v),ensure_ascii=False,indent=2),encoding='utf-8')
def angle(M):return np.unwrap(np.arctan2(M[:,1,0],M[:,0,0]))
def rigidify(M,pref):
 sc=np.sqrt(np.linalg.det(M[:,:2,:2]));Q=M.copy();Q[:,:2,:2]/=sc[:,None,None];Q[:,:2,2]=M[:,:2,2]+np.einsum('nij,j->ni',M[:,:2,:2]-Q[:,:2,:2],pref);return Q,sc
fig,ax=plt.subplots(3,5,figsize=(17,9));fm,am=plt.subplots(2,5,figsize=(17,6.5))
for col,n in enumerate(range(4068,4073)):
 v=f'IMG_{n}';path=P/'Data'/f'{v}_independent_metal_boundary.npz';z=np.load(path);reg=read(CAL/'Data'/v/'vertical_registration.json');tr=np.load(TR/'Data'/v/'tracking.npz');ids=z['source_frames'];t=z['time_s'];Rpx=np.array(reg['source_to_rotated_affine'])[:,:2];sc=reg['pixels_per_nominal_physical_mm'];ref=np.array(reg['initial_seam_centres_S1_to_S5_px'])[0]@Rpx.T+[0,12*sc];F=np.eye(3);F[:2,:2]=np.diag([1.,-1.])@Rpx/sc;F[:2,2]=np.diag([1.,-1.])@(-ref)/sc;Finv=np.linalg.inv(F)
 tm=z['top_matrices'];bm=z['bottom_matrices'];rigT,scaleT=rigidify(tm,[800,390]);rigB,scaleB=rigidify(bm,[800,960]);simT=F@tm@Finv;simB=F@bm@Finv;T=F@rigT@Finv;B=F@rigB@Finv
 topnom=np.array([0.,60.,1.]);botnom=np.array([0.,0.,1.]);tc=T@topnom;bc=B@botnom;tt=tc[:,:2]-topnom[:2];bb=bc[:,:2]-botnom[:2];thT=angle(T);thB=angle(B);relT=np.linalg.inv(B)@T;relative_angle=angle(relT);rigidcore=tt-bb;rigidU=-rigidcore[:,1]
 fitdisT=z['top_translation_px']@Rpx.T/sc;fitdisB=z['bottom_translation_px']@Rpx.T/sc;metalrelative=(fitdisT-fitdisB)*[1,-1]
 oldrelative=(tr['top_translation_px'][ids]-tr['bottom_translation_px'][ids])@Rpx.T/sc*[1,-1];unc=np.sqrt(np.mean((metalrelative-oldrelative)**2,axis=0));topmarks=tr['points_px_raw'][ids,4];bottommarks=tr['points_px_raw'][ids,0]
 # Inverse metal transforms express a nearby material mark in the initial metal coordinate frame.
 def metal_relative(mark,M):
  hp=np.c_[mark,np.ones(len(mark))];local=np.einsum('nij,nj->ni',np.linalg.inv(M),hp);delta=local[:,:2]-local[0,:2];return delta@F[:2,:2].T
 rtop=metal_relative(topmarks,tm);rbot=metal_relative(bottommarks,bm)
 # End-neighbour chord rotations remain core shape readouts, not the clamped terminal director.
 xy=tr['points_px_raw'][ids]@F[:2,:2].T+F[:2,2];chord=np.diff(xy,axis=1);chordangles=np.unwrap(np.arctan2(chord[:,:,0],chord[:,:,1]),axis=0);chordchanges=chordangles-chordangles[0];lowerrel=np.degrees(chordchanges[:,0]+thB);upperrel=np.degrees(chordchanges[:,3]+thT)
 # angle(theta) is CCW, while chord angle from vertical uses clockwise convention; add theta to remove rigid-metal rotation.
 rec=dict(video=v,time_s=t,source_frames=ids,source_to_fixed_initial_axis_mm=F,top_similarity_transform_mm=simT,bottom_similarity_transform_mm=simB,top_rigid_transform_mm=T,bottom_rigid_transform_mm=B,top_relative_to_bottom_rigid_transform_mm=relT,top_fit_similarity_scale=scaleT,bottom_fit_similarity_scale=scaleB,top_nominal_core_end_displacement_mm=tt,bottom_nominal_core_end_displacement_mm=bb,top_rotation_ccw_rad=thT,bottom_rotation_ccw_rad=thB,relative_metal_rotation_ccw_rad=relative_angle,nominal_end_relative_displacement_mm=rigidcore,nominal_end_replay_shortening_mm=rigidU,measured_metal_reference_relative_displacement_mm=metalrelative,upper_S5_motion_in_top_metal_frame_mm=rtop,lower_S1_motion_in_bottom_metal_frame_mm=rbot,upper_core_gauge_chord_relative_angle_deg=upperrel,lower_core_gauge_chord_relative_angle_deg=lowerrel)
 np.savez_compressed(R/'Data'/f'{v}_metal_rigid_pose_and_nominal_end_replay.npz',**{k:v for k,v in rec.items() if k!='video'})
 rows=[]
 for j,k in enumerate(ids):
  q=dict(native_frame=int(k),video_time_s=float(t[j]),top_nominal_core_dx_mm=float(tt[j,0]),top_nominal_core_dy_mm=float(tt[j,1]),top_metal_rotation_ccw_rad=float(thT[j]),bottom_nominal_core_dx_mm=float(bb[j,0]),bottom_nominal_core_dy_mm=float(bb[j,1]),bottom_metal_rotation_ccw_rad=float(thB[j]),relative_metal_rotation_ccw_rad=float(relative_angle[j]),replay_Ucore_if_rigidly_attached_mm=float(rigidU[j]),measured_metal_reference_dx_mm=float(metalrelative[j,0]),measured_metal_reference_dy_up_mm=float(metalrelative[j,1]),top_similarity_scale=float(scaleT[j]),bottom_similarity_scale=float(scaleB[j]))
  for tag,M in [('top',T[j]),('bottom',B[j])]:
   for ii in range(3):
    for jj in range(3):q[f'{tag}_T{ii}{jj}']=float(M[ii,jj])
  rows.append(q)
 with (R/'Data'/f'{v}_metal_rigid_pose_and_nominal_end_replay.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 # Select independently photographed native phases, not any model-fitting stage.
 stageobs=[s for s in read(EX/'Output_State_Interval_Constraints.json')['rows'] if s['video']==v];stage=[]
 for s in stageobs:
  j=int(np.argmin(abs(ids-s['native_frame'])));a=dict(video=v,observed_native_frame=s['native_frame'],boundary_native_frame=int(ids[j]),boundary_time_s=float(t[j]),time_offset_s=float(t[j]-tr['time_s'][s['native_frame']]),Ujaw_mm=float(-metalrelative[j,1]),transverse_metal_dx_mm=float(metalrelative[j,0]),relative_metal_rotation_ccw_deg=float(np.degrees(relative_angle[j])),upper_S5_relative_to_top_metal_mm=rtop[j],lower_S1_relative_to_bottom_metal_mm=rbot[j],upper_end_neighbour_core_chord_relative_angle_deg=float(upperrel[j]),lower_end_neighbour_core_chord_relative_angle_deg=float(lowerrel[j]),top_nominal_end_replay_mm=tt[j],bottom_nominal_end_replay_mm=bb[j],scope='Metal kinematics measured; nominal core-end replay assumes rigid no-slip attachment. S1/S5 relative motions and chord rotations include core deformation and are not slip or clamped-end directors.');stage.append(a);ALLSTAGES.append(a)
 summary=dict(video=v,source_npz=str(path),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),samples=len(t),end_time_s=float(t[-1]),initial_axis_lean_deg=reg['initial_axis_lean_degrees'],nominal_scale_px_per_mm=sc,metal_reference_retracking_RMS_mm=unc,relative_metal_rotation_ccw_deg_range=[float(np.degrees(relative_angle.min())),float(np.degrees(relative_angle.max()))],final_measured_metal_reference_relative_xy_mm=metalrelative[-1],maximum_abs_relative_metal_dx_mm=float(np.max(abs(metalrelative[:,0]))),top_similarity_scale_range=[float(scaleT.min()),float(scaleT.max())],bottom_similarity_scale_range=[float(scaleB.min()),float(scaleB.max())],final_S5_in_top_metal_frame_mm=rtop[-1],final_S1_in_bottom_metal_frame_mm=rbot[-1],upper_core_chord_relative_rotation_deg_range=[float(upperrel.min()),float(upperrel.max())],lower_core_chord_relative_rotation_deg_range=[float(lowerrel.min()),float(lowerrel.max())],stages=stage,model_BC_scope='Measured metal rigid motion imposed at nominal core ends is an assumed no-slip rigid attachment replay, not measured core boundary data.',slip_identifiability='Not identified: no persistent material fiducial at the hidden specimen-grip interface or directly tracked initial core end face.',rotation_identifiability='Metal rotation is estimated from independent metal texture. S4-S5 and S1-S2 core gauge chords are measurable but not terminal cross-section directors.')
 SUM.append(summary);dump(R/'Data'/f'{v}_BC_Registration_and_Observability.json',summary)
 ax[0,col].plot(-metalrelative[:,1],oldrelative[:,0],lw=.8,c='#a4a8aa',label='Prior30Hz');ax[0,col].plot(-metalrelative[:,1],metalrelative[:,0],lw=1.2,c='#28658b',label='Independent5Hz');ax[0,col].set(title=v,xlabel='Optical metal-reference shortening(mm)',ylabel='Relative metal transverse motion(mm)');ax[1,col].plot(t,np.degrees(thT),label='Top',c='#d7852b');ax[1,col].plot(t,np.degrees(thB),label='Bottom',c='#3276a3');ax[1,col].plot(t,np.degrees(relative_angle),label='Top−bottom',c='black',lw=.8);ax[1,col].set(xlabel='Native video time(s)',ylabel='Metal in-plane rotationCCW(deg)');ax[2,col].plot(t,scaleT,label='Top',c='#d7852b');ax[2,col].plot(t,scaleB,label='Bottom',c='#3276a3');ax[2,col].set(xlabel='Native video time(s)',ylabel='Fitted similarity scale(diagnostic)')
 am[0,col].plot(t,rtop[:,0],label='S5 x in top metal frame',c='#d7852b');am[0,col].plot(t,rtop[:,1],label='S5 y in top metal frame',c='#9c5c1a');am[0,col].plot(t,rbot[:,0],label='S1 x in bottom metal frame',c='#3276a3');am[0,col].plot(t,rbot[:,1],label='S1 y in bottom metal frame',c='#17446b');am[0,col].set(title=v,xlabel='Native video time(s)',ylabel='Nearby material-mark relative motion(mm)');am[1,col].plot(t,upperrel,label='S4-S5 relative to top metal',c='#d7852b');am[1,col].plot(t,lowerrel,label='S1-S2 relative to bottom metal',c='#3276a3');am[1,col].set(xlabel='Native video time(s)',ylabel='End-neighbour gauge-chord angle(deg)')
 for a in list(ax[:,col])+list(am[:,col]):a.grid(alpha=.2)
 print(v,'exported',len(t),flush=True)
for a in ax[:,0]:a.legend(fontsize=7)
for a in am[:,0]:a.legend(fontsize=6)
fig.suptitle('Observable metal-grip kinematics | translations, rotations and tracking diagnostics',fontsize=15);fig.text(.5,.008,'Fixed initial-axis calibration; independent metal-texture ROIs. Rotation is CCW in x-right/y-up. Similarity scale is retained as a tracking/perspective diagnostic; rigid replay removes it.\nMetal-reference motion is observed; no claim that hidden core-end displacement or specimen-grip slip has been measured.',ha='center',fontsize=9);fig.tight_layout(rect=[0,.055,1,.96]);fm.suptitle('Material motion relative to the adjacent metal | useful evidence, not measured slip',fontsize=15);fm.text(.5,.005,'S1/S5 are interior root-adjacent ink marks, not interface fiducials. Relative motion includes core deformation, bending, geometry and possible interface effects.\nS1-S2/S4-S5 angles are optical gauge chords, not material section directors or clamped terminal rotations. No displacement/rotation fit to FEM is used.',ha='center',fontsize=9);fm.tight_layout(rect=[0,.07,1,.96])
for ext in ['png','pdf']:fig.savefig(R/'Figures'/f'01_Observed_Metal_Translation_Rotation.{ext}',dpi=200,bbox_inches='tight');fm.savefig(R/'Figures'/f'02_Material_Relative_Metal_Not_Slip.{ext}',dpi=200,bbox_inches='tight')
dump(R/'Data/Five_Specimens_BC_Summary.json',SUM);dump(R/'Data/Selected_Phase_BC_Observations.json',ALLSTAGES)
print('BC export complete')
