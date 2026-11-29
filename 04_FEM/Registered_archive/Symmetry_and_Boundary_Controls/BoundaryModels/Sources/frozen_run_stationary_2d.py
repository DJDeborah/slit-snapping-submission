"""Independent stationary continuation on the actual native 5-slit mesh.

Analytical neo-Hookean plane-stress triangle energy, gradient and Hessian.
Uses the manuscript's conservative two-pass contact energy. Reached minima
are independently continued from zero; native deformed fields are NOT seeds.
"""
from pathlib import Path
import os,sys,json,time,hashlib,argparse,importlib.util
sys.dont_write_bytecode=True
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from scipy.sparse import eye,diags
from scipy.sparse.linalg import splu,spsolve_triangular,eigsh
ROOT=Path(__file__).resolve().parents[1]
WORK=Path('H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence')
SRC=ROOT/'Sources'
sys.path.insert(0,str(SRC));sys.path.insert(0,str(ROOT/'Code'))
from vendor_contact_solver import Model as Base
from continuum_energy import ContinuumEnergy
from native_2d_api import load_case,CASES
from prepare_native_2d import clean,dump,sha

class ActualModel(Base):
 def __init__(self,name):
  self.data=load_case(name);self.reg=self.data['registration'];self.X=self.data['reference_xy_mm'].copy();self.C=self.data['triangles'].copy()
  # Reflection changes orientation; analytic element Jacobians accept either,
  # but keep CCW to agree with native CPS3 convention.
  signed=np.cross(self.X[self.C[:,1]]-self.X[self.C[:,0]],self.X[self.C[:,2]]-self.X[self.C[:,0]])
  self.C[signed<0]=self.C[signed<0][:,[0,2,1]]
  self.p=dict(H=60.,W=7.5,depth=12.,C10=.130872,D1=.153846,penalty=80.,contact_mode='closest')
  self.mouth=self.data['mouth_node_indices'];self.bottom=np.flatnonzero(abs(self.X[:,1])<1e-4);self.top=np.flatnonzero(abs(self.X[:,1]-60)<1e-4)
  self.ndof=2*len(self.X);self.fixed=np.unique(np.r_[2*self.bottom,2*self.bottom+1,2*self.top,2*self.top+1]);self.free=np.setdiff1d(np.arange(self.ndof),self.fixed)
  self.material=ContinuumEnergy(self.X,self.C,self.p['C10'],self.p['D1'],self.p['depth'])
  self.lips=[];self.contact_samples=[];adj={}
  for a,b in self.data['boundary_edges']:adj.setdefault(int(a),[]).append(int(b));adj.setdefault(int(b),[]).append(int(a))
  def extend(lip,anchor,inside,mode,yc,sign):
   prev=anchor;cur=next(i for i in adj[anchor] if i!=inside);out=[];length=0.
   for _ in range(1000):
    length+=float(np.linalg.norm(self.X[cur]-self.X[prev]))
    if mode=='outer' and (length>1.8 or abs(self.X[cur,0]-self.X[anchor,0])>1e-5):break
    if mode=='head' and sign*(self.X[cur,1]-yc)>-1e-7:break
    out.append(cur)
    if mode=='head' and abs(self.X[cur,1]-yc)<1e-7:break
    nxt=next(i for i in adj[cur] if i!=prev);prev,cur=cur,nxt
   return np.array(out,int)
  for rec in self.reg['lip_registration']:
   pair=[]
   for key in ['lower_lip_node_indices_root_to_mouth','upper_lip_node_indices_root_to_mouth']:
    li=np.array(rec[key],int);li=li[np.argsort(self.X[li,0])];pair.append(li)
   lower,upper=pair;self.lips.append((lower,upper));yc=float(self.X[self.mouth[len(self.lips)-1],1].mean())
   for slave,master,sign in [(upper,lower,1),(lower,upper,-1)]:
    side=1 if abs(self.X[master[-1],0]-3.75)<1e-4 else -1
    mi=-1 if side==1 else 0;ri=0 if side==1 else -1
    mout=extend(master,int(master[mi]),int(master[-2] if side==1 else master[1]),'outer',yc,sign)
    mhead=extend(master,int(master[ri]),int(master[1] if side==1 else master[-2]),'head',yc,sign)
    sout=extend(slave,int(slave[mi]),int(slave[-2] if side==1 else slave[1]),'outer',yc,-sign)
    master=np.r_[mhead[::-1],master,mout] if side==1 else np.r_[mout[::-1],master,mhead]
    slave=np.r_[slave,sout] if side==1 else np.r_[sout[::-1],slave]
    lens=np.linalg.norm(np.diff(self.X[slave],axis=0),axis=1);w=(np.r_[lens,0]+np.r_[0,lens])/2
    self.contact_samples.append((slave,master,sign,w*.5*self.p['penalty']*self.p['depth'],np.zeros(len(slave),int)))
 def solve(self,U,start=None,maxiter=75,tol=1e-5):
  z=np.zeros(self.ndof) if start is None else np.array(start).copy().ravel();prev=-float(z.reshape(-1,2)[self.top,1].mean());z.reshape(-1,2)[:,1]-=(U-prev)*self.X[:,1]/60.
  return super().solve(U,z,maxiter=maxiter,tol=tol)
 def stability(self,a,mode=False):
  K=a['H'][self.free][:,self.free];K=((K+K.T)*.5).tocsc();lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,options={'SymmetricMode':True});dv=lu.U.diagonal();err=lu.U-diags(dv)@lu.L.T
  ferr=float(np.linalg.norm(err.data)/max(np.linalg.norm(lu.U.data),1e-30));same=np.array_equal(lu.perm_r,lu.perm_c);tol=1e-12*max(abs(K.diagonal()));neg=np.flatnonzero(dv < -tol)
  info=dict(positive_definite=bool(same and ferr<1e-9 and np.all(dv>tol)),minimum_LDL_pivot=float(dv.min()),negative_LDL_pivots=int(len(neg)),factor_symmetry_relative_error=ferr,stability_method='symmetric_sparse_LDL_inertia',row_column_permutations_equal=bool(same))
  if info['positive_definite']:return info,None
  if same and ferr<1e-9 and len(neg):
   dirs=[]
   for j in neg[np.argsort(dv[neg])[:min(8,len(neg))]]:
    e=np.zeros(K.shape[0]);e[j]=1;z=spsolve_triangular(lu.L.T.tocsr(),e,lower=False,unit_diagonal=True);v=np.zeros_like(z);v[np.argsort(lu.perm_c)]=z;v/=np.linalg.norm(v);ray=float(v@(K@v))
    if ray< -tol:dirs.append((ray,v))
   if dirs:
    ray,v=min(dirs,key=lambda x:x[0]);full=np.zeros(self.ndof);full[self.free]=v;full/=max(abs(full));info['negative_direction_curvature_N_per_mm']=ray;return info,full
  return info,None

def run(name,maxU=8.4,step=.6):
 folder=ROOT/'Stationary'/name;folder.mkdir(parents=True,exist_ok=True);m=ActualModel(name);t0=time.time()
 registration=dict(case=name,video=CASES[name],parameters=m.p,native_geometry_registration=m.reg,source_energy=SRC/'continuum_energy.py',source_energy_sha256=sha(SRC/'continuum_energy.py'),source_contact=SRC/'vendor_contact_solver.py',source_contact_sha256=sha(SRC/'vendor_contact_solver.py'),code_sha256=sha(__file__),boundary='Full actual core bottom fixed x,y; full actual core top x0,y=-U. No T stems.',contact='Conservative two-pass closest-segment penalty; actual registered straight lips, circular-head halves and up to1.8mm adjacent actual outer walls; frictionless. Remote nonlocal contact excluded. Penalty numerical control80MPa/mm.',path='Previous converged stationary state, beginning at zero. No native deformed-state seeds and no event calibration. Perturbed negative directions attempted at loss of positive definiteness. Local stable minimum selector is not a dynamic landing prediction.',maxU_mm=maxU,nominal_step_mm=step,root_slit_kerf_mm=.18,root_radius_mm=.12,material_label='paper homogeneous material, not independently calibrated printed TPU constitutive law')
 dump(folder/'registration.json',registration);np.savez_compressed(folder/'mesh.npz',X=m.X,C=m.C,mouth=m.mouth,bottom=m.bottom,top=m.top)
 targets=list(np.arange(0,maxU+step*.5,step));u=np.zeros(m.ndof);rows=[];states=[];prev=0.;refines=0
 while targets:
  U=float(targets.pop(0));un,a,inf=m.solve(U,u,maxiter=65,tol=2e-5)
  if not inf['converged'] and U>prev+.025 and refines<3:targets[0:0]=[(prev+U)/2,U];refines+=1;continue
  st,mode=m.stability(a) if inf['converged'] else ({'positive_definite':False},None)
  if mode is not None:
   candidates=[];attempts=[];source=dict(energy=a['energy'],stability=st)
   for amp in [.005,.05,.25]:
    for sign in [-1,1]:
     ue,ae,ie=m.solve(U,un+sign*amp*mode,maxiter=65,tol=2e-5);se,_=m.stability(ae) if ie['converged'] else ({'positive_definite':False},None);attempts.append(dict(amplitude_mm=amp,sign=sign,info=ie,stability=se))
     if ie['converged'] and se['positive_definite']:candidates.append((ue,ae,ie,se))
    if candidates:break
   if candidates:un,a,inf,st=min(candidates,key=lambda q:q[1]['energy'])
   inf['unstable_stationary_source']=source;inf['escape_attempts']=attempts
  met=m.metrics(un,a,U);met.update(inf);met.update(st);met['elapsed_s']=time.time()-t0;rows.append(met);states.append(un.reshape(-1,2).copy());dump(folder/'curve.json',rows);np.savez_compressed(folder/'states.npz',U=np.array(states))
  print(name,'frame',len(rows),'U',U,'conv',inf['converged'],'stable',st['positive_definite'],'res',round(inf['residual'],6),'gaps',np.round(met['gaps'],3),'elapsed',round(time.time()-t0,1),flush=True)
  if not inf['converged'] or not st['positive_definite']:break
  u=un;prev=U;refines=0
 dump(folder/'status.json',dict(completed=not targets and rows[-1]['converged'] and rows[-1]['positive_definite'],frames=len(rows),last_core_U_mm=rows[-1]['U'],elapsed_s=time.time()-t0))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('cases',nargs='+',choices=list(CASES));ap.add_argument('--step',type=float,default=.6);ap.add_argument('--maxU',type=float,default=8.4);arg=ap.parse_args()
 for case in arg.cases:run(case,arg.maxU,arg.step)
