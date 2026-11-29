"""RR-only baseline identification. No geometry-variant targets are read.

Raw x, dimensionless opening A, fixed horizontal RS geometry and 110-mm
nominal gauge are preserved. All source models and data are read-only.
"""
from pathlib import Path
import os, sys, json, time, argparse
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
CORRECTED=HERE.parent.parent/'corrected_matched_model'
sys.path.insert(0,str(CORRECTED))
import search_corrected as s
from local_root_energy import LocalRootBeam
sys.path.insert(0,str(CORRECTED/'branch_diagnostic'))
from adaptive_active_path import run_adaptive
import numpy as np
from scipy.optimize import minimize
from concurrent.futures import ProcessPoolExecutor

CASES=['RR_T2_B4','RR_T8_B8']
BOUNDS=[(.1,2.),(.1,2.),(-2.3,-.3),(-2.5,-.3),(-.2,.94),(-.8,1.5),(-.8,1.5),(-3.,.75),(-2.1,-1.1)]
NAMES=s.NAMES+['log10_barrier_b','log10_barrier_w_rad']
RL=json.loads((CORRECTED/'FINAL_MODEL.json').read_text())

def dump(path,data):
    Path(path).write_text(json.dumps(s.old.clean(data),indent=2,allow_nan=False),encoding='utf-8')

def load_targets():
    out={}
    for c in CASES:
        g,f=s.old.get_case(c)
        # Loading frames only. No hold frames, curve rescaling, or time averaging.
        f=f[f.time<=12.+1e-9].copy()
        u=f.U.to_numpy();ratio=f.ALLKE.to_numpy()/np.maximum(f.ALLIE.to_numpy(),1e-15)
        probes=np.array([.3,1.,2.,3.5,5.,6.5,9.,12.,16.,20.,24.]) if c==CASES[0] else np.array([.8,1.5,2.2,4.,6.,10.,16.,22.,24.])
        vals={k:[] for k in ['x1','x2','A1','A2']};counts=[];kin=[]
        for z in probes:
            window=abs(u-z)<.18
            mask=window&(ratio<.003)
            if not np.any(mask):mask=window
            counts.append(int(np.sum(mask)));kin.append(float(np.max(ratio[mask])))
            for k in vals:vals[k].append(float(np.median(f[k].to_numpy()[mask])))
        out[c]=dict(events=s.old.events(f),probes=probes,values=vals,frame_counts=counts,max_KE_IE=kin,
                    source=str(s.old.FE/'extracted'/(c+'_F_A050_MN.csv')),
                    opening_units='dimensionless excess gap normalized by slit height',strain_definition='U_mm/110')
    return out
TARGETS=load_targets()

def path_metrics(d,c):
    t=TARGETS[c];u=d.U.to_numpy();ev=s.old.events(d);loss={}
    errs=[]
    for i in [1,2]:
        for level in [20,50,100]:
            k=f'open{i}_{level:03d}';a,b=ev[k],t['events'][k]
            if b is None:errs.append(0. if a is None else 50.+(24.2-a)**2)
            elif a is None:errs.append(100.+(24.2-b)**2)
            else:errs.append(((a-b)/(.3 if i==1 else .5))**2)
    loss['events']=float(np.mean(errs))
    raw={k:np.interp(t['probes'],u,d[k])-t['values'][k] for k in ['x1','x2','A1','A2']}
    # Static model vs selected native low-inertia frame medians. Dynamic windows
    # remain descriptive and receive lower weight; they are never certificates.
    weights=np.where(np.array(t['max_KE_IE'])<.003,1.,.2)
    loss['x']=float(sum(np.average((raw[k]/2.)**2,weights=weights) for k in ['x1','x2']))
    loss['A']=float(.35*sum(np.average((raw[k]/.15)**2,weights=weights) for k in ['A1','A2']))
    loss['completion']=0. if u[-1]>=24.19 else 100.+(24.2-u[-1])**2
    peak=float(d.loc[d.U<7.,'A1'].max());a1=float(np.interp(12.,u,d.A1));a2=float(np.interp(12.,u,d.A2))
    loss['antagonism']=0.
    if c==CASES[0]:
        loss['antagonism']=4.*(max(0.,a1-.05)/.15)**2+4.*(max(0.,.12-peak)/.12)**2
    return dict(case=c,objective=sum(loss.values()),loss=loss,events=ev,FE_events=t['events'],
        probe_error=raw,rmse_mm={k:float(np.sqrt(np.average(raw[k]**2,weights=weights))) for k in ['x1','x2']},
        A1_preupper_peak=peak,A1_at12=a1,A2_at12=a2,RR_antagonism_screen=bool(peak>.1 and a1<.05 and a2>.1),
        Umax=float(u[-1]),max_kkt=float(d.kkt.max()),all_admissible=bool(d.admissible.all()))

def eval9(p,adaptive=False,step=.4,pr=2,save=None):
    t=time.time();res=[]
    try:
        for c in CASES:
            m=LocalRootBeam(p[:7],c,pr,b=10**p[7] if p[7]>-10 else 0.,w=10**p[8])
            if adaptive:d,cert,audit=run_adaptive(m,step=step)
            else:d=s.old.run_path(m,step,24.2);cert=[];audit={}
            z=path_metrics(d,c)
            if save:
                path=HERE/f'{save}_{c}.json';dump(path,d.to_dict(orient='records'));z['path']=str(path)
            if adaptive:z.update(certificates=cert,audit=audit)
            res.append(z)
        return dict(params=list(p[:7]),b=10**p[7] if p[7]>-10 else 0.,w=10**p[8],p9=list(p),
            parameter_names=NAMES,objective=float(np.mean([r['objective'] for r in res])),cases=res,
            adaptive=adaptive,pr=pr,step=step,seconds=time.time()-t)
    except Exception as e:
        return dict(p9=list(p),objective=1e6,error=repr(e),seconds=time.time()-t)

def seeds():
    prev=json.loads((s.OLD/'results'/'RR_REFINED.json').read_text())
    pp=[z['params'] for z in prev]+[s.old.shared_seed(),RL['params']]
    rows=[]
    for p in pp:
        rows.append(p+[-20.,np.log10(RL['w'])])
        rows.append(p+[np.log10(RL['b']),np.log10(RL['w'])])
    return rows

def bench():
    out=[]
    for k,p in enumerate(seeds()):
        r=eval9(p,adaptive=True,step=.3,save=f'control{k}');r['index']=k;out.append(r);dump(HERE/'CONTROLS.json',out)
        print('CONTROL',k,r['objective'],r.get('seconds'),[(z['events']['open1_050'],z['events']['open2_050'],z['rmse_mm']) for z in r.get('cases',[])],flush=True)
    return out

def scan(n):
    controls=json.loads((HERE/'CONTROLS.json').read_text());best=sorted(controls,key=lambda r:r['objective'])[:3]
    rng=np.random.default_rng(908441);bb=np.array(BOUNDS);pp=[]
    for k in range(n):
        p=np.array(best[k%len(best)]['p9'])
        if p[7]<-10:p[7]=-2.8
        p+=rng.normal(0,[.18,.18,.17,.2,.11,.25,.25,.35,.1])
        pp.append(np.clip(p,bb[:,0],bb[:,1]).tolist())
    out=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for k,r in enumerate(pool.map(eval9,pp)):
            r['index']=k;out.append(r);dump(HERE/'SCAN.json',out)
            if k%5==0:print('SCAN',k,'best',min(v['objective'] for v in out),flush=True)
    return out

def refine(n):
    rows=json.loads((HERE/'CONTROLS.json').read_text())+json.loads((HERE/'SCAN.json').read_text())
    starts=sorted(rows,key=lambda r:r['objective'])[:2];out=[];logs=[]
    for k,initial in enumerate(starts):
        def fun(p):
            z=eval9(p);z['start']=k;logs.append(z)
            if len(logs)%10==0:dump(HERE/'REFINE_LOG.json',logs);print('REFINE',k,len(logs),min(v['objective'] for v in logs),flush=True)
            return z['objective']
        p=np.clip(initial['p9'],np.array(BOUNDS)[:,0],np.array(BOUNDS)[:,1])
        opt=minimize(fun,p,method='Nelder-Mead',bounds=BOUNDS,options=dict(maxfev=n,xatol=.005,fatol=.005))
        r=eval9(opt.x,adaptive=True,step=.2,save=f'final{k}');r.update(nfev=opt.nfev,solver_success=bool(opt.success));out.append(r)
        dump(HERE/'REFINED.json',out);dump(HERE/'REFINE_LOG.json',logs)
        print('FINAL',k,r['objective'],flush=True)
    return out

def alternative(n):
    # Independent high-barrier start: do not let low-barrier near-zero seeds
    # exclude the enriched family merely because they rank slightly better.
    p=json.loads((HERE/'CONTROLS.json').read_text())[3]['p9'];logs=[]
    def fun(q):
        r=eval9(q);logs.append(r)
        if len(logs)%10==0:dump(HERE/'BARRIER_REFINE_LOG.json',logs);print('BARRIER',len(logs),min(z['objective'] for z in logs),flush=True)
        return r['objective']
    opt=minimize(fun,p,method='Nelder-Mead',bounds=BOUNDS,options=dict(maxfev=n,xatol=.005,fatol=.005))
    r=eval9(opt.x,adaptive=True,step=.2,save='barrier_final');r.update(nfev=opt.nfev,solver_success=bool(opt.success))
    dump(HERE/'BARRIER_REFINED.json',r);dump(HERE/'BARRIER_REFINE_LOG.json',logs)
    print('BARRIER_FINAL',r['objective'],flush=True)
    return r

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['bench','scan','refine','alternative']);ap.add_argument('--n',type=int,default=80);a=ap.parse_args()
    dump(HERE/'TARGETS.json',TARGETS)
    if a.action=='bench':bench()
    elif a.action=='scan':scan(a.n)
    elif a.action=='refine':refine(a.n)
    else:alternative(a.n)
