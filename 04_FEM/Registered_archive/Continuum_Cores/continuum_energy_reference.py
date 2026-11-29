"""Analytical plane-stress neo-Hookean energy, gradient and sparse Hessian.

Uses original CPS3/CPS4 geometry and material, with one/ four quadrature
points respectively. Thickness stretch is relaxed pointwise, and its exact
Schur complement is retained in the in-plane material Hessian. Contact is
not hidden in this material evaluator: Abaqus supplies the contact branch.
"""
from pathlib import Path
import os
for name in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[name]='1'
import numpy as np
from scipy.sparse import coo_matrix

def derivatives5(v,c10,d1):
 a,b,c,d,t=v.T;det=a*d-b*c;J=det*t;I=(v*v).sum(axis=1)
 gI=2*v;gJ=np.column_stack([d*t,-c*t,-b*t,a*t,det]);wI=c10*J**(-2/3);wJ=-2/3*c10*I*J**(-5/3)+2*(J-1)/d1
 g=wI[:,None]*gI+wJ[:,None]*gJ
 hJ=np.zeros((len(v),5,5));hJ[:,0,3]=hJ[:,3,0]=t;hJ[:,1,2]=hJ[:,2,1]=-t
 hJ[:,:4,4]=np.column_stack([d,-c,-b,a]);hJ[:,4,:4]=hJ[:,:4,4]
 wIJ=-2/3*c10*J**(-5/3);wJJ=10/9*c10*I*J**(-8/3)+2/d1
 h=2*wI[:,None,None]*np.eye(5)+wJ[:,None,None]*hJ
 h+=wIJ[:,None,None]*(gI[:,:,None]*gJ[:,None,:]+gJ[:,:,None]*gI[:,None,:])+wJJ[:,None,None]*gJ[:,:,None]*gJ[:,None,:]
 return g,h

class ContinuumEnergy:
 def __init__(self,X,C,c10,d1,depth=1):
  self.X=np.asarray(X,float);self.C=np.asarray(C,int);self.c10=c10;self.d1=d1;self.depth=depth;self.N=2*len(X)
  BF=[];weight=[];dofs=[];owners=[]
  g=1/np.sqrt(3)
  for eid,cc in enumerate(self.C):
   cc=cc[cc>=0];x=self.X[cc];points=[(0.,0.,.5)] if len(cc)==3 else [(r,s,1.) for r in [-g,g] for s in [-g,g]]
   for r,s,w in points:
    dn=np.array([[-1.,-1.],[1.,0.],[0.,1.]]) if len(cc)==3 else .25*np.array([[-(1-s),-(1-r)],[(1-s),-(1+r)],[(1+s),(1+r)],[-(1+s),(1-r)]])
    J=x.T@dn;grad=dn@np.linalg.inv(J);b=np.zeros((4,8))
    for a in range(2):
     for k in range(2):b[2*a+k,a:2*len(cc):2]=grad[:,k]
    BF.append(b);weight.append(abs(np.linalg.det(J))*w*depth);owners.append(eid)
    padded=list(cc)+[0]*(4-len(cc));dofs.append((2*np.array(padded)[:,None]+np.arange(2)).ravel())
  self.BF=np.array(BF);self.weight=np.array(weight);self.dofs=np.array(dofs);self.owners=np.array(owners)
  self.rows=np.repeat(self.dofs,8,axis=1).ravel();self.cols=np.tile(self.dofs,(1,8)).ravel()
 def evaluate(self,u,tangent=True):
  u=np.asarray(u).ravel();F=(self.BF@u[self.dofs][...,None])[...,0].reshape(-1,2,2)+np.eye(2)
  det=np.linalg.det(F)
  if det.min()<=0:raise ValueError('Inverted deformation')
  ss=(F*F).sum(axis=(1,2));t=1/np.sqrt(det);c10=self.c10;d1=self.d1
  for it in range(40):
   fac=c10*det**(-2/3);dt=fac*(-2/3*ss*t**(-5/3)+4/3*t**(1/3))+2*det/d1*(det*t-1)
   dd=fac*(10/9*ss*t**(-8/3)+4/9*t**(-2/3))+2*det**2/d1;step=np.clip(dt/dd,-.8*t,.8*t);t-=step
   if max(abs(step))<1e-13:break
  v=np.column_stack([F.reshape(-1,4),t]);j=det*t;w=c10*(j**(-2/3)*(ss+t*t)-3)+(j-1)**2/d1
  pv,hv=derivatives5(v,c10,d1);fe=np.einsum('pij,pi,p->pj',self.BF,pv[:,:4],self.weight)
  f=np.zeros(self.N);np.add.at(f,self.dofs.ravel(),fe.ravel());ee=np.bincount(self.owners,weights=self.weight*w,minlength=len(self.C))
  out=dict(energy=float(ee.sum()),gradient=f,element_energy=ee,min_detF=float(det.min()),plane_stress_residual=float(max(abs(pv[:,4]))))
  if tangent:
   hh=hv[:,:4,:4]-hv[:,:4,4,None]*hv[:,None,4,:4]/hv[:,4,4,None,None]
   ke=np.einsum('pki,pkl,plj,p->pij',self.BF,hh,self.BF,self.weight,optimize=True)
   out['H']=coo_matrix((ke.ravel(),(self.rows,self.cols)),shape=(self.N,self.N)).tocsr()
  return out
