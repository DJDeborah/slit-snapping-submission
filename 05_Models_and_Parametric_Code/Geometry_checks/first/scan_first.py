"""RR first lower-slit release under prescribed input, 120 mm grip spacing.

Run from any working directory, using Python, NumPy, SciPy and pandas.
Use the original full 9 x 9 paths to identify virgin-path releases at s=1.
Reconstruct section matrices in the frozen 29-coordinate model, then solve
contact grazing, zero released curvature, and fixed-law geometry crossings.
"""
import os
for name in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[name]='1'
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.optimize import root, brentq
from scipy.linalg import null_space, eigh
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out/'frozen_model'))
from portable_model import Model
m=Model('RR_T8_B8')
K0=m.K.copy()
component=m.components
table=Path('F:/CodexOutputs/Parametric_Study_Figure6_20261030/Evidence/boundary_width/corrected496_samples_full_signatures.csv')
n=m.N
t1=m.TIDX[0]
def stiffness(t,b,s):
    m.K=K0.copy()
    for side,w in [('top',t),('bottom',b)]:
        for term,power in [('axial',1),('bending',3)]:
            m.K+=((w/8)**power-1)*component['neck_'+side+'_'+term]
    m.K+=(s-1)*component['slit1_opening_quadratic']
def state(q,ch,U):
    C=np.vstack([m.geometry(q,U)[1],m.active(ch)])
    return np.r_[q,np.linalg.lstsq(C.T,-m.energy(q)[1],rcond=None)[0]]
def solve(q,ch,U):
    y=state(q,ch,U)
    if np.linalg.norm(y)<1e-10:y=np.zeros_like(y)
    r=root(lambda y:m.residual(y,ch,U),y,jac=lambda y:m.jacobian(y,ch,U),tol=1e-10)
    if max(abs(m.residual(r.x,ch,U)))>1e-9: raise RuntimeError(('equilibrium',U,ch))
    return r.x
def unit_load(y):
    f=np.zeros(len(y)); f[n+1]=1/m.S
    return f
def schur(y,U):
    H=m.jacobian(y,'CC',U)
    f=np.zeros(len(y)); f[-2]=1
    dz=np.linalg.solve(H,f)
    return -dz[-2]
def release(t,b,s,seed):
    stiffness(t,b,s)
    def f(z):
        return np.r_[m.residual(z[:-1],'CC',z[-1]),z[-3]]
    def jac(z):
        M=np.zeros((len(z),len(z))); M[:-1,:-1]=m.jacobian(z[:-1],'CC',z[-1]);M[-1,-3]=1;M[n+1,-1]=1/m.S
        return M
    r=root(f,seed,jac=jac,tol=1e-10)
    y,U=r.x[:-1],r.x[-1]
    maxerr=max(abs(f(r.x)))
    if maxerr>2e-9: raise RuntimeError(('release residual',t,b,s,maxerr))
    dy=np.linalg.solve(m.jacobian(y,'CC',U),-unit_load(y))
    return r.x,dict(wT_mm=t,wB_mm=b,s=s,U_mm=U,p2=-y[-1],p1_prime=-dy[-2],
        kappa_open=schur(y,U),P_hat=y[n+1]/m.S,residual=maxerr)
def curvature(z,metric=True):
    U=z[-1];y=z[:-1];q=y[:n]
    res={}
    if metric:
        _,D,w,_=m.fields(q,npts=12,include_arms=True)
        G=np.einsum('p,pki,pkj->ij',w,D,D)/w.sum()
    for ch in ['CC','OC']:
        yc=y if ch=='CC' else np.delete(y,-2);J=m.jacobian(yc,ch,U)
        Z=null_space(J[n:,:n]);H=Z.T@J[:n,:n]@Z
        if metric:
            vals,V=eigh(H,Z.T@G@Z);res['mu_'+ch]=vals[0]
            if ch=='OC': res.update(mu2_OC=vals[1],mode_projection=abs((Z@V)[t1,0]))
        else:res['eig_'+ch]=np.linalg.eigvalsh(H)[0]
    return res
def trace(z,du):
    target=z[-1]; q=np.zeros(n);ch='OO';seq=[];errmax=0.;mincurv=1.e6
    for U in np.r_[np.arange(0,target,du),target]:
        opts=[]
        for trial in dict.fromkeys([ch,'OO','OC','CO','CC']):
            try: y=solve(q,trial,U)
            except RuntimeError:continue
            qt=y[:n];p=-y[n+2:]; g=qt[m.TIDX]-m.lb
            if min(g)<-1e-8 or (len(p) and min(p)<-1e-8): continue
            J=m.jacobian(y,trial,U);Z=null_space(J[n:,:n]);eig=np.linalg.eigvalsh(Z.T@J[:n,:n]@Z)[0]
            if eig<1e-11:continue
            opts.append((np.linalg.norm(qt-q),trial,qt,eig))
            if trial==ch:break
        if not opts: return dict(verified=False,ingress='>'.join(seq),max_dq=None,du_mm=du)
        _,ch,q,eig=min(opts,key=lambda x:x[0]);mincurv=min(eig,mincurv)
        if not seq or ch!=seq[-1]:seq.append(ch)
    dq=max(abs(q-z[:n]))
    # Ending chart can also be OC at a mathematically continuous release.
    return dict(verified=bool(dq<1e-6 and 'CC' in seq),ingress='>'.join(seq),
        max_dq=dq,du_mm=du,min_ingress_eig=mincurv)
def archive():
    snapshot=out/'frozen_model'/'width_archive_ingress.json'
    if snapshot.is_file():
        records=json.loads(snapshot.read_text())
    else:
        import hashlib
        a=pd.read_csv(table).query("architecture=='RR' and plane=='width'").dropna(subset=['source'])
        records=[]
        for r in a.itertuples():
            file=Path(r.source); ee=json.loads(file.read_text())['certificates']
            rec={'wT_mm':int(r.wT_mm),'wB_mm':int(r.wB_mm),'source':str(file),
                 'raw_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
                 'archived_word':'>'.join(e['event'] for e in ee),
                 'lower_aperture_onset_mm':None if pd.isna(r.lower_aperture_onset_U_mm) else r.lower_aperture_onset_U_mm,
                 'upper_aperture_onset_mm':None if pd.isna(r.upper_aperture_onset_U_mm) else r.upper_aperture_onset_U_mm}
            e=next((e for e in ee if e['event'].startswith('release')),None)
            first={k:e[k] for k in ['event','U_event_mm','force_drop_fraction','released_eigen','chart_before']} if e else None
            if first and first['event']=='release_1':first['before']={'q':e['before']['q']}
            records.append(dict(rec,first=first))
        snapshot.write_text(json.dumps(records,indent=2,allow_nan=False))
    assert len(records)==81
    seeds={};rows=[]
    for rec in records:
        t,b=rec['wT_mm'],rec['wB_mm'];first=rec['first']
        row=dict(wT_mm=t,wB_mm=b,archived_word=rec['archived_word'],first_released=first['event'] if first else 'none',
            raw_source=rec['source'],lower_aperture_onset_mm=rec['lower_aperture_onset_mm'],
            upper_aperture_onset_mm=rec['upper_aperture_onset_mm'])
        if first:
            row.update(first_release_input_mm=first['U_event_mm'],first_release_fraction=first['force_drop_fraction'],
              first_release_coord_eig=first['released_eigen'],first_release_chart=first['chart_before'])
        if first and first['event']=='release_1':
            q=np.fromstring(first['before']['q'],sep=';');U=first['U_event_mm']
            stiffness(t,b,1);seeds[t,b]=np.r_[state(q,'CC',U),U]
            z,fields=release(t,b,1,seeds[t,b]); row.update(fields); row.update(curvature(z))
            row.update(replay_delta_U=abs(U-z[-1]),replay_delta_q=max(abs(q-z[:n])))
        rows.append(row)
    pd.DataFrame(rows).to_csv(out/'baseline_grid.csv',index=False)
    return seeds
def graze(t,seed):
    # Solve p1=0 and dp1/dU=0 while both angular clearances are fixed.
    def f(x,details=False):
        U,b=x;stiffness(t,b,1)
        y=solve(seed[:n],'CC',U)
        J=m.jacobian(y,'CC',U);dy=np.linalg.solve(J,-unit_load(y));p=-y[-2];dp=-dy[-2]
        if details:return y
        return np.array([p,dp])*1e4
    r=root(f,[1.65,6.5],tol=1e-10); U,b=r.x; e=max(abs(f(r.x)))
    if e>1e-7 or not 6<b<7:raise RuntimeError(('graze',t,r.x,e))
    y=f(r.x,True);stiffness(t,b,1);z=np.r_[y,U]
    # Upper contact must be admissible. Positive second derivative of the
    # free lower gap distinguishes a tangential contact.
    h=.003;gap=lambda u:solve(y[:n],'OC',u)[t1]-m.lb[0]
    g0=gap(U);gpp=(gap(U+h)+gap(U-h)-2*g0)/h**2
    assert gpp>0 and -y[-1]>0
    return dict(wT_mm=t,wB_graze_mm=b,U_mm=U,p2=-y[-1],g1_OC_rad=g0,free_gap_second_derivative=gpp,
        **curvature(z))
def calc_threshold(t,b,start):
    z,hi=release(t,b,1,start)
    # Use descending, small increments to avoid the second zero of p1 (closure).
    left=None
    for s in np.arange(.975,.099,-.025):
        trial,row=release(t,b,float(s),z);z=trial
        if row['p2']<=0 or row['p1_prime']>=0 or z[-1]<=0:
            return dict(wT_mm=t,wB_mm=b,status='boundary_inaccessible'),None
        if row['kappa_open']<=0:
            left=float(s);break
        hi=row
    if left is None:return dict(wT_mm=t,wB_mm=b,status='no_bracket_to_s0p1'),None
    crit=brentq(lambda s:release(t,b,s,z)[1]['kappa_open'],left,hi['s'],xtol=1e-11)
    z,r=release(t,b,crit,z);r.update(curvature(z),**trace(z,.09))
    assert r['mu_CC']>0 and abs(r['mu_OC'])<1e-10 and r['mu2_OC']>0 and r['mode_projection']>1e-3
    r.update(status='verified' if r['verified'] else 'unverified',bracket_lo=left,bracket_hi=hi['s'])
    return r,z
if __name__=='__main__':
    seeds=archive()
    grazes=[graze(t,seeds[t,7]) for t in range(2,11)]
    pd.DataFrame(grazes).to_csv(out/'lower_contact_grazing.csv',index=False);print('GRAZE',grazes[0],grazes[-1],flush=True)
    rows=[];roots={}
    for (t,b),seed in sorted(seeds.items()):
        try:
            r,z=calc_threshold(t,b,seed)
        except (RuntimeError,ValueError) as e:
            r=dict(wT_mm=t,wB_mm=b,status='solver_unresolved',reason=str(e)); z=None
        if z is not None:roots[t,b]=z
        rows.append(r); print(t,b,r['status'],r.get('s'),r.get('U_mm'),flush=True)
        pd.DataFrame(rows).to_csv(out/'geometry_law_transition.csv',index=False)
    levels=[.8,1.]
    slices=[]
    for s in levels:
        for (t,b),seed in sorted(seeds.items()):
            near=roots.get((t,b),seed)
            try:
                z,r=release(t,b,s,near);r.update(curvature(z))
                # s=1 certified by 81 archived virgin paths.
                if s!=1:r.update(trace(z,.09))
                else:r.update(verified=True,ingress='archived',du_mm=.2)
                if r['p1_prime']>=0 or r['p2']<=0:r['verified']=False
                r['status']='unstable' if r['verified'] and r['mu_OC']<0 else 'continuous' if r['verified'] else 'unverified'
            except (RuntimeError,ValueError) as e:r=dict(wT_mm=t,wB_mm=b,s=s,status='unresolved',reason=str(e))
            slices.append(r)
        pd.DataFrame(slices).to_csv(out/'law_slices.csv',index=False)
    print('FINISHED',flush=True)
