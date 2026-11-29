"""Independent local finite-difference checks and release-package provenance."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,hashlib
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.optimize import root
from campaign_model import ResponseModel,Adapter,OUT,clean,LEDGER
from analyze_campaign import interaction,components,event_analysis
CASES=['RR_T8_B8','RL_T8_B8']

def angular_resistance(m,q0,U,theta):
    T=m.eye[m.TIDX];_,J,*_=m.geometry(q0,U)
    l0=np.linalg.lstsq(np.vstack([J,T]).T,-m.energy(q0)[1],rcond=None)[0]
    def R(y):
        q=y[:m.N];c,J,*_=m.geometry(q,U)
        return np.r_[m.energy(q)[1]+J.T@y[m.N:m.N+2]+T.T@y[-2:],c,T@q-theta]
    def JAC(y):
        q=y[:m.N];_,J,Hc,*_=m.geometry(q,U);C=np.vstack([J,T]);H=m.energy(q)[2]+np.einsum('k,kij->ij',y[m.N:m.N+2],Hc)
        return np.block([[H,C.T],[C,np.zeros((4,4))]])
    sol=root(R,np.r_[q0,l0],jac=JAC,tol=1e-11)
    assert np.max(abs(R(sol.x)))<1e-9
    return -sol.x[-2:]

def main():
    rows=[];coords=[];observers=[];ec=[];tc=[];fr=[]
    for case in CASES:
        m=ResponseModel(case);ad=Adapter(m)
        d=pd.read_csv(OUT/'Data/Paths'/f'{case}__arc__fresh.csv')
        rec=d.iloc[(d.U-6).abs().argmin()];q0=np.fromstring(rec.q,sep=';');y=ad.solve_chart(q0,'OC',6.)[0];q=y[:m.N]
        r=interaction(m,y,'OC',6.);r['case']=case
        h=1e-5;Kfd=np.zeros((2,2))
        for j in range(2):
            theta=q[m.TIDX].copy();theta[j]+=h;rp=angular_resistance(m,q,6.,theta)
            theta[j]-=2*h;rm=angular_resistance(m,q,6.,theta);Kfd[:,j]=(rp-rm)/(2*h)
        hU=1e-4
        kfd=(angular_resistance(m,q,6+hU,q[m.TIDX])-angular_resistance(m,q,6-hU,q[m.TIDX]))/(2*hU)
        yp=ad.solve_chart(q,'OC',6+hU)[0];ym=ad.solve_chart(q,'OC',6-hU)[0]
        pfd=(-yp[-1]+ym[-1])/(2*hU)
        r.update(K12_FD=Kfd[0,1],max_K_FD_error=np.max(abs(Kfd-np.array([[r['K11'],r['K12']],[r['K12'],r['K22']]]))),
            max_kU_FD_error=np.max(abs(kfd-np.array([r['k1U'],r['k2U']]))),dp2_dU_FD=pfd,dp2_FD_error=abs(pfd-r['dp2_dU']))
        assert max(r['max_K_FD_error'],r['max_kU_FD_error'],r['dp2_FD_error'])<1e-7
        rows.append(r)
        for name,p in m.ref.items():coords.append(dict(case=case,node=name,X_mm=p[0]*m.S,Y_mm=p[1]*m.S))
        for i,(gap,depth) in enumerate(m.aperture_constants):observers.append(dict(case=case,slit=i+1,mouth_minus=f'R{2*i+1}',mouth_plus=f'R{2*i+2}',gap0_mm=gap,depth_mm=depth,theta_contact_rad=m.lb[i]))
        info=json.loads((OUT/'Data/Events'/f'{case}__arc__fresh.json').read_text());comp=components(m)
        for k,e in enumerate(info['events']):
            a,b,c=event_analysis(m,e,k,case+'__arc__fresh',comp);ec.append(a);tc.extend(b);fr.extend(c)
    for file,records in [('interaction_at_U6_verified',rows),('geometry_reference_nodes_mm',coords),('physical_observers',observers),('fresh_event_audit',ec),('fresh_event_energy_terms',tc),('fresh_event_mode_fields',fr)]:
        pd.DataFrame(records).to_csv(OUT/'Data'/f'{file}.csv',index=False)
    LEDGER.loc[CASES].to_csv(OUT/'Data/frozen_coefficients.csv')
    # Verify the archived event certificate magnitudes against fresh events.
    old=pd.read_csv(OUT/'Data/event_certificates.csv');new=pd.DataFrame(ec)
    joined=old.merge(new,on=['case','index'],suffixes=('_old','_fresh'))
    checks={k:float(abs(joined[k+'_old']-joined[k+'_fresh']).max()) for k in ['U_mm','energy_release','released_eigen','dx1_mm','dx2_mm']}
    assert checks['U_mm']<1e-7 and checks['energy_release']<1e-10
    (OUT/'Checks/fresh_vs_archived_event_errors.json').write_text(json.dumps(checks,indent=2))
    inv=[]
    for path in sorted((OUT/'Inputs').rglob('*')):
        if path.is_file():inv.append(dict(path=str(path.relative_to(OUT)).replace('\\','/'),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (OUT/'Checks/input_sha256.json').write_text(json.dumps(inv,indent=2))
    print(json.dumps(clean(dict(derivative_checks=rows,event_errors=checks)),indent=2))

if __name__=='__main__':main()
