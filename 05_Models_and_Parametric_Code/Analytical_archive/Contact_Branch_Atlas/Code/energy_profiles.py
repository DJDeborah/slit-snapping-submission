"""Fixed-shortening constrained energy profiles from actual slit-beam models.

Multiple conditional minima may exist. Each successful stationary candidate is
retained; lowest sampled conditional minimum is an envelope, not a certified MEP.
"""
import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.optimize import minimize,root
from scipy.linalg import null_space
from concurrent.futures import ProcessPoolExecutor,as_completed
from campaign_model import ResponseModel,OUT,clean


def conditional(m,seed,U,slit,angle):
    k=m.TIDX[slit];other=1-slit;unit=m.eye[k];bounds=np.array(m.bounds).copy()
    q0=np.clip(seed,bounds[:,0],bounds[:,1]);q0[k]=angle
    def con(q):return np.r_[m.geometry(q,U)[0],q[k]-angle]
    def jac(q):return np.vstack([m.geometry(q,U)[1],unit])
    opt=minimize(lambda q:m.energy(q)[0],q0,jac=lambda q:m.energy(q)[1],method='SLSQP',bounds=bounds,
        constraints=[dict(type='eq',fun=con,jac=jac)],options=dict(ftol=1e-15,maxiter=250))
    q=opt.x;active=(q[m.TIDX[other]]-m.lb[other])<2e-6
    P=np.array([unit,m.eye[m.TIDX[other]]]) if active else unit[None,:]
    target=np.r_[angle,m.lb[other]] if active else np.array([angle])
    J=m.geometry(q,U)[1];C=np.vstack([J,P]);lm=np.linalg.lstsq(C.T,-m.energy(q)[1],rcond=None)[0]
    def R(y):
        x=y[:m.N];c,J,*_=m.geometry(x,U)
        return np.r_[m.energy(x)[1]+J.T@y[m.N:m.N+2]+P.T@y[m.N+2:],c,P@x-target]
    def H(y):
        x=y[:m.N];_,J,Hc,*_=m.geometry(x,U);C=np.vstack([J,P]);HL=m.energy(x)[2]+np.einsum('k,kij->ij',y[m.N:m.N+2],Hc)
        return np.block([[HL,C.T],[C,np.zeros((len(C),len(C)))]])
    sol=root(R,np.r_[q,lm],jac=H,tol=1e-10);y=sol.x;q=y[:m.N];err=float(np.max(abs(R(y))))
    Z=null_space(np.vstack([m.geometry(q,U)[1],P]));eig=float(np.linalg.eigvalsh(Z.T@H(y)[:m.N,:m.N]@Z)[0])
    valid=bool(err<2e-9 and np.all(q>=bounds[:,0]-1e-8) and np.all(q<=bounds[:,1]+1e-8)
        and eig>1e-9 and (not active or y[-1]<=1e-8))
    return q,dict(energy=m.energy(q)[0],conditional_eigen=eig,kkt=err,valid=valid,other_contact=active)


def one(scheme,episode):
    case='RL_T8_B6' if episode=='stable_return' else 'RL_T8_B8'
    m=ResponseModel(case,scheme);d=pd.read_csv(OUT/'Data/Paths'/f'{case}__{scheme}__base.csv')
    if episode=='stable_return':
        slit=1;Us=[10.4,10.8,11.2];ref=d.iloc[(d.U-10.8).abs().argmin()];q=np.fromstring(ref.q,sep=';')[:m.N]
        angles=np.linspace(max(m.lb[slit],q[m.TIDX[slit]]-.2),q[m.TIDX[slit]]+.2,55);seeds=[q];critical=None
    else:
        events=json.loads((OUT/'Data/Events'/f'{case}__{scheme}__base.json').read_text())['events']
        key='lambda' if episode=='early_fold' else 'release_2';e=next(e for e in events if e['event']==key);critical=e['U_event_mm']
        slit=0 if episode=='early_fold' else 1;seeds=[np.fromstring(e[a]['q'],sep=';')[:m.N] for a in ['before','after']]
        q0,q1=[q[m.TIDX[slit]] for q in seeds];lo=max(m.lb[slit],min(q0,q1)-(.015 if slit==0 else 0));hi=max(q0,q1)+(.015 if slit==0 else .08)
        angles=np.unique(np.r_[np.linspace(lo,hi,62),q0,q1,np.linspace(lo,min(hi,lo+.05),20)])
        Us=[critical-.004,critical-.0005,critical+.002]
    rows=[]
    for U in Us:
        previous=None
        # Forward and reverse sweeps expose different internal minima.
        for direction in [1,-1]:
            previous=None
            for j,angle in enumerate(angles[::direction]):
                guesses=[seeds[0] if direction==1 else seeds[-1]]
                if previous is not None:guesses.insert(0,previous)
                if j%8==0 and len(seeds)>1:guesses.extend(seeds)
                candidates=[]
                for seed in guesses:
                    try:
                        q,info=conditional(m,seed,float(U),slit,float(angle))
                        if info['valid'] and not any(np.linalg.norm(q-z[0])<1e-5 for z in candidates):candidates.append((q,info))
                    except (ValueError,np.linalg.LinAlgError):pass
                if candidates:previous=min(candidates,key=lambda z:z[1]['energy'])[0]
                for q,info in candidates:
                    rows.append(dict(case=case,scheme=scheme,episode=episode,U_mm=U,critical_U=critical,slit=slit+1,angle=angle,
                        angular_gap=angle-m.lb[slit],direction=direction,q=';'.join('%.15g'%v for v in q),**info))
        print('PROFILE',scheme,episode,U,'rows',len(rows),flush=True)
    target=OUT/'Data/Analysis'/f'profile_{scheme}_{episode}.csv';pd.DataFrame(rows).to_csv(target,index=False)
    return dict(scheme=scheme,episode=episode,rows=len(rows),file=target.name)


if __name__=='__main__':
    records=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for f in as_completed([pool.submit(one,s,e) for s in ['arc','chord'] for e in ['stable_return','early_fold','late_release']]):
            records.append(f.result());(OUT/'Data/Analysis/profile_run_log.json').write_text(json.dumps(records,indent=2))
