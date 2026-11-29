"""Select prescribed metal-pose targets using input displacement and fixed frames.

No model or experimental slit/shape value enters the target selector.
"""
from pathlib import Path
import sys,json,csv
sys.dont_write_bytecode=True
import numpy as np
from boundary_pose_solver import ROOT,dump,sha,PoseModel,ZERO,rotation,gauge_center_mean_angle,control_pose
EXP=ROOT.parent/'ExperimentBC/Data'
VIDEOS={'s10':'IMG_4069','span12':'IMG_4068','staggered6':'IMG_4070','s6':'IMG_4071','s24':'IMG_4072'}

def load_csv(p):
 with p.open(encoding='utf-8-sig',newline='')as f:return [{k:float(v)for k,v in r.items()}for r in csv.DictReader(f)]

def build(case,through='A'):
 video=VIDEOS[case];src=EXP/f'{video}_metal_rigid_pose_and_nominal_end_replay.csv';raw=load_csv(src)
 stages=json.loads((EXP/'Selected_Phase_BC_Observations.json').read_text(encoding='utf-8-sig'))
 selected=[r for r in stages if r['video']==video];selected.sort(key=lambda r:r['observed_native_frame'])
 lastframe=selected[1]['observed_native_frame']if through=='A'else selected[-1]['observed_native_frame']
 end=min(range(len(raw)),key=lambda k:abs(raw[k]['native_frame']-lastframe));available=np.arange(end+1)
 U=np.array([r['replay_Ucore_if_rigidly_attached_mm']for r in raw]);ids={0,end}
 # Common preregistered input shortening grid; exact measurements retained.
 for target in [2.,3.5,4.5,6.,8.4,10.,12.,14.,16.,18.,20.,22.,24.,26.]:
  hits=available[U[:end+1]>=target]
  if len(hits):
   k=int(hits[0]);q=[k]if not k else[k-1,k];ids.add(min(q,key=lambda i:abs(U[i]-target)))
 roles={0:'initial'}
 for j,r in enumerate(selected[:2]if through=='A'else selected):
  k=min(available,key=lambda k:abs(raw[k]['native_frame']-r['observed_native_frame']));ids.add(int(k));roles[int(k)]=['P_pre_observed_change','A_after_observed_change','B_later','C_final'][j]
 rows=[]
 for k in sorted(ids):
  r=raw[k];p=[r['bottom_nominal_core_dx_mm'],r['bottom_nominal_core_dy_mm'],r['top_nominal_core_dx_mm'],60.+r['top_nominal_core_dy_mm'],r['bottom_metal_rotation_ccw_rad'],r['top_metal_rotation_ccw_rad']]
  rows.append(dict(source_row=k,native_frame=int(r['native_frame']),time_s=r['video_time_s'],pose=p,role=roles.get(k,'prescribed_input_shortening_grid')))
 out=ROOT/'Data'/f'{case}_Metal_Path_Through_{through}.json'
 dump(out,dict(registration=dict(video=video,source_csv=src,source_sha256=sha(src),source_observability=EXP/f'{video}_BC_Registration_and_Observability.json',input_grid_shortening_mm=[2.,3.5,4.5,6.,8.4,10.,12.,14.,16.,18.,20.,22.,24.,26.],stage_input_selection='Initial and first raw measured crossing nearest each fixed prescribed input shortening; fixed pre/after/later/final photo frames mapped to nearest5Hz boundary frame. No output-state optimisation.',end=through,pose_order=['bottom_center_x_mm','bottom_center_y_mm','top_center_x_mm','top_center_y_mm','bottom_rotation_ccw_rad','top_rotation_ccw_rad'],reference='Nominal core bottom(0,0),top(0,60). Transformed by independently measured adjacent rigid metal.',assumption='Full hidden core end follows its metal with no slip/compliance; not an experimentally identified core-end pose.'),rows=rows))
 return out,rows

def qa():
 m=PoseModel('s10');rng=np.random.default_rng(1193);u=rng.normal(size=m.ndof)*.01
 # The adapter exactly recovers the frozen clamped node prescription.
 c=ZERO.copy();c[3]=51.6;m.pose=c;adapter=m.boundary(u,8.4);expected=u.copy().reshape(-1,2);expected[m.bottom]=0;expected[m.top]=[0,-8.4]
 boundary_error=float(np.max(abs(adapter-expected.ravel())))
 angle=.17;t=np.array([1.2,-.7]);R=rotation(angle);xy=m.X@R.T+t;ur=(xy-m.X).ravel();pose=np.r_[t,np.array([0,60])@R.T+t,angle,angle];m.pose=pose
 rigid_boundary_error=float(np.max(abs(m.boundary(ur,0)-ur)));a=m.evaluate(ur);g,gg=gauge_center_mean_angle(pose)
 result=dict(pass_boundary=boundary_error<1e-12,clamp_adapter_boundary_max_error_mm=boundary_error,rigid_boundary_max_error_mm=rigid_boundary_error,rigid_rotation_energy_Nmm=a['energy'],rigid_rotation_max_gradient_N=float(max(abs(a['gradient']))),rigid_gauge_identity_max_error=float(max(abs(g-ZERO))),gauge_uses_only_two_end_poses=True,backend='Frozen same actual mesh/analytical material/contact; adapter only changes prescribed full-face coordinates.',abaqus_release_check='Installed Abaqus2019 release command completes; actual solver license not claimed verified.')
 assert boundary_error<1e-12 and rigid_boundary_error<1e-12 and abs(a['energy'])<1e-10
 dump(ROOT/'QA/Pose_Adapter_Rigid_Motion_and_Clamp_Check.json',result)
 return result

if __name__=='__main__':
 print(qa())
 for case in VIDEOS:
  for through in ['A','C']:
   p,rows=build(case,through);print(case,through,len(rows),str(p))
