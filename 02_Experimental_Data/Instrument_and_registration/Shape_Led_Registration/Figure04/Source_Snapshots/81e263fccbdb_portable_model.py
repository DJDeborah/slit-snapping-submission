"""Portable frozen-model API. Requires local *_model.json and NumPy/SciPy only."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import root
OUT=Path(__file__).resolve().parent
class Model:
    def __init__(self,case):
        d=json.loads((OUT/(case+'_model.json')).read_text());self.__dict__.update(d)
        for k in ['K','aL','aP','aC','aE','aggregate','BIDX','GIDX','TIDX','lb','root_k']:setattr(self,k,np.array(d[k]))
        self.ref={k:np.array(v) for k,v in d['ref'].items()};self.initial={k:np.array(v) for k,v in d['initial'].items()}
        self.components={k:np.array(v) for k,v in d['energy_components'].items()}
        self.eye=np.eye(self.N)
    def energy(self,q):
        E=.5*q@self.K@q;g=self.K@q;H=self.K.copy()
        for i,k in enumerate(self.TIDX):
            z=max(0,q[k])/self.barrier_w;ex=np.exp(-z);a=self.barrier_b*self.root_k[i];w=self.barrier_w
            E+=a*w*w*z**4*ex;g[k]+=a*w*z**3*(4-z)*ex;H[k,k]+=a*z*z*(12-8*z+z*z)*ex
        return E,g,H
    def geometry(self,q,U):
        p=self.aP+self.aC@q;t=np.c_[np.cos(p),np.sin(p)];n=np.c_[-t[:,1],t[:,0]];h=1+self.aE@q
        vv=self.aL[:,None]*h[:,None]*t
        dV=self.aL[:,None,None]*(h[:,None,None]*n[:,:,None]*self.aC[:,None,:]+t[:,:,None]*self.aE[:,None,:])
        H=np.array([-self.aC.T@(vv[:,k,None]*self.aC)+self.aE.T@((self.aL[:,None]*n)[:,k,None]*self.aC)+self.aC.T@((self.aL[:,None]*n)[:,k,None]*self.aE) for k in range(2)])
        c=self.ref['B']-self.ref['T']+np.array([0,U/self.S])+vv.sum(axis=0)
        nodes=self.ref['B']+np.vstack([np.zeros(2),np.cumsum(self.aggregate@vv,axis=0)])
        nodeJ=np.concatenate([np.zeros((1,2,self.N)),np.cumsum(np.einsum('ij,jkn->ikn',self.aggregate,dV),axis=0)])
        return c,dV.sum(axis=0),H,dict(zip(self.names,nodes)),dict(zip(self.names,nodeJ))
    def active(self,chart):return np.array([self.eye[self.TIDX[i]] for i,c in enumerate(chart) if c=='C']).reshape(-1,self.N)
    def state(self,rec,do_polish=False):
        q=np.fromstring(rec['q'],sep=';')[:self.N];U=float(rec['U']);ch=rec['chart'];J=self.geometry(q,U)[1];A=self.active(ch)
        lm=np.linalg.lstsq(np.vstack([J,A]).T,-self.energy(q)[1],rcond=None)[0];y=np.r_[q,lm]
        if do_polish:
            sol=root(lambda y:self.residual(y,ch,U),y,jac=lambda y:self.jacobian(y,ch,U),tol=1e-11);y=sol.x
        return y,ch,U
    def residual(self,y,ch,U):
        q=y[:self.N];c,J,*_=self.geometry(q,U);A=self.active(ch)
        lower=np.array([self.lb[i] for i,c in enumerate(ch) if c=='C'])
        return np.r_[self.energy(q)[1]+J.T@y[self.N:self.N+2]+A.T@y[self.N+2:],c,A@q-lower]
    def jacobian(self,y,ch,U):
        _,J,H,*_=self.geometry(y[:self.N],U);A=self.active(ch);C=np.vstack([J,A])
        HL=self.energy(y[:self.N])[2]+np.einsum('i,ijk->jk',y[self.N:self.N+2],H)
        return np.block([[HL,C.T],[C,np.zeros((len(C),len(C)))]])
    def fields(self,q,npts=16,plot=False,include_arms=True):
        _,_,_,nodes,nodeJ=self.geometry(q,0);xx,ww=np.polynomial.legendre.leggauss(npts);xx=(xx+1)/2;ww=ww/2
        if plot:xx=np.linspace(0,1,npts);ww=np.ones(npts)/npts
        qx,qw=np.polynomial.legendre.leggauss(6);qx=(qx+1)/2;qw=qw/2
        records=[];positions=[];jac=[];weights=[]
        for e,(a,b,kind) in enumerate(self.elastic):
            vec=self.ref[b]-self.ref[a];L=np.linalg.norm(vec)*self.S;p0=np.arctan2(vec[1],vec[0])
            for x,wgt in zip(xx,ww):
                z=qx*x;c=np.zeros((len(z),self.N))
                if kind.startswith('neck'):c[:,self.BIDX[e]]=1
                else:
                    c[:,self.BIDX[e]]=6*z*(1-z)
                    if a in self.DIDX:c[:,self.DIDX[a]]=1-4*z+3*z*z
                    if b in self.DIDX:c[:,self.DIDX[b]]=-2*z+3*z*z
                p=p0+c@q;t=np.c_[np.cos(p),np.sin(p)];n=np.c_[-t[:,1],t[:,0]]
                partial=L*x*np.sum(qw[:,None]*(1+q[e])*t,axis=0)
                partialJ=L*x*np.sum(qw[:,None,None]*((1+q[e])*n[:,:,None]*c[:,None,:]+t[:,:,None]*self.eye[e][None,None,:]),axis=0)
                positions.append(nodes[a]*self.S+partial);jac.append(nodeJ[a]*self.S+partialJ);weights.append(L*wgt)
                records.append({'element':e,'region':kind,'xi':float(x),'weight_mm':float(L*wgt)})
        if include_arms:
            for i,(a,b) in enumerate([('S1m','R1'),('S1p','R2'),('S2m','R3'),('S2p','R4')]):
                L=np.linalg.norm(self.ref[b]-self.ref[a])*self.S
                for x,wgt in zip(xx,ww):
                    positions.append(((1-x)*nodes[a]+x*nodes[b])*self.S)
                    jac.append(((1-x)*nodeJ[a]+x*nodeJ[b])*self.S)
                    weights.append(L*wgt)
                    records.append({'element':8+i,'region':'slit%d_lips'%(1+i//2),'xi':float(x),'weight_mm':float(L*wgt)})
        return np.array(positions),np.array(jac),np.array(weights),records
    def observables(self,q):
        *_,n,J=self.geometry(q,0);x=[];dx=[]
        for i in range(2):
            a,b='R%d'%(2*i+1),'R%d'%(2*i+2)
            x.append((n[a][0]+n[b][0]-self.initial[a][0]-self.initial[b][0])*self.S/2)
            dx.append((J[a][0]+J[b][0])*self.S/2)
        return np.array(x),np.array(dx)

