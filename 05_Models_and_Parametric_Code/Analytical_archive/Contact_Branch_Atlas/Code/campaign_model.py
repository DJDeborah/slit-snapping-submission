"""Two finite kinematic discretizations, one energy and contact assembly.

Frozen coefficients are the default. A named refit scales only declared
terminal bending blocks, using the same factors for a module after swapping.
"""
from pathlib import Path
import os,sys,json,itertools,time
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.linalg import null_space
from scipy.optimize import root,minimize
HERE=Path(__file__).resolve().parent
OUT=HERE.parent if HERE.name=='Code' else HERE.parents[1]/'outputs/Response_Campaign_2026-09-18'
sys.path.insert(0,str(OUT/'Inputs/frozen_models'))
from portable_model import Model
LEDGER=pd.read_csv(OUT/'Inputs/coefficient_ledger.csv').set_index('case')


class ResponseModel(Model):
    def __init__(self,case,scheme='arc',logs=(0.,0.),coupling_scale=1.,barrier_scale=1.):
        super().__init__(case);self.scheme=scheme;self.logs=np.array(logs,float)
        if scheme=='chord':
            for e in range(8):
                use=self.aE[:,e]!=0
                self.aC[use,:]=0;self.aC[use,self.BIDX[e]]=1
        elif scheme!='arc':raise ValueError(scheme)
        self.K_reference=self.K.copy();self.parameter_blocks=[]
        for typ in ['c','r']:
            Kb=np.zeros_like(self.K)
            if case.startswith('EXP_'):
                bc=case.rsplit('_',1)[1]
                for e in [0,7]:
                    which=bc[-1] if e==0 else bc[1]
                    if which!=typ:continue
                    a,b,_=self.elastic[e];L=np.linalg.norm(self.ref[b]-self.ref[a])*self.S
                    width=36. if typ=='c' else 3.
                    D=np.zeros((2,self.N));D[:,self.BIDX[e]]=-1
                    if a in self.DIDX:D[0,self.DIDX[a]]=1
                    if b in self.DIDX:D[1,self.DIDX[b]]=1
                    pref=self.emod*width**3/(12*L)*float(LEDGER.loc[case,typ+'_bending_factor'])
                    Kb+=D.T@(pref*np.array([[4.,2.],[2.,4.]]))@D
            self.parameter_blocks.append(Kb)
        for p,Kb in zip(self.logs,self.parameter_blocks):self.K+=(10**p-1)*Kb
        # Only the directly identified theta1 theta2 term is intervened on.
        self.direct12=float(LEDGER.loc[case,'k12']);self.coupling_scale=coupling_scale
        i,j=self.TIDX
        self.K[i,j]+=(coupling_scale-1)*self.direct12;self.K[j,i]+=(coupling_scale-1)*self.direct12
        self.barrier_b*=barrier_scale
        # Calibrate observation conversion against stored geometry, not output data amplitudes.
        # Infer original depth/gap constants from the archived distance definition;
        # their exact values are then checked against the full archived A histories.
        d=pd.read_csv(OUT/'Inputs/frozen_models'/(case+'_path_archived.csv'))
        base=Model(case);self.aperture_constants=[]
        for i in range(2):
            dist=[]
            for rec in d.iloc[np.linspace(0,len(d)-1,12,dtype=int)].itertuples():
                q=np.fromstring(rec.q,sep=';')[:self.N];n=base.geometry(q,0)[3]
                dist.append(np.linalg.norm(n['R'+str(2*i+1)]-n['R'+str(2*i+2)])*self.S)
            A=d.iloc[np.linspace(0,len(d)-1,12,dtype=int)]['A'+str(i+1)].to_numpy()
            # dist=gap+depth*A (exact original observer), not a fit of response.
            gap,depth=np.linalg.lstsq(np.c_[np.ones(len(A)),A],dist,rcond=None)[0]
            if np.ptp(A)<1e-7:
                # No developed opening in archive: read physical geometric source.
                geom=json.loads((OUT/'Inputs/GEOMETRIES.json').read_text())['cases'].get(case)
                if geom:gap,depth=geom['gap'][i],geom['depth'][i]
                else:raise RuntimeError(('No aperture geometry',case,i))
            self.aperture_constants.append((gap,depth))
        self.deadline=float('inf')

    def heads(self,q):
        if not hasattr(self,'head_maps'):return self.observables(q)
        a=self.aP+self.aC@q;t=np.c_[np.cos(a),np.sin(a)]
        z=self.aL[:,None]*t;v=(1+self.aE@q)[:,None]*z;vr=np.c_[-v[:,1],v[:,0]]
        xs=[];Js=[]
        for h in self.head_maps:
            aw=np.asarray(h['aw']);chi=np.asarray(h['chi']);ang=chi@q
            R=np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])
            rd=R@h['offset'];rp=np.array([-rd[1],rd[0]])
            pos=self.S*(self.ref['B']+aw@v)+rd
            jac=self.S*((aw[:,None]*vr).T@self.aC+(aw[:,None]*z).T@self.aE)+np.outer(rp,chi)
            xs.append(pos[0]-h['head0'][0]);Js.append(jac[0])
        return np.array(xs),np.array(Js)

    def fields(self,q,npts=16,plot=False,include_arms=True):
        if self.scheme=='arc':return super().fields(q,npts,plot,include_arms)
        _,_,_,n,J=self.geometry(q,0)
        x,w=np.polynomial.legendre.leggauss(npts);x=(x+1)/2;w=w/2
        if plot:x=np.linspace(0,1,npts);w=np.ones(npts)/npts
        records=[];pos=[];jac=[];weights=[]
        segments=list(self.elastic)
        if include_arms:segments += [(a,b,'slit'+str(1+i//2)+'_lips') for i,(a,b) in enumerate([('S1m','R1'),('S1p','R2'),('S2m','R3'),('S2p','R4')])]
        for e,(a,b,kind) in enumerate(segments):
            L=np.linalg.norm(self.ref[b]-self.ref[a])*self.S
            for z,ww in zip(x,w):
                point=((1-z)*n[a]+z*n[b])*self.S
                D=((1-z)*J[a]+z*J[b])*self.S
                if e<8:
                    # Standard co-rotational local bending-field recovery.
                    # It vanishes at both endpoints and does not change closure.
                    p0=np.arctan2(*(self.ref[b]-self.ref[a])[::-1]);beta=q[self.BIDX[e]]
                    tangent=np.array([np.cos(p0+beta),np.sin(p0+beta)]);normal=np.array([-tangent[1],tangent[0]])
                    ca=self.eye[self.DIDX[a]] if a in self.DIDX else np.zeros(self.N)
                    cb=self.eye[self.DIDX[b]] if b in self.DIDX else np.zeros(self.N)
                    cr= L*(z-2*z*z+z**3)*ca+L*(-z*z+z**3)*cb
                    cr-=L*(z-3*z*z+2*z**3)*self.eye[self.BIDX[e]]
                    v=cr@q;point+=normal*v
                    D+=np.outer(normal,cr)-np.outer(tangent*v,self.eye[self.BIDX[e]])
                pos.append(point);jac.append(D)
                weights.append(L*ww);records.append(dict(element=e,region=kind,xi=float(z),weight_mm=float(L*ww)))
        return np.array(pos),np.array(jac),np.array(weights),records


ADAPT=OUT/'Inputs/adaptive_active_path_original.py'
src=ADAPT.read_text(encoding='utf8').replace('from fixed_u_multistart import study, OLD, HERE, energy_egh',
    'from types import SimpleNamespace\nstudy=SimpleNamespace(S=110/3)\ndef energy_egh(m,q): return m.energy_egh(q)')
ns={'__name__':'adapt_snapshot','__file__':str(ADAPT)}
exec(compile(src,str(ADAPT),'exec'),ns)


class Adapter:
    def __init__(self,m):self.m=m;self.N=m.N;self.TIDX=m.TIDX;self.lb=m.lb;self.bounds=m.bounds
    def energy_egh(self,q):return self.m.energy(q)
    def derivatives(self,q):return self.m.geometry(q,0)[1:3]
    def active(self,ch):return self.m.active(ch),self.lb[[i for i,c in enumerate(ch) if c=='C']]
    def residual(self,y,ch,U):return self.m.residual(y,ch,U)
    def jacobian(self,y,ch,U):return self.m.jacobian(y,ch,U)
    def solve_chart(self,q,ch,U):
        if time.time()>self.m.deadline:raise TimeoutError('Campaign evaluation deadline')
        J=self.derivatives(q)[0];A=self.m.active(ch)
        lm=np.linalg.lstsq(np.vstack([J,A]).T,-self.m.energy(q)[1],rcond=None)[0]
        sol=root(lambda y:self.residual(y,ch,U),np.r_[q,lm],jac=lambda y:self.jacobian(y,ch,U),tol=1e-10)
        y=sol.x;q=y[:self.N];err=float(np.max(abs(self.residual(y,ch,U))))
        bb=np.array(self.bounds)
        good=bool(err<1e-8 and np.all(q[self.TIDX]>=self.lb-1e-8) and np.all(y[self.N+2:]<=1e-8)
            and np.all(q>=bb[:,0]-1e-8) and np.all(q<=bb[:,1]+1e-8))
        J,H=self.derivatives(q);Z=null_space(np.vstack([J,A]));HL=self.m.energy(q)[2]+np.einsum('i,ijk->jk',y[self.N:self.N+2],H)
        ev,V=np.linalg.eigh(Z.T@HL@Z)
        return y,ch,float(ev[0]),err,good,Z@V[:,0]
    def minimize(self,q,U):
        opt=minimize(lambda q:self.m.energy(q)[0],q,jac=lambda q:self.m.energy(q)[1],bounds=self.bounds,
            constraints=[dict(type='eq',fun=lambda q:self.m.geometry(q,U)[0],jac=lambda q:self.m.geometry(q,U)[1])],
            method='SLSQP',options=dict(ftol=1e-13,maxiter=600))
        cand=[self.solve_chart(opt.x,''.join(ch),U) for ch in itertools.product('CO',repeat=2)]
        good=[r for r in cand if r[4] and r[2]>-1e-9]
        return min(good,key=lambda r:np.linalg.norm(r[0][:self.N]-opt.x)) if good else min(cand,key=lambda r:r[3])
    def record(self,r,U):
        y,ch,ev,err,good,_=r;q=y[:self.N];m=self.m;x=m.observables(q)[0];heads=m.heads(q)[0]
        n=m.geometry(q,U)[3];le=[];A=[]
        for i,(gap,depth) in enumerate(m.aperture_constants):
            a,b='R'+str(2*i+1),'R'+str(2*i+2)
            A.append((np.linalg.norm(n[a]-n[b])*m.S-gap)/depth)
        for a,b in [('S1m','R1'),('S1p','R2'),('S2m','R3'),('S2p','R4')]:
            le.append(abs(np.linalg.norm(n[b]-n[a])-np.linalg.norm(m.ref[b]-m.ref[a]))*m.S)
        return dict(U=float(U),chart=ch,energy=float(m.energy(q)[0]),reaction_model=float(y[self.N+1]/m.S),
            lambda_min=ev,kkt=err,admissible=good,q=';'.join('%.16g'%v for v in q),
            theta1=float(q[self.TIDX[0]]),theta2=float(q[self.TIDX[1]]),x1=float(x[0]),x2=float(x[1]),
            head1=float(heads[0]),head2=float(heads[1]),A1=float(A[0]),A2=float(A[1]),
            max_RS_length_error_mm=max(le))


def clean(v):
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [clean(x) for x in v]
    if isinstance(v,np.ndarray):return v.tolist()
    if isinstance(v,np.generic):return v.item()
    return v


def run(case,scheme='arc',logs=(0.,0.),coupling_scale=1.,barrier_scale=1.,step=.3,tag=None,save=True,max_seconds=240.):
    started=time.time();m=ResponseModel(case,scheme,logs,coupling_scale,barrier_scale);m.deadline=time.time()+max_seconds
    d,c,a=ns['run_adaptive'](Adapter(m),step=step,umax=24.2,verbose=False)
    result=clean(dict(case=case,scheme=scheme,logs=logs,coupling_scale=coupling_scale,barrier_scale=barrier_scale,
        step=step,seconds=time.time()-started,events=c,audit=a))
    if save:
        tag=tag or f'{case}__{scheme}__base'
        d.to_csv(OUT/'Data/Paths'/(tag+'.csv'),index=False)
        (OUT/'Data/Events'/(tag+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
    return d,result
