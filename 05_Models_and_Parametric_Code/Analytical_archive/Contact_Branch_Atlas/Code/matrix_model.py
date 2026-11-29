"""Explicit physical-deformation coordinates and independently assembled matrices.

x=(a0..a7,beta0..beta7,phi_P1,phi_M0,phi_C1,phi_C2,phi_M1,
phi_C3,phi_C4,phi_M2,phi_P3,tau1,theta1,tau2,theta2).
a is extension in mm. This module preserves the frozen arc-carrier model.
"""
from pathlib import Path
import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.linalg import null_space,qr
from scipy.optimize import root

HERE=Path(__file__).resolve().parent
PACKAGE=HERE.parent if HERE.name=='Code' else HERE.parents[1]/'outputs/Matrix_Derivation_2026-09-18'
sys.path.insert(0,str(PACKAGE/'Inputs/frozen_models'))
from portable_model import Model

def rot(a):return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
J2=np.array([[0.,-1.],[1.,0.]])

def hermite(x,L):
    """N, dN/ds, d2N/ds2, B for local [u_a,v_a,phi_a,u_b,v_b,phi_b]."""
    N=np.array([[1-x,0,0,x,0,0],
      [0,1-3*x*x+2*x**3,L*(x-2*x*x+x**3),0,3*x*x-2*x**3,L*(-x*x+x**3)]])
    Ns=np.array([[-1/L,0,0,1/L,0,0],
      [0,(-6*x+6*x*x)/L,1-4*x+3*x*x,0,(6*x-6*x*x)/L,-2*x+3*x*x]])
    Nss=np.zeros((2,6));Nss[1]=[0,(-6+12*x)/L**2,(-4+6*x)/L,0,(6-12*x)/L**2,(-2+6*x)/L]
    return N,Ns,Nss,np.vstack([Ns[0],Nss[1]])

class MatrixModel:
    def __init__(self,case):
        self.old=Model(case);m=self.old;self.case=case;self.N=29;self.I=np.eye(29)
        self.ref={k:v*m.S for k,v in m.ref.items()}
        self.lengths=np.array([np.linalg.norm(self.ref[b]-self.ref[a]) for a,b,_ in m.elastic])
        self.sg=np.array([1.,1. if '_RR_' in case or case.startswith('RR_') else -1.])
        self.T=np.eye(29);self.T[:8,:8]=np.diag(1/self.lengths)
        self.T[25,26]=self.sg[0]/2;self.T[27,28]=-self.sg[1]/2
        self.Tinv=np.linalg.inv(self.T)
        ledger=pd.read_csv(PACKAGE/'Inputs/coefficient_ledger.csv').set_index('case').loc[case]
        self.coeff=ledger.to_dict();self.S=m.S
        self.selectors=[];self.element_K=[];self.widths=[];self.factors=[]
        K=np.zeros((29,29))
        for e,(a,b,kind) in enumerate(m.elastic):
            L=self.lengths[e];Sel=np.zeros((4,29));Sel[0,e]=1;Sel[1,8+e]=1
            for row,node in [(2,a),(3,b)]:
                if node in m.DIDX:Sel[row,m.DIDX[node]]=1
            if e in [0,7]:
                if case.startswith('EXP_'):
                    spec=case.rsplit('_',1)[1];typ=spec[-1] if e==0 else spec[1]
                    width=36. if typ=='c' else 3.;factor=float(ledger[typ+'_bending_factor'])
                else:
                    spec=case.split('_');width=float(spec[2][1:]) if e==0 else float(spec[1][1:]);factor=1.
            else:width=8.5;factor=1.
            EA=m.emod*width;EI=m.emod*width**3/12*factor
            ke=np.zeros((4,4));ke[0,0]=EA/L
            ke[1:,1:]=EI/L*np.array([[12.,-6,-6],[-6,4,2],[-6,2,4]])
            K+=Sel.T@ke@Sel
            self.selectors.append(Sel);self.element_K.append(ke);self.widths.append(width);self.factors.append(factor)
        self.Cmouth=np.zeros((4,29))
        for i in range(2):
            for j,sign in enumerate([-1,1]):
                self.Cmouth[2*i+j,25+2*i]=1
                self.Cmouth[2*i+j,26+2*i]=sign*self.sg[i]/2
                self.Cmouth[2*i+j,m.DIDX['C'+str(2*i+j+1)]]=-1
        self.Kmouth=np.diag([ledger.kalpha1]*2+[ledger.kalpha2]*2)
        self.P=self.I[[26,28]]
        self.Kdir=np.array([[ledger.k1,ledger.k12],[ledger.k12,ledger.k2]])
        self.K=K+self.Cmouth.T@self.Kmouth@self.Cmouth+self.P.T@self.Kdir@self.P
        self.vectors=[];self.dest=[];self.owners=[]
        def beam(e):
            a,b,kind=m.elastic[e];L=self.lengths[e];v0=self.ref[b]-self.ref[a]
            p0=np.arctan2(v0[1],v0[0]);owner=len(self.dest)
            xx,ww=np.polynomial.legendre.leggauss(6);xx=(xx+1)/2;ww=ww/2
            if kind.startswith('neck'):xx,ww=np.array([0.]),np.array([1.])
            for z,w in zip(xx,ww):
                c=self.rotation_row(e,z);ell=L*w*np.array([np.cos(p0),np.sin(p0)])
                self.vectors.append((ell,c,self.I[e]/L));self.owners.append(owner)
            self.dest.append(b)
        def rigid(vec,c,dest):
            self.vectors.append((vec,c,np.zeros(29)));self.owners.append(len(self.dest));self.dest.append(dest)
        beam(0);beam(1);beam(2)
        for i in range(2):
            a,b='C'+str(2*i+1),'C'+str(2*i+2)
            rm,rp='R'+str(2*i+1),'R'+str(2*i+2)
            sm,sp='S'+str(i+1)+'m','S'+str(i+1)+'p'
            tau=self.I[25+2*i];theta=self.I[26+2*i]
            rigid(self.ref[rm]-self.ref[a],self.I[m.DIDX[a]],rm)
            rigid(self.ref[sm]-self.ref[rm],tau-self.sg[i]*theta/2,sm)
            rigid(self.ref[sp]-self.ref[sm],tau,sp)
            rigid(self.ref[rp]-self.ref[sp],tau+self.sg[i]*theta/2,rp)
            rigid(self.ref[b]-self.ref[rp],self.I[m.DIDX[b]],b)
            if i==0:beam(3);beam(4)
            else:beam(5);beam(6);beam(7)
        self.names=['B']+self.dest
        assert self.names==m.names
        self.ell=np.array([v[0] for v in self.vectors]);self.C=np.array([v[1] for v in self.vectors]);self.A=np.array([v[2] for v in self.vectors])
        self.G=np.zeros((18,len(self.vectors)));self.G[self.owners,np.arange(len(self.vectors))]=1
        self.Ltri=np.vstack([np.zeros(18),np.tril(np.ones((18,18)))])
        self.incidence=self.Ltri@self.G

    def rotation_row(self,e,z):
        a,b,kind=self.old.elastic[e]
        if kind.startswith('neck'):return self.I[8+e]
        c=6*z*(1-z)*self.I[8+e]
        if a in self.old.DIDX:c=c+(1-4*z+3*z*z)*self.I[self.old.DIDX[a]]
        if b in self.old.DIDX:c=c+(-2*z+3*z*z)*self.I[self.old.DIDX[b]]
        return c

    def energy(self,x):
        E=.5*x@self.K@x;g=self.K@x;H=self.K.copy()
        for i,k in enumerate([26,28]):
            w=self.coeff['omega0'];z=max(x[k],0)/w;fac=self.coeff['b']*self.coeff['k'+str(i+1)];ex=np.exp(-z)
            E+=fac*w*w*z**4*ex;g[k]+=fac*w*z**3*(4-z)*ex;H[k,k]+=fac*z*z*(12-8*z+z*z)*ex
        return E,g,H

    def geometry(self,x,U=0.,chord=False):
        if chord:
            # A deliberate alternative approximation, not used for verification claims.
            c=self.C.copy()
            for owner,dest in enumerate(self.dest):
                for e,(a,b,kind) in enumerate(self.old.elastic):
                    if b==dest:c[np.array(self.owners)==owner]=self.I[8+e]
        else:c=self.C
        p=c@x;co=np.cos(p);si=np.sin(p)
        v=np.c_[co*self.ell[:,0]-si*self.ell[:,1],si*self.ell[:,0]+co*self.ell[:,1]]
        nv=v@J2.T;h=1+self.A@x;V=h[:,None]*v
        JV=h[:,None,None]*nv[:,:,None]*c[:,None,:]+v[:,:,None]*self.A[:,None,:]
        HV=np.einsum('tk,ti,tj->tkij',-V,c,c)+np.einsum('tk,ti,tj->tkij',nv,self.A,c)+np.einsum('tk,ti,tj->tkij',nv,c,self.A)
        positions=self.ref['B']+self.incidence@V
        nodeJ=np.einsum('nt,tki->nki',self.incidence,JV)
        nodeH=np.einsum('nt,tkij->nkij',self.incidence,HV)
        closure=(positions[-1]-self.ref['T']+np.array([0.,U]))/self.S
        return closure,nodeJ[-1]/self.S,nodeH[-1]/self.S,positions,nodeJ,nodeH

    def element_partial(self,x,e,z):
        a,b,kind=self.old.elastic[e];L=self.lengths[e];p0=np.arctan2(*(self.ref[b]-self.ref[a])[::-1])
        xx,ww=np.polynomial.legendre.leggauss(6);xx=(xx+1)*z/2;ww=ww*z/2
        C=np.array([self.rotation_row(e,s) for s in xx]);ph=p0+C@x;t=np.c_[np.cos(ph),np.sin(ph)];n=t@J2.T
        vector=(L+x[e])*np.sum(ww[:,None]*t,axis=0)
        jac=np.sum(ww[:,None,None]*(t[:,:,None]*self.I[e]+(L+x[e])*n[:,:,None]*C[:,None,:]),axis=0)
        return vector,jac

    def full_nodal(self,x):
        positions=self.geometry(x)[3];nodes=['B','P1','M0_1','C1','C2','M1_1','C3','C4','M2_1','P3','T']
        values=[]
        for n in nodes:
            u=positions[self.names.index(n)]-self.ref[n]
            phi=x[self.old.DIDX[n]] if n in self.old.DIDX else 0.
            values.extend([u[0],u[1],phi])
        return np.r_[values,x[25:29]]

    def contact(self,ch):return self.P[[i for i,c in enumerate(ch) if c=='C']]
    def residual(self,y,ch,U):
        x=y[:29];c,J,H,*_=self.geometry(x,U);A=self.contact(ch)
        bound=self.old.lb[[i for i,c in enumerate(ch) if c=='C']]
        return np.r_[self.energy(x)[1]+J.T@y[29:31]+A.T@y[31:],c,A@x-bound]
    def jacobian(self,y,ch,U):
        c,J,H,*_=self.geometry(y[:29],U);A=self.contact(ch);C=np.vstack([J,A])
        HL=self.energy(y[:29])[2]+np.einsum('k,kij->ij',y[29:31],H)
        return np.block([[HL,C.T],[C,np.zeros((len(C),len(C)))]])
    def conditional(self,y,U,angles):
        # Both slit angles prescribed only to differentiate a conditional energy.
        def R(y):
            x=y[:29];c,J,*_=self.geometry(x,U)
            return np.r_[self.energy(x)[1]+J.T@y[29:31]+self.P.T@y[31:],c,self.P@x-angles]
        def H(y):
            x=y[:29];_,J,H,*_=self.geometry(x,U);C=np.vstack([J,self.P])
            HL=self.energy(x)[2]+np.einsum('k,kij->ij',y[29:31],H)
            return np.block([[HL,C.T],[C,np.zeros((4,4))]])
        sol=root(R,y,jac=H,tol=1e-10)
        assert np.max(abs(R(sol.x)))<1e-8
        return sol.x

    def interaction(self,x,lambdas):
        """Explicit compatible coordinate map then internal Schur condensation."""
        _,J,Hc,*_=self.geometry(x)
        internal=[i for i in range(29) if i not in [26,28]]
        _,_,pivot=qr(J[:,internal],pivoting=True);dependent=[internal[i] for i in pivot[:2]]
        z=[i for i in internal if i not in dependent]
        # Ordering of compatible coordinates: theta1 theta2 then 25 internal z.
        independent=[26,28]+z;E=self.I[:,independent];V=self.I[:,dependent]
        Jy=J@V
        Q=E-V@np.linalg.solve(Jy,J@E)
        QU=-V@np.linalg.solve(Jy,np.array([0.,1/self.S]))
        W=np.column_stack([Q,QU]);R2=np.einsum('pi,kpq,qj->kij',W,Hc,W)
        Q2=-np.einsum('pk,kij->pij',V@np.linalg.inv(Jy),R2)
        energy,g,He=self.energy(x)
        Htilde=W.T@He@W+np.einsum('p,pij->ij',g,Q2)
        Hzz=Htilde[2:27,2:27];HtZ=Htilde[:2,2:27]
        Krel=Htilde[:2,:2]-HtZ@np.linalg.solve(Hzz,Htilde[2:27,:2])
        kU=Htilde[:2,27]-HtZ@np.linalg.solve(Hzz,Htilde[2:27,27])
        HL=He+np.einsum('k,kij->ij',lambdas,Hc)
        return Krel,kU,float(np.max(abs(W.T@HL@W-Htilde))),float(np.linalg.eigvalsh(Hzz)[0]),dependent
