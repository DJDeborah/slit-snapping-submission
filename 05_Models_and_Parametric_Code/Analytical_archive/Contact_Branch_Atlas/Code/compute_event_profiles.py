"""Re-evaluate conditional energies at the exact certified event shortenings."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from campaign_model import ResponseModel,OUT,clean,run
from energy_profiles import conditional

def main():
    for p in ['Data/Paths','Data/Events']: (OUT/p).mkdir(parents=True,exist_ok=True)
    audit=[]
    for case in ['RR_T8_B8','RL_T8_B8']:
        d,r=run(case,step=.125,tag=case+'__arc__fresh',max_seconds=240)
        old=json.loads((OUT/'Inputs/Archived'/f'{case}__arc__base.json').read_text())
        assert len(r['events'])==len(old['events'])
        du=max(abs(a['U_event_mm']-b['U_event_mm']) for a,b in zip(r['events'],old['events']))
        audit.append(dict(case=case,events=len(r['events']),max_U_difference_mm=du,max_kkt=d.kkt.max()))
        print('FRESH',case,du,flush=True)
    m=ResponseModel('RL_T8_B8')
    ev=json.loads((OUT/'Data/Events/RL_T8_B8__arc__fresh.json').read_text())['events']
    allrows=[];endpoint=[]
    for name,key,i in [('E1','release_1',0),('E2','lambda',0),('E3','release_2',1)]:
        e=next(e for e in ev if e['event']==key);U=e['U_event_mm']
        seeds=[np.fromstring(e[s]['q'],sep=';')[:m.N] for s in ['before','after']]
        angles0=[q[m.TIDX[i]] for q in seeds]
        lo=max(m.lb[i],min(angles0)-.018);hi=max(angles0)+(.014 if i==0 else .08)
        grid=np.unique(np.r_[np.linspace(lo,hi,105),angles0,np.linspace(angles0[0]-.003,angles0[0]+.003,41)])
        grid=grid[grid>=m.lb[i]-1e-12]
        for side,q in zip(['before','after'],seeds):
            endpoint.append(dict(event=name,U=U,side=side,angle=q[m.TIDX[i]],gap=q[m.TIDX[i]]-m.lb[i],energy=m.energy(q)[0],x1=m.observables(q)[0][0],x2=m.observables(q)[0][1],q=';'.join('%.16g'%v for v in q)))
        for direction in [1,-1]:
            prev=seeds[0] if direction==1 else seeds[1]
            for n,a in enumerate(grid[::direction]):
                guesses=[prev]
                if n%15==0:guesses.extend(seeds)
                cc=[]
                for seed in guesses:
                    try:
                        q,info=conditional(m,seed,U,i,float(a))
                        if not info['valid']:continue
                        if any(np.max(abs(q-z))<1e-6 for z in cc):continue
                        cc.append(q);x=m.observables(q)[0]
                        allrows.append(dict(event=name,U=U,slit=i+1,direction=direction,angle=a,gap=a-m.lb[i],x1=x[0],x2=x[1],q=';'.join('%.16g'%v for v in q),**info))
                    except (ValueError,np.linalg.LinAlgError):pass
                if cc:prev=min(cc,key=lambda q:m.energy(q)[0])
        print('PROFILE',name,U,'n',sum(r['event']==name for r in allrows),flush=True)
    pd.DataFrame(allrows).to_csv(OUT/'Data/exact_event_conditional_profiles.csv',index=False)
    pd.DataFrame(endpoint).to_csv(OUT/'Data/exact_event_endpoints.csv',index=False)
    (OUT/'Checks/fresh_path_audit.json').write_text(json.dumps(clean(audit),indent=2))

if __name__=='__main__':main()
