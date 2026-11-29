"""Frozen arc-model four-contact-chart search and pseudo-arclength continuation.

The search is empirical, not a proof of branch completeness. Historical roots
from a different model are deliberately not overlaid on this model's figures.
All contact-inadmissible stationary solutions are retained and labelled.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import sys,json,itertools
from pathlib import Path
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.optimize import root
from scipy.linalg import null_space,eigh
from concurrent.futures import ProcessPoolExecutor
from campaign_model import ResponseModel,Adapter,OUT,clean

CHARTS=['CC','OC','CO','OO']

def classify(m,y,ch,U,label,k=0):
    q=y[:m.N];c,J,Hc,*_=m.geometry(q,U)
    C=np.vstack([J,m.active(ch)]);Z=null_space(C)
    H=m.energy(q)[2]+np.einsum('k,kij->ij',y[m.N:m.N+2],Hc)
    vals=np.linalg.eigvalsh(Z.T@H@Z)
    gaps=q[m.TIDX]-m.lb
    ps=np.zeros(2);ps[[i for i,s in enumerate(ch) if s=='C']]=-y[m.N+2:]
    contact=bool(np.min(gaps)>=-1e-7 and np.min(ps)>=-1e-8)
    bb=np.array(m.bounds);box=bool(np.all(q>=bb[:,0]-1e-7) and np.all(q<=bb[:,1]+1e-7))
    status='inadmissible' if not contact else 'outside_domain' if not box else 'unstable' if vals[0]<-1e-9 else 'marginal' if vals[0]<=1e-9 else 'stable'
    x=m.observables(q)[0]
    return dict(case=m.case,label=label,k=k,U=U,chart=ch,x1=x[0],x2=x[1],energy=m.energy(q)[0],
        reaction_model=y[m.N+1]/m.S,g1=gaps[0],g2=gaps[1],p1=ps[0],p2=ps[1],
        inertia_min=vals[0],negative_count=int(np.sum(vals<-1e-9)),status=status,
        contact_admissible=contact,in_domain=box,kkt=float(np.max(abs(m.residual(y,ch,U)))),
        q=';'.join('%.16g'%v for v in q))

def palc(m,y,ch,U,sgn,label,max_steps=420):
    n=len(y);sc=np.r_[np.full(8,.02),np.ones(m.N-8),np.full(n-m.N,.01),1.]
    z=np.r_[y,U/m.S]/sc
    def res(z):return m.residual(z[:n]*sc[:n],ch,z[-1]*m.S)
    def jac(z):
        ru=np.zeros(n);ru[m.N+1]=1.
        return np.column_stack([m.jacobian(z[:n]*sc[:n],ch,z[-1]*m.S),ru])*sc
    t=np.linalg.svd(jac(z),full_matrices=True)[2][-1]
    if t[-1]<0:t=-t
    t*=sgn;ds=.009;rows=[];reason='step_limit'
    for k in range(max_steps):
        u=z[-1]*m.S;y=z[:n]*sc[:n];q=y[:m.N]
        if not 0<=u<=24.21:reason='U_range';break
        if np.max(abs(q[8:]))>3.1 or np.max(abs(q[:8]))>.61:reason='coordinate_domain';break
        rows.append(classify(m,y,ch,u,label,k))
        pred=z+ds*t
        fun=lambda w:np.r_[res(w),t@(w-pred)]
        jfun=lambda w:np.vstack([jac(w),t])
        sol=root(fun,pred,jac=jfun,tol=1e-10)
        err=np.max(abs(fun(sol.x)))
        if not np.isfinite(err) or err>2e-9:
            ds*=.5
            if ds<1e-5:reason='corrector_failure';break
            continue
        tn=np.linalg.svd(jac(sol.x),full_matrices=True)[2][-1]
        if tn@t<0:tn=-tn
        dot=tn@t
        if dot<.8:ds=max(ds*.65,1e-5)
        elif sol.nfev<10:ds=min(ds*1.18,.045)
        z=sol.x;t=tn
    return rows,dict(case=m.case,label=label,chart=ch,sign=sgn,termination=reason,points=len(rows),max_kkt=max([r['kkt'] for r in rows],default=0))

def one(case):
    m=ResponseModel(case);ad=Adapter(m);rng=np.random.default_rng(923)
    d=pd.read_csv(OUT/'Inputs/Archived'/f'{case}__arc__base.csv')
    hist=pd.read_csv(OUT/'Inputs/Archived/all_stationary_branches.csv')
    hist=hist[(hist['case']==case)&(hist.scheme=='arc')]
    roots=[];search=[];seen={}
    # Four charts at a common fixed-U grid. Seeds include selected and recovered
    # event-connected states, their opposite-bending counterparts, smooth
    # sinusoidal bending modes, and reproducible bounded random perturbations.
    for U in [3.,6.,10.,14.,20.,24.]:
        base=np.fromstring(d.iloc[(d.U-U).abs().argmin()].q,sep=';')[:m.N]
        seeds=[base]
        for amp in [-.8,-.4,.4,.8]:
            q=base.copy();q[8:25]=amp*np.sin(np.linspace(0,2*np.pi,17));q[m.GIDX]=[amp,-amp];seeds.append(q)
        for _,g in hist.groupby('label'):
            seeds.append(np.fromstring(g.iloc[(g.U-U).abs().argmin()].q,sep=';')[:m.N])
        flip=base.copy();flip[8:25]*=-1;flip[m.GIDX]*=-1;seeds.append(flip)
        for j in range(12):
            q=seeds[j%len(seeds)].copy();q[:8]+=rng.normal(0,.012,8)
            q[8:25]+=rng.normal(0,.17,17);q[m.GIDX]+=rng.normal(0,.25,2)
            q[m.TIDX]=m.lb+rng.uniform(0,1.1,2);seeds.append(q)
        for ch in CHARTS:
            found=[];success=0
            for seed in seeds:
                try:
                    y,*_=ad.solve_chart(seed,ch,U)
                    err=np.max(abs(m.residual(y,ch,U)));q=y[:m.N]
                    if err>2e-9 or not np.isfinite(err):continue
                    if np.max(abs(q[8:]))>3.1 or np.max(abs(q[:8]))>.61:continue
                    success+=1
                    if any(np.max(abs(q-z[:m.N]))<1e-5 for z in found):continue
                    found.append(y)
                except (ValueError,np.linalg.LinAlgError,FloatingPointError):pass
            for y in found:
                idx=len(roots);roots.append((y,ch,U));seen[idx]=classify(m,y,ch,U,f'root{idx}')
            search.append(dict(case=case,U=U,chart=ch,seeds=len(seeds),converged=success,distinct_roots=len(found)))
        print(case,'MULTISTART',U,'roots',len(roots),flush=True)
    pd.DataFrame(list(seen.values())).to_csv(OUT/'Data'/f'{case}_fixedU_roots.csv',index=False)
    pd.DataFrame(search).to_csv(OUT/'Checks'/f'{case}_search_coverage.csv',index=False)
    rows=[];audit=[];cover={ch:[] for ch in CHARTS}
    # Trace all distinct seed branches, skipping a seed only if a previously
    # traced branch can be corrected to the same q at this U on the same chart.
    for idx,(y,ch,U) in enumerate(roots):
        covered=False
        for rec in sorted(cover[ch],key=lambda r:abs(r['U']-U))[:16]:
            if abs(rec['U']-U)>.8:continue
            q0=np.fromstring(rec['q'],sep=';')
            if np.max(abs(q0-y[:m.N]))>.14:continue
            yy=ad.solve_chart(q0,ch,U)[0]
            if np.max(abs(yy[:m.N]-y[:m.N]))<1e-5 and np.max(abs(m.residual(yy,ch,U)))<2e-9:
                covered=True;break
        if covered:continue
        for s in [-1,1]:
            rr,aa=palc(m,y,ch,U,s,f'{case}_{ch}_seed{idx}_dir{s}')
            rows.extend(rr);audit.append(aa);cover[ch].extend(rr)
        print(case,'TRACE',idx,ch,'rows',len(rows),flush=True)
    # Retain event-seeded traces to resolve small loops that fixed-U sampling
    # can miss. These are audited anew with the same classification function.
    for label,z in hist.groupby('label'):
        for rec in z.itertuples():
            q=np.fromstring(rec.q,sep=';')[:m.N];y=ad.solve_chart(q,rec.chart,rec.U)[0]
            rr=classify(m,y,rec.chart,rec.U,'recovered_'+label,rec.k)
            if rr['kkt']<2e-9:rows.append(rr)
    dd=pd.DataFrame(rows);dd.to_csv(OUT/'Data'/f'{case}_stationary_atlas.csv',index=False)
    (OUT/'Checks'/f'{case}_continuation.json').write_text(json.dumps(clean(audit),indent=2))
    print(case,'DONE',len(dd),dd.status.value_counts().to_dict(),flush=True)
    return case,len(dd)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        print(list(pool.map(one,['RR_T8_B8','RL_T8_B8'])),flush=True)
