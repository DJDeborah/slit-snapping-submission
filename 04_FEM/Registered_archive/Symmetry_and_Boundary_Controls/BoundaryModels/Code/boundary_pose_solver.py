"""Rigid-grip-driven core-face sensitivity using the frozen independent 2D energy.

All prescribed poses are measured outside the slit-output region. Assigning a
metal grip pose to its hidden core end is an explicit no-interface-slip
assumption, not an identified experimental boundary condition.
"""
from pathlib import Path
import os,sys,json,time,argparse,hashlib,copy
sys.dont_write_bytecode=True
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
OLD=Path('F:/CodexOutputs/五样件定量叠图/TwoDModel')
sys.path.insert(0,str(OLD/'Code'))
from run_stationary_2d import ActualModel,dump,sha
from vendor_contact_solver import Model as Base
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Sources'))
from contact_endpoint_tolerant import Model as EndpointTolerantContact

def rotation(theta):
 c,s=np.cos(theta),np.sin(theta)
 return np.array([[c,-s],[s,c]])

def pose_array(bottom_center,top_center,bottom_angle=0.,top_angle=0.):
 return np.r_[bottom_center,top_center,bottom_angle,top_angle].astype(float)

ZERO=pose_array([0.,0.],[0.,60.])

def gauge_center_mean_angle(pose):
 """Only remove instantaneous global rigid pose defined by the two grip poses."""
 b,t=pose[:2],pose[2:4];angle=(pose[4]+pose[5])/2
 mid=(b+t)/2;R=rotation(-angle)
 return np.r_[(b-mid)@R.T+[0.,30.],(t-mid)@R.T+[0.,30.],pose[4:]-angle],dict(angle_rad=float(angle),midpoint_xy_mm=mid)

def control_pose(pose,mode):
 """All controls use the same input progress; no slit-output-dependent selector."""
 p=np.array(pose,float)
 if mode=='grip_replay':return p
 if mode=='clamp_same_vertical':
  return pose_array([0.,0.],[0.,p[3]-p[1]])
 if mode=='My_reflected':
  return pose_array([p[2],60.-p[3]],[p[0],60.-p[1]],-p[5],-p[4])
 if mode=='My_symmetric':
  q=control_pose(p,'My_reflected');return (p+q)/2
 if mode=='Mx_grip_probe':
  p[[0,2,4,5]]*=-1;return p
 raise ValueError(mode)

class PoseModel(ActualModel):
 def __init__(self,name):
  super().__init__(name);self.pose=ZERO.copy()
 def prescribed_extension(self,pose):
  # Exact prescribed rigid end sections, linearly extended only to seed interior.
  t=np.clip(self.X[:,1]/60.,0.,1.);rb=self.X.astype(float);rt=rb-[0.,60.]
  ub=rb@rotation(pose[4]).T-rb+pose[:2]
  ut=rt@rotation(pose[5]).T-rt+pose[2:4]-[0.,60.]
  return ((1-t[:,None])*ub+t[:,None]*ut).ravel()
 def contact(self,u,tangent):
  return EndpointTolerantContact.contact(self,u,tangent)
 def boundary(self,u,U):
  v=np.array(u).copy().ravel();prescribed=self.prescribed_extension(self.pose)
  v[self.fixed]=prescribed[self.fixed];return v
 def solve_pose(self,pose,start=None,previous_pose=None,maxiter=100,tol=2e-5):
  self.pose=np.array(pose,float)
  prev=ZERO if previous_pose is None else np.asarray(previous_pose)
  z=np.zeros(self.ndof)if start is None else np.array(start).copy().ravel()
  z+=self.prescribed_extension(self.pose)-self.prescribed_extension(prev)
  U=60.-(self.pose[3]-self.pose[1])
  return Base.solve(self,float(U),z,maxiter=maxiter,tol=tol)
 def pose_metrics(self,u,a):
  U=60.-(self.pose[3]-self.pose[1]);r=self.metrics(u,a,U)
  f=a['gradient'].reshape(-1,2);xy=self.X+u.reshape(-1,2)
  r['prescribed_pose']=self.pose.copy()
  r['bottom_reaction_xy_N']=f[self.bottom].sum(axis=0)
  r['top_reaction_xy_N']=f[self.top].sum(axis=0)
  for ids,center,key in [(self.bottom,self.pose[:2],'bottom'),(self.top,self.pose[2:4],'top')]:
   q=xy[ids]-center;r[key+'_reaction_moment_Nmm']=float(np.sum(q[:,0]*f[ids,1]-q[:,1]*f[ids,0]))
  r['force_balance_xy_N']=f[self.bottom].sum(axis=0)+f[self.top].sum(axis=0)
  # Retain all true material-mouth pairs and non-neighbour d24 separately.
  mouth=xy[self.mouth];r['g3_mm']=float(np.linalg.norm(mouth[2,1]-mouth[2,0]));r['d24_mm']=float(np.linalg.norm(mouth[1,1]-mouth[3,0]))
  return r

def qualify_solve(m,pose,start,previous_pose):
 un,a,info=m.solve_pose(pose,start,previous_pose);st,mode=m.stability(a);attempts=[];candidates=[]
 if mode is not None:
  for amplitude in [.02,.2,1.]:
   for sign in [-1,1]:
    effective=amplitude;seed=None
    for _ in range(12):
     trial=un+sign*effective*mode
     try:m.evaluate(trial,False);seed=trial;break
     except ValueError:effective*=.5
    if seed is None:
     attempts.append(dict(amplitude_mm=amplitude,sign=sign,failed='No positive-detF trial after12halvings'));continue
    ue,ae,ie=m.solve_pose(pose,seed,pose);se,_=m.stability(ae)
    attempts.append(dict(amplitude_mm=amplitude,effective_amplitude_mm=effective,sign=sign,info=copy.deepcopy(ie),stability=dict(se),energy_Nmm=ae['energy']))
    if ie['converged']and se['positive_definite']:candidates.append((ue,ae,ie,se))
   if candidates:break
  if candidates:un,a,info,st=min(candidates,key=lambda z:z[1]['energy'])
 if not info['converged']:
  ur,ar,ir=m.solve_pose(pose,un,pose,maxiter=200);sr,_=m.stability(ar)
  info['same_load_polish']=dict(ir,stability=sr)
  if ar['energy']<=a['energy']+1e-8:un,a,info,st=ur,ar,ir,sr
 info['negative_direction_attempts']=attempts
 return un,a,info,st

def run(case,inputfile,mode):
 inp=json.loads(Path(inputfile).read_text(encoding='utf-8-sig'));folder=ROOT/'Runs'/case/mode;folder.mkdir(parents=True,exist_ok=True)
 m=PoseModel(case);rows=[];states=[];u=np.zeros(m.ndof);prev=ZERO.copy();t0=time.time()
 registration=dict(case=case,mode=mode,input_file=str(inputfile),input_sha256=sha(inputfile),code_sha256=sha(__file__),backend_sources={str(p):sha(p)for p in [OLD/'Code/run_stationary_2d.py',OLD/'Sources/vendor_contact_solver.py',ROOT/'Sources/contact_endpoint_tolerant.py',OLD/'Sources/continuum_energy.py']},material=m.p,geometry_source=m.reg,boundary_node_count=dict(bottom=len(m.bottom),top=len(m.top)),boundary_node_indices=dict(bottom=m.bottom,top=m.top),dof=dict(total=m.ndof,fixed=len(m.fixed),free=len(m.free)),assumption='Each hidden full core-end cross-section follows the independently tracked rigid metal grip; interface slip, grip/stem compliance and end warping are not identified. This is a limiting displacement-transfer sensitivity, not a completed experimental BVP.',path_strategy='From zero/previous internally found stationary state. Predefined +/-negative directions amplitudes .02,.2,1mm; lowest energy stable internally computed candidate. No native or experimental shape seeds.',gauge='Measured endpoints first centered and rotated by their mean rigid grip angle. Pure global rigid-gauge removal; uses no slit, marker or contour outputs.',comparison='clamp_same_vertical uses same endpoint vertical separation at the same measured time; all other geometry/material/contact/path strategy unchanged.',contact='Same conservative local two-pass closest-segment penalty80MPa/mm as frozen2D energy model; endpoint projection in [-1e-10,1+1e-10] treated as on-segment to remove rigid-rotation floating-point artifacts; both BC modes share this fix. No nonlocal all-exterior contact.',stability='LDL of the current smooth local contact chart; not a one-sided unilateral-contact or dynamic landing certificate.',input_registration=inp.get('registration',{}))
 dump(folder/'registration.json',registration)
 np.savez_compressed(folder/'mesh.npz',X=m.X,C=m.C,mouth=m.mouth,bottom=m.bottom,top=m.top,boundary_edges=m.data['boundary_edges'])
 for k,rec in enumerate(inp['rows']):
  p=np.array(rec['pose'],float);g,gauge=gauge_center_mean_angle(p);target=control_pose(g,mode)
  un,a,info,st=qualify_solve(m,target,u,prev)
  r=m.pose_metrics(un,a);r.update(info);r.update(st);r.update(input_index=k,input_native_frame=rec.get('native_frame'),input_time_s=rec.get('time_s'),input_role=rec.get('role','path'),raw_input_pose=p,gauge=gauge,elapsed_s=time.time()-t0)
  r['state_status']='accepted_stationary_contact_chart_minimum'if r['converged']and r['positive_definite']else'provisional_relaxed_candidate'
  rows.append(r);states.append(un.reshape(-1,2).copy());u=un;prev=target
  dump(folder/'curve.json',rows);np.savez_compressed(folder/'states.npz',U=np.array(states),xy=np.array(states)+m.X,prescribed_pose=np.array([r['prescribed_pose']for r in rows]))
  print(case,mode,k,'frame',rec.get('native_frame'),'U',round(r['U'],4),'conv',r['converged'],'stable',r['positive_definite'],'res',round(r['residual'],8),'g',np.round(r['gaps'],2),'sec',round(r['elapsed_s'],1),flush=True)
 dump(folder/'status.json',dict(targets_reached=len(rows)==len(inp['rows']),all_targets_converged=all(r['converged']for r in rows),all_chart_positive_LDL=all(r['positive_definite']for r in rows),frames=len(rows),elapsed_s=time.time()-t0))
 return folder

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('inputfile');p.add_argument('--mode',choices=['grip_replay','clamp_same_vertical','My_reflected','My_symmetric','Mx_grip_probe'],default='grip_replay');a=p.parse_args();run(a.case,a.inputfile,a.mode)
