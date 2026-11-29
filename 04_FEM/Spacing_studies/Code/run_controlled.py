"""Registered axial-spacing/direction controls. True continuum, no hinge fitting."""
from pathlib import Path
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[key]='1'
import sys,json,time,hashlib,argparse
import numpy as np
from scipy.sparse.linalg import splu,spsolve_triangular
from scipy.sparse import diags
HERE=Path(__file__).resolve().parent; OUT=HERE.parent; ROOT=OUT.parent
SRC=ROOT/'Controlled_Parallel_Slit_Study_20261012/Continuum'
sys.path.insert(0,str(SRC))
import vendor_contact_solver as kernel
from continuum_model import Model as SparseModel

def dump(path,obj):
 def clean(v):
  if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
  if isinstance(v,(list,tuple)):return [clean(x) for x in v]
  if isinstance(v,np.ndarray):return v.tolist()
  if isinstance(v,np.generic):return v.item()
  return v
 Path(path).write_text(json.dumps(clean(obj),indent=2,allow_nan=False),encoding='utf-8')

DESIGNS={
 'A_uniform':('RLRLR',[20,35,50,65,80]),
 'B_short_ends':('RLRLR',[20,30,50,70,80]),
 'C_short_middle':('RLRLR',[20,40,50,60,80]),
 'D_one_flip':('RLLLR',[20,35,50,65,80]),
 'E_two_flip':('RRLLR',[20,35,50,65,80]),
}

class Model(kernel.Model):
 def stability(self,a,mode=False):
  K=a['H'][self.free][:,self.free];K=((K+K.T)*.5).tocsc()
  lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,options={'SymmetricMode':True})
  dv=lu.U.diagonal();err=lu.U-diags(dv)@lu.L.T
  ferr=float(np.linalg.norm(err.data)/max(np.linalg.norm(lu.U.data),1e-30));same=np.array_equal(lu.perm_r,lu.perm_c)
  tol=1e-12*max(abs(K.diagonal()));neg=np.flatnonzero(dv < -tol)
  if same and ferr<1e-9 and len(neg):
   directions=[]
   for j in neg[np.argsort(dv[neg])[:min(8,len(neg))]]:
    e=np.zeros(K.shape[0]);e[j]=1;z=spsolve_triangular(lu.L.T.tocsr(),e,lower=False,unit_diagonal=True)
    v=np.zeros_like(z);v[np.argsort(lu.perm_c)]=z;v/=np.linalg.norm(v);ray=float(v@(K@v))
    if ray < -tol:directions.append((ray,v))
   if directions:
    ray,v=min(directions,key=lambda z:z[0]);full=np.zeros(self.ndof);full[self.free]=v;full/=max(abs(full))
    return dict(positive_definite=False,negative_direction_curvature=ray,minimum_eigenvalue=ray,
      eigenvalue_role='Legacy field name; this value is a Rayleigh quotient of a certified negative LDL direction, NOT an eigenvalue.',
      negative_LDL_pivots=int(len(neg)),factor_symmetry_relative_error=ferr,stability_method='symmetric_LDL_inertia_and_direct_negative_direction'),full
  return SparseModel.stability(self,a,mode)
 def __init__(self,p):
  super().__init__(p);self.rotational=False
 def solve(self,U,start=None,maxiter=100,tol=1e-5):
  z=np.zeros(self.ndof) if start is None else start.copy().ravel()
  previous=-float(z.reshape(-1,2)[self.top,1].mean())
  z.reshape(-1,2)[:,1]-=(U-previous)*self.X[:,1]/self.p['H']
  return super().solve(U,z,maxiter=maxiter,tol=tol)
 def condensed(self,u,a):
  x=self.X+u.reshape(-1,2);D=np.zeros((len(self.mouth),self.ndof))
  for i,(lo,up) in enumerate(self.mouth):
   v=x[up]-x[lo];v/=np.linalg.norm(v);D[i,2*up:2*up+2]=v;D[i,2*lo:2*lo+2]=-v
  D=D[:,self.free];K=a['H'][self.free][:,self.free].tocsc();lu=splu(K)
  compliance=D@lu.solve(D.T);S=np.linalg.inv(compliance);S=(S+S.T)/2
  scale=np.sqrt(np.outer(np.diag(S),np.diag(S)));coupling=S/scale
  return dict(relaxed_aperture_stiffness_N_per_mm=S,normalized_relaxed_coupling=coupling,
              eigenvalues_relaxed_stiffness=np.linalg.eigvalsh(S))

def params(name,h=2.,penalty=80.):
 base=name.split('__')[0];side,y=DESIGNS[base]
 p=kernel.defaults(5);p.update(case_id=name,H=100.,W=12.5,depth=1.,cut_ratio=10.7/12.5,
 head_ratio=.2/12.5,gaps=[.3]*5,positions=(np.array(y)/100).tolist(),sides=side,
 mesh_h=h,penalty=penalty,max_strain=.26,symmetric_mesh=True)
 return p

def run(name,h=2.,step=.5,maxU=26.,penalty=80.,resume=False):
 p=params(name,h,penalty);folder=OUT/'Data'/name;folder.mkdir(parents=True,exist_ok=True)
 exists=(folder/'curve.json').exists()
 if exists and not resume:raise RuntimeError('Refusing to overwrite existing results '+name)
 m=Model(p);t0=time.time()
 registration=dict(parameters=p,axial_spacings_mm=np.diff(np.array(p['positions'])*p['H']),
 end_margins_mm=[20.,20.],boundary='Exact complete y=0 and y=100 faces: ux=0, bottom uy=0, top uy=-U. No clamped interior band.',
 material='Plane-stress compressible neo-Hookean, C10=.130872 MPa, D1=.153846 /MPa, unit thickness.',
 mesh='Conforming CPS3-equivalent constant-strain triangles; full analytic energy/gradient/Hessian; no hourglass energy.',
 contact='Conservative two-pass closest-segment penalty on each slit lips, adjacent outer faces and head halves; no friction. Remote nonlocal contact not included.',
 path='Displacement continuation of local energy minima. At an unstable stationary state sample +/- negative-mode perturbations. Lowest-energy converged stable sampled candidate; not a measured dynamic landing.',
 event_scope='A difference between sampled stable minima is a branch transition candidate, not a certified dynamic snap or snap-back.',
 observer='S1..S5 bottom to top; Euclidean aperture of fixed registered mouth nodes; P is S3 lower mouth material node.',
 condensation='At a converged unconstrained-aperture stationary state: Krel=(D Hfree^-1 D^T)^-1, D=gradient of each Euclidean mouth distance. Smooth reached contact chart only. Cross coupling normalized by sqrt(Kii Kjj); not next-contact-release resistance.',
 source_hashes={n:hashlib.sha256((SRC/n).read_bytes()).hexdigest() for n in ['vendor_contact_solver.py','continuum_energy.py','continuum_model.py']},
 controls='B versus C has same axial spacing multiset [10,10,20,20], identical total length/end margins/directions. A versus E flips S2/S3 and preserves three R/two L. D changes R/L population and is a separate one-flip perturbation.',
 code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 dump(folder/('resume_registration.json' if exists else 'registration.json'),registration)
 np.savez_compressed(folder/'mesh.npz',X=m.X,C=m.C,mouth=m.mouth,bottom=m.bottom,top=m.top)
 rows=json.loads((folder/'curve.json').read_text()) if exists else []
 states=list(np.load(folder/'states.npz')['U']) if exists else []
 u=states[-1].ravel() if states else np.zeros(m.ndof);prev=rows[-1]['U'] if rows else 0.
 targets=[float(v) for v in np.arange(0,maxU+step/2,step) if not rows or v>prev+1e-9];refines=0
 while targets:
  U=float(targets.pop(0));un,a,info=m.solve(U,u,maxiter=90,tol=2e-5)
  if not info['converged'] and U>prev+.03 and refines<4:
   targets[0:0]=[(prev+U)/2,U];refines+=1;continue
  st,mode=m.stability(a) if info['converged'] else ({'positive_definite':False},None)
  if mode is not None:
   source=dict(U_mm=U,energy=a['energy'],stability=st);candidates=[];attempts=[]
   for amplitude in [.01,.1,.5,2.]:
    for sign in [-1,1]:
     ue,ae,ie=m.solve(U,un+sign*amplitude*mode,maxiter=140,tol=2e-5)
     se,_=m.stability(ae) if ie['converged'] else ({'positive_definite':False},None)
     attempts.append(dict(amplitude_mm=amplitude,sign=sign,info=dict(ie),stable=se['positive_definite']))
     if ie['converged'] and se['positive_definite']:candidates.append((ue,ae,ie,se))
    if candidates:break
   if candidates:
    un,a,info,st=min(candidates,key=lambda x:x[1]['energy']);info['unstable_source']=source
   info['mode_relaxation_attempts']=attempts
  row=m.metrics(un,a,U);row.update(info);row.update(st)
  row['point_P_displacement_mm']=un.reshape(-1,2)[m.mouth[2,0]].tolist()
  row['mouth_displacements_mm']=un.reshape(-1,2)[m.mouth].tolist()
  row['elapsed_s']=time.time()-t0
  if info['converged'] and st['positive_definite']:row.update(m.condensed(un,a))
  rows.append(row);states.append(un.reshape(-1,2));dump(folder/'curve.json',rows)
  np.savez_compressed(folder/'states.npz',U=np.array(states))
  print(name,'frame',len(rows),'U',round(U,4),'res',round(info['residual'],8),'stable',st['positive_definite'],'gaps',np.round(row['gaps'],2),'sec',round(time.time()-t0,1),flush=True)
  if not info['converged'] or not st['positive_definite']:break
  u=un;prev=U;refines=0
 complete=not targets and rows[-1]['converged'] and rows[-1]['positive_definite']
 dump(folder/'status.json',dict(completed=complete,last_U_mm=rows[-1]['U'],frames=len(rows),elapsed_s=time.time()-t0,node_count=len(m.X),element_count=len(m.C)))

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('names',nargs='+');ap.add_argument('--h',type=float,default=2.);ap.add_argument('--step',type=float,default=.5);ap.add_argument('--maxU',type=float,default=26.);ap.add_argument('--penalty',type=float,default=80.);ap.add_argument('--resume',action='store_true');arg=ap.parse_args()
 for name in arg.names:run(name,arg.h,arg.step,arg.maxU,arg.penalty,arg.resume)
