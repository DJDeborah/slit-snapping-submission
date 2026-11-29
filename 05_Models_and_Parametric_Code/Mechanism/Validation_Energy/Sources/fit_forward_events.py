"""Forward-path-only refinement; hidden stationary roots cannot lower loss."""
import search_corrected as s
from local_root_energy import LocalRootBeam
from search_corrected import np,json,Path,time
import sys
sys.path.insert(0,str(s.HERE/'branch_diagnostic'))
from adaptive_active_path import run_adaptive
from scipy.optimize import least_squares
from concurrent.futures import ProcessPoolExecutor
OUT=s.HERE/'forward_fit';OUT.mkdir(exist_ok=True)
SEED=json.loads((s.HERE/'critical_fit'/'FITTED.json').read_text())
X0=np.r_[SEED['params'],np.log10(SEED['b']),np.log10(SEED['w'])]
FREE=np.array([0,1,2,3,7])
TARGET={'RL_T8_B8':[3.124348813412122,11.913662781341188],
        'RL_T6_B6':[2.041076036316577,16.436603551640587]}

def compute(y):
    x=X0.copy();x[FREE]=y;r=[];detail=[];begin=time.time()
    try:
        for c in s.CASES:
            m=LocalRootBeam(x[:7],c,2,10**x[7],10**x[8]);d,cs,audit=run_adaptive(m,step=.4)
            snaps=[z for z in cs if z['static_snap']]
            first=next(z for z in snaps if z['U_event_mm']<6.)
            upper=next(z for z in snaps if z['U_event_mm']>6. and z['static_snap_back'])
            uu=[first['U_event_mm'],upper['U_event_mm']]
            r.extend((np.array(uu)-TARGET[c])/.12)
            r.append(max(0.,1.5-first['delta_x1_mm'])/.5)
            probes=[6.,10.] if c==s.CASES[0] else [6.,14.];f=s.native(c);xe=[]
            for u in probes:
                for key in ['x1','x2']:
                    err=np.interp(u,d.U,d[key])-np.interp(u,f['U'],f[key]);r.append(err/1.5);xe.append(err)
            detail.append(dict(case=c,critical_U=uu,first_dx1=first['delta_x1_mm'],first_force_drop=first['force_drop_fraction'],
                upper_delta_x2=upper['delta_x2_mm'],upper_force_drop=upper['force_drop_fraction'],amplitude_errors_mm=xe))
        vec=np.array(r);out=dict(params=x[:7],b=10**x[7],w=10**x[8],cost=float(vec@vec),cases=detail,seconds=time.time()-begin)
    except Exception as ex:
        vec=np.ones(14)*100.;out=dict(params=x[:7],b=10**x[7],w=10**x[8],cost=float(vec@vec),error=repr(ex),seconds=time.time()-begin)
    return vec,out

def main():
    logs=[];cache={}
    def fun(y):
        key=tuple(y)
        if key not in cache:
            vec,out=compute(y);cache[key]=(vec,out);logs.append(out);s.dump(OUT/'LOG.json',logs)
            print('FORWARD_FIT',len(logs),out['cost'],out.get('cases',[]),flush=True)
        return cache[key][0]
    with ProcessPoolExecutor(max_workers=4) as pool:
        def jac(y):
            base=fun(y);h=np.array([.0004,.0004,.0004,.0004,.0005]);ys=[y+np.eye(5)[j]*h[j] for j in range(5)]
            futures=[pool.submit(compute,v) for v in ys];cols=[]
            for j,(yy,job) in enumerate(zip(ys,futures)):
                val,out=job.result();cache[tuple(yy)]=(val,out);logs.append(out);cols.append((val-base)/h[j])
            s.dump(OUT/'LOG.json',logs);return np.column_stack(cols)
        fullb=np.array(s.BOUNDS+[(-1.,1.8),(-2.5,-.8)])[FREE]
        opt=least_squares(fun,X0[FREE],jac=jac,bounds=(fullb[:,0],fullb[:,1]),max_nfev=16,
            x_scale=np.array([.1,.1,.2,.2,.3]),ftol=2e-4,xtol=2e-4,gtol=2e-4)
    best=min(logs,key=lambda z:z['cost']);best.update(nfev=opt.nfev,success=bool(opt.success),message=str(opt.message),forward_loading_evaluated=True)
    s.dump(OUT/'FITTED.json',best);s.dump(OUT/'LOG.json',logs)
    print('FORWARD_RESULT',s.old.clean(best),flush=True)

if __name__=='__main__':main()
