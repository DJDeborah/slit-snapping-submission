"""Frozen-parameter nested kinematic ablations of the registered 29-DOF model.

No response fitting. Fixed-U continuation selects a locally connected stable
minimum. A minimised finite jump is a candidate landing, not a dynamics result.
"""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
import sys,json,csv,time,hashlib,shutil
import numpy as np
from scipy.linalg import null_space
from scipy.optimize import root,minimize
ROOT=Path(__file__).resolve().parents[1]
ORIGINAL_SOURCE=Path(r'H:/OneDriveTemp/D2/Research/slide6/2026-9-18 Full Mathematical Derivation/Inputs/frozen_models')
SOURCE=ROOT/'Sources' if (ROOT/'Sources/portable_model.py').exists() else ORIGINAL_SOURCE
sys.path.insert(0,str(SOURCE))
from portable_model import Model

def restrictions(m,variant):
 I=np.eye(m.N);rows=[]
 for ea,eb in [(1,2),(3,4),(5,6)]:
  a,mid,_=m.elastic[ea];_,b,_=m.elastic[eb]
  pa,pm,pb=[I[m.DIDX[n]] for n in [a,mid,b]]
  ba,bb=I[m.BIDX[ea]],I[m.BIDX[eb]]
  La=np.linalg.norm(m.ref[mid]-m.ref[a]);Lb=np.linalg.norm(m.ref[b]-m.ref[mid])
  assert abs(La-Lb)<1e-8
  if variant=='rotation_slaved':rows.append(pm-(pa+pb)/2)
  elif variant=='one_element':
   # Restriction of one global quadratic director field to two equal halves.
   rows.extend([pm-.75*(ba+bb)+.25*(pa+pb),bb-ba-.5*(pb-pa),I[ea]-I[eb]])
  elif variant=='straight':
   # One stretching straight carrier per intact span. Slit and terminal laws remain.
   rows.extend([pm-pa,pb-pa,ba-pa,bb-pa,I[ea]-I[eb]])
  elif variant!='full':raise ValueError(variant)
 R=np.array(rows).reshape(-1,m.N)
 return R,np.eye(m.N) if not len(rows) else null_space(R)

class Reduced:
 def __init__(self,case,variant):
  self.case=case;self.variant=variant;self.m=Model(case)
  if variant=='full_noV':self.m.barrier_b=0.
  self.R,self.P=restrictions(self.m,'full' if variant=='full_noV' else variant);self.n=self.P.shape[1]
  self.T=np.eye(self.m.N)[self.m.TIDX]@self.P
 def energy(self,z):
  E,g,H=self.m.energy(self.P@z);return E,self.P.T@g,self.P.T@H@self.P
 def geo(self,z,U):
  c,J,H,*_=self.m.geometry(self.P@z,U)
  return c,J@self.P,np.einsum('ia,kij,jb->kab',self.P,H,self.P,optimize=True)
 def matrices(self,z,U,chart,lm=None):
  active=[i for i,x in enumerate(chart) if x=='C'];A=self.T[active];c,J,H=self.geo(z,U);C=np.vstack([J,A]);E,g,He=self.energy(z)
  if lm is None:lm=np.linalg.lstsq(C.T,-g,rcond=None)[0]
  HL=He+np.einsum('k,kij->ij',lm[:2],H);Z=null_space(C)
  val,vec=np.linalg.eigh(Z.T@HL@Z)
  return active,C,lm,HL,Z,val,vec
 def solve(self,z0,U,chart):
  active=[i for i,x in enumerate(chart) if x=='C'];A=self.T[active];lb=self.m.lb[active]
  def fun(y):
   z=y[:self.n];c,J,H=self.geo(z,U);E,g,He=self.energy(z)
   return np.r_[g+J.T@y[self.n:self.n+2]+A.T@y[self.n+2:],c,A@z-lb]
  def jac(y):
   z=y[:self.n];c,J,H=self.geo(z,U);C=np.vstack([J,A]);HL=self.energy(z)[2]+np.einsum('k,kij->ij',y[self.n:self.n+2],H)
   return np.block([[HL,C.T],[C,np.zeros((len(C),len(C)))]])
  C=np.vstack([self.geo(z0,U)[1],A]);lm=np.linalg.lstsq(C.T,-self.energy(z0)[1],rcond=None)[0]
  sol=root(fun,np.r_[z0,lm],jac=jac,tol=1e-10)
  z=sol.x[:self.n];res=float(np.max(abs(fun(sol.x))))
  active,C,lm,HL,Z,val,vec=self.matrices(z,U,chart,sol.x[self.n:])
  gaps=self.T@z-self.m.lb;p=np.zeros(2);p[active]=-lm[2:]
  return dict(z=z,chart=chart,U=U,residual=res,gaps=gaps,p=p,lambda_min=float(val[0]),mode=Z@vec[:,0],lm=lm,energy=self.energy(z)[0])
 def valid(self,r):
  return r['residual']<2e-9 and min(r['gaps'])>-2e-8 and min(r['p'])>-2e-9 and r['lambda_min']>-1e-10
 def active_solve(self,z,U,chart):
  visited=set();trials=[]
  for _ in range(6):
   if chart in visited:break
   visited.add(chart);r=self.solve(z,U,chart);trials.append(r)
   if self.valid(r):return r,trials
   if r['residual']>1e-7:break
   new=list(chart)
   for i,c in enumerate(chart):
    if c=='O' and r['gaps'][i]<-1e-8:new[i]='C'
    if c=='C' and r['p'][i]<-1e-9:new[i]='O'
   if ''.join(new)==chart:break
   chart=''.join(new);z=r['z']
  return None,trials
 def descend(self,z,U,scale=1):
  con=[{'type':'eq','fun':lambda z:self.geo(z,U)[0],'jac':lambda z:self.geo(z,U)[1]},
       {'type':'ineq','fun':lambda z:self.T@z-self.m.lb,'jac':lambda z:self.T}]
  sol=minimize(lambda z:self.energy(z)[0]*1e4,z,jac=lambda z:self.energy(z)[1]*1e4,constraints=con,
   method='SLSQP',options={'ftol':1e-12,'maxiter':500})
  ch=''.join('C' if x<2e-6 else 'O' for x in self.T@sol.x-self.m.lb)
  rr,tt=self.active_solve(sol.x,U,ch)
  return rr
 def pack(self,r):
  q=self.P@r['z'];x,_=self.m.observables(q);nodes=self.m.geometry(q,0)[3]
  aperture=[float(np.linalg.norm(nodes['R'+str(2*i+2)]-nodes['R'+str(2*i+1)])*self.m.S) for i in range(2)]
  return {k:(v.tolist() if isinstance(v,np.ndarray) else float(v) if isinstance(v,np.floating) else v) for k,v in dict(
    U=r['U'],chart=r['chart'],residual=r['residual'],gaps_rad=r['gaps'],contact_resistance=r['p'],lambda_min=r['lambda_min'],energy=r['energy'],reaction=r['lm'][1]/self.m.S,
    q=q,x_mm=x,mouth_distance_mm=aperture,theta=q[self.m.TIDX],restriction_max=float(max(abs(self.R@q))) if len(self.R) else 0).items()}

def run(case,variant,step=.1,umax=24.2):
 t0=time.time();model=Reduced(case,variant);z=np.zeros(model.n);chart='OO';records=[];transitions=[];failed=[]
 previous=None
 for U in np.round(np.arange(0,umax+step/2,step),9):
  rr,trials=model.active_solve(z,float(U),chart)
  if rr is None:
   starts=[z]
   for r in trials[-2:]:
    if r['residual']<1e-7:
     starts.extend([r['z']+.01*r['mode'],r['z']-.01*r['mode']])
   candidates=[]
   for zz in starts:
    r=model.descend(zz,float(U))
    if r is not None:candidates.append(r)
   if not candidates:
    failed.append({'U':float(U),'trials':[{'chart':v['chart'],'residual':v['residual'],'lambda':v['lambda_min'],'gaps':v['gaps'].tolist(),'p':v['p'].tolist()} for v in trials]});break
   # Connected local minimisation from previous occupied state is the default.
   rr=candidates[0]
  pack=model.pack(rr)
  if previous is not None:
   if chart!=rr['chart'] or max(abs(np.array(pack['x_mm'])-np.array(previous['x_mm'])))>2:
    transitions.append({'bracket_U_mm':[previous['U'],float(U)],'chart_before':chart,'chart_after':rr['chart'],'delta_x_mm':(np.array(pack['x_mm'])-np.array(previous['x_mm'])).tolist(),'delta_theta':(np.array(pack['theta'])-np.array(previous['theta'])).tolist()})
  records.append(pack);z=rr['z'];chart=rr['chart'];previous=pack
 result={'case':case,'variant':variant,'step_mm':step,'umax':umax,'dimension_before_closure':model.n,'restriction_matrix':model.R.tolist(),
  'parameter_policy':('Only identified local nonquadratic root potential removed; full kinematics and all other inputs frozen.' if variant=='full_noV' else 'Identical frozen energy, geometry, contact bounds and terminal conditions within each case; only admissible carrier kinematics are restricted. No refit.'),
  'status':'complete' if not failed else 'unresolved','failed':failed,'transitions':transitions,'states':records,'seconds':time.time()-t0,
  'scope':'Equilibrium local continuation and candidate minimum landing; not a dynamically selected path or independent FEM validation.'}
 out=ROOT/'Data'/f'{case}_{variant}_h{step:g}.json';out.write_text(json.dumps(result,indent=2),encoding='utf8')
 print(case,variant,result['status'],len(records),'steps',round(result['seconds'],2),'s',transitions,flush=True)
 return result

if __name__=='__main__':
 case=sys.argv[1] if len(sys.argv)>1 else 'RL_T8_B8'
 variant=sys.argv[2] if len(sys.argv)>2 else 'full'
 step=float(sys.argv[3]) if len(sys.argv)>3 else .1
 run(case,variant,step)
