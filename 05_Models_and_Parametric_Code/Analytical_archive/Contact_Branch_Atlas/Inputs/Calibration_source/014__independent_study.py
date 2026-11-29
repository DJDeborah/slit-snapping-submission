"""Independent RR / RL geometry-and-material identification; prior files read-only.

No shared parameter vector is imposed between chiralities. Each fitted family
still transfers to its other boundary-width specimens, avoiding a hidden fit
of a new coordinate set to every individual trace.
"""
from pathlib import Path
import sys,os,json,time
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
OLD=BASE.parent/'geometry_locked_recheck'
sys.path.insert(0,str(OLD))
import joint_study as j
import numpy as np
import pandas as pd
from scipy.linalg import null_space
from flexible_port_model import make

OUT=BASE/'results';OUT.mkdir(parents=True,exist_ok=True)
TRAIN={'RL':['RL_T8_B8','RL_T6_B6'],'RR':['RR_T2_B4','RR_T8_B8']}
BOUNDS=[(-.5,2.5),(-.5,2.5),(-2.5,.5),(-2.5,.5),(-.97,.97),(-1.3,1.3),(-1.3,1.3)]
NAMES=['eta1','eta2','log10_f1','log10_f2','rho_effective','log10_alpha1_scale','log10_alpha2_scale']
get_case=j.get_case;events=j.events;clean=j.clean;S=j.S;FE=j.FE;run_path=j.run_path

def certificates(m,d):
    """Release tangent excludes a contact that forms only at the landing.

    The archived helper located the release correctly, but projected the
    pre-release Hessian with the landing chart. OC -> CO must release into
    OO, not impose the not-yet-formed lower contact on the old state.
    """
    out=j.certificates(m,d)
    for z in out:
        if z.get('status')!='same_load_checked':continue
        ii=z['slit']-1
        release=list(z['chart_before']);release[ii]='O';release=''.join(release)
        q=np.fromstring(z['q_before'],sep=';')
        old=m.solve_chart(q,z['chart_before'],z['U_release'])
        J,H=m.derivatives(old[0][:m.N]);A,_=m.active(release)
        Z=null_space(np.vstack([J,A]));HL=m.K+np.einsum('k,kij->ij',old[0][m.N:m.N+2],H)
        z['legacy_projection_chart']=z['chart_after'];z['legacy_released_eigen']=z['released_eigen']
        z['release_chart']=release;z['landing_chart']=z['chart_after']
        z['released_eigen']=float(np.linalg.eigvalsh(Z.T@HL@Z)[0])
        Ac,bc=m.active(z['chart_after'])
        z['landing_constraints_on_old_state_error']=float(np.max(np.abs(Ac@q-bc))) if len(bc) else 0.
        snap=bool(z['released_eigen']<0 and z['landing_eigen']>0 and z['landing_admissible'] and z['force_drop']>.05 and z['energy_drop']>0)
        z['static_snap']=snap
        z['static_snap_back']=bool(snap and z['x2_before']>0>z['x2_after'])
        z['static_antagonistic_snap']=bool(snap and z['slit']==2 and z['A1_before']>.1 and z['A1_after']<.05 and z['A2_after']>.1)
    return out

def model(p,case,pr=2):
    p=np.asarray(p,float)
    if p.shape!=(7,) or not np.all(np.isfinite(p)):raise ValueError('Expected seven finite parameters.')
    m=make([p[2],p[3],abs(p[4])],case=case,pr=pr,coupling='none',eta=p[:2])
    k1=j.m16.CAL.k_theta_1*10**p[2];k2=j.m16.CAL.k_theta_2*10**p[3]
    m.K[m.TIDX[0],m.TIDX[1]]=m.K[m.TIDX[1],m.TIDX[0]]=p[4]*np.sqrt(k1*k2)
    m.opening_constants=np.array([k1,k2,p[4]*np.sqrt(k1*k2)])
    ka=[j.m16.CAL.k_alpha_1,j.m16.CAL.k_alpha_2]
    for i,jj,sg in [(0,0,-m.sg[0]),(0,1,0),(1,0,0),(1,1,m.sg[1])]:
        v=np.zeros(m.N);v[m.GIDX[i]]=1;v[m.TIDX[i]]=sg;v[m.DIDX[f'C{2*i+jj+1}']]=-1
        m.K+=(10**p[5+i]-1)*ka[i]*np.outer(v,v)
    if np.linalg.eigvalsh(m.K)[0]<=0:raise ValueError('Material K is not positive definite.')
    return m

def diagnostic(d,z,kind):
    U=d.U.to_numpy();A1=d.A1.to_numpy();A2=d.A2.to_numpy();x=d.x2.to_numpy();F=d.reaction_model.to_numpy()
    jumps=[]
    for k in range(1,len(d)):
        drop=(F[k-1]-F[k])/max(abs(F[k-1]),1e-12)
        if U[k]>.5 and (A2[k]-A2[k-1]>.02 or x[k-1]-x[k]>.5):
            jumps.append(dict(U_before=float(U[k-1]),U_after=float(U[k]),x2_before=float(x[k-1]),x2_after=float(x[k]),
                A2_jump=float(A2[k]-A2[k-1]),force_drop=float(drop),
                snap_screen=bool(x[k-1]>.1 and x[k]<-.1 and drop>.05 and A2[k]-A2[k-1]>.02)))
    us=z['events']['open2_050'];u2=z['FE_events']['open2_050']
    pre=(U<us) if us is not None else U<24.2
    peak=float(np.max(A1[pre])) if np.any(pre) else float(A1[0])
    a16=float(np.interp(16,U,A1));a216=float(np.interp(16,U,A2))
    before=max(0.,peak);fall=before-a16
    has1=z['events']['open1_050'] is not None;has2=us is not None
    order=has1 and has2 and z['events']['open1_050']<us
    reversal=next((r for r in jumps if r['snap_screen']),None)
    sb=bool((z['upper_certificate'] or {}).get('static_snap_back'))
    rec=dict(jump_screens=jumps,upper_snap_screen=reversal is not None,upper_static_SB=sb,
        A1_peak_before_upper=peak,A1_at16=a16,A2_at16=a216,A1_fall_to16=fall,
        first_then_second=bool(order),RR_antagonism_screen=bool(order and peak>.10 and a16<.05 and a216>.1))
    if kind=='RL':
        # A coarse label is only for search, not certification. Fine ranking
        # still reports same-U certificates separately and never equates the two.
        if sb or reversal is not None:penalty=0.
        else:
            bestdrop=max([r['force_drop'] for r in jumps]+[0.])
            xmin=float(np.min(x[U>=max(1.,(u2 or 12.)-2.)])) if np.any(U>=max(1.,(u2 or 12.)-2.)) else 20.
            penalty=12.+min(8.,max(0.,xmin)/2.)+min(5.,max(0.,.05-bestdrop)/.01)
    elif z['case']=='RR_T2_B4':
        penalty=(max(0.,a16-.05)/.25)**2+(max(0.,.15-peak)/.15)**2
        if not order:penalty+=12.
    else:penalty=0.
    rec['mechanism_penalty']=float(penalty)
    return rec

def assess(p,kind='RL',step=.5,pr=1,save=None,certify=False,cases=None):
    t=time.time();rows=[]
    for case in (cases or TRAIN[kind]):
        m=model(p,case,pr);d=run_path(m,step,24.2)
        cs=certificates(m,d) if certify else None
        z=j.metrics(d,case,cs);z.update(diagnostic(d,z,kind));rows.append(z)
        if save:
            name=f'{save}_{case}_pr{pr}_s{step:g}.csv'
            if Path(name).name!=name:raise ValueError('save is a filename prefix, not a path.')
            d.to_csv(OUT/name,index=False);z['path_file']=str(OUT/name)
        z['max_section_error_mm']=float(d.max_section_offset_vector_error_mm.max())
    event_loss=float(np.mean([z['loss'] for z in rows]));mech=float(np.mean([z['mechanism_penalty'] for z in rows]))
    return dict(params=list(p),parameter_names=NAMES,kind=kind,pr=pr,step=step,cases=rows,
        event_loss=event_loss,mechanism_loss=mech,objective=event_loss+mech,
        seconds=time.time()-t,presence_errors=sum(z['presence_errors'] for z in rows))

def all_cases(kind):
    return [p.stem.replace('_F_A050_MN','') for p in sorted((FE/'extracted').glob(kind+'*_F_A050_MN.csv'))]

def shared_seed():
    b=min(json.loads((OLD/'results'/'centreline'/'EB_REFINED.json').read_text()),key=lambda z:z['objective'])['params']
    return [1.,1.,b[0],b[1],b[2],b[3],b[3]]

if __name__=='__main__':
    for kind in ['RR','RL']:
        p=shared_seed();p[4]*=1 if kind=='RR' else -1
        r=assess(p,kind,pr=2,step=.125,save=f'{kind}_shared_baseline',certify=True)
        (OUT/f'{kind}_SHARED_BASELINE.json').write_text(json.dumps(clean(r),indent=2))
        print(kind,r['event_loss'],r['mechanism_loss'],flush=True)
