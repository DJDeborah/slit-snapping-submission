"""Re-solve original frozen analytic model, tracing from the undeformed branch at each width."""
import os
import sys
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[k]='1'
sys.dont_write_bytecode=True
import copy
import json
import time
from pathlib import Path
import pandas as pd
import numpy as np
import scipy.optimize
import scipy.linalg
import scipy.sparse
import matplotlib.pyplot as plt   # import the environment's ABI-compatible dependencies before legacy sources
from force_staircase import OUT, ARCH, BASE

sys.path.insert(0,str(ARCH/'Boundary_Sequence_2026-09-22/code'))
import run_mapped
from run_asymmetry import ext,finite

def width_model(t,b):
    fixed=json.loads((BASE/'results/RL_T8_B8.json').read_text())['parameters']
    geom=copy.deepcopy(ext.GEOMETRIES['RL_G20_T0p8_B0p8'])
    geom.update(top=t,bottom=b)
    ext.GEOMETRIES['STAIRCASE_WIDTH']=geom
    return ext.BoundaryBeam('STAIRCASE_WIDTH',fixed)

def registration(d,audit,umax):
    assert d.U.max()>=umax-1e-8 and d.kkt.max()<1e-8 and audit['unbracketed_transitions']==0
    assert d.admissible.all()
    return dict(U_reached=d.U.max(),max_kkt=d.kkt.max(),unbracketed=audit['unbracketed_transitions'],n_points=len(d))

def root_run(kind,local=False):
    samples=[]
    def fun(width,step=.2,transverse_offset=0):
        t,b=(width,8) if kind=='recovery' else ((width,5) if kind=='instant' else (10,width))
        if kind=='tail':t+=transverse_offset
        else:b+=transverse_offset
        m=width_model(t,b)
        m.evaluation_deadline=time.time()+180
        d,cert,audit=ext.run_adaptive(m,step=step,umax=24.2)
        checked=registration(d,audit,24.2)
        ev=[e for e in cert if finite(e)]
        if kind=='recovery':
            assert [e['event'] for e in ev]==['release_1','lambda','release_2']
            mid,last=ev[1:]
            p0,p1,p2=mid['before']['reaction_model'],mid['after']['reaction_model'],last['before']['reaction_model']
            val=(p2-p1)/(p0-p1)-1
            strip=d[d.U.between(mid['U_event_mm']+1e-10,last['U_event_mm']-1e-10)]
            # Full load recovery occurs first at event #3 immediately before switching.
            assert strip.reaction_model.max()<p2
            extra=dict(U2=mid['U_event_mm'],U3=last['U_event_mm'],P2minus=p0,P2plus=p1,P3minus=p2)
        elif kind=='instant':
            assert [e['event'] for e in ev]==['release_1','lambda','lambda']
            mid=ev[1]
            state=mid['after'];ch=state['chart'];U=state['U']
            assert ch=='OC' and mid['before']['chart']=='OC'
            q=np.fromstring(state['q'],sep=';')
            C=np.vstack([m.derivatives(q)[0],m.active(ch)[0]])
            multip=np.linalg.lstsq(C.T,-m.energy_egh(q)[1],rcond=None)[0]
            y=np.r_[q,multip]
            assert max(abs(m.residual(y,ch,U)))<1e-8
            J=m.jacobian(y,ch,U)
            rhs=np.zeros(len(y));rhs[m.N+1]=-1/ext.S
            z=np.linalg.solve(J,rhs)
            K=z[m.N+1]/ext.S
            eps=1e-5
            sol=[]
            for delta in [-eps,eps]:
                sol.append(m.solve_chart(q,ch,U+delta*1.)[0][m.N+1]/ext.S)
            fd=(sol[1]-sol[0])/(2*eps)
            assert abs(fd-K)<1e-10
            val=K*1e6
            extra=dict(U_landing=U,P_landing=multip[1]/ext.S,K_right=K,K_central_check=fd,mu_landing_native=state['lambda_min'],p2=-multip[-1])
        else:
            lo=d[np.isclose(d.U,20.,atol=1e-8,rtol=0)].iloc[-1];hi=d.iloc[-1]
            assert all(e['U_event_mm']<20 for e in ev)
            assert lo.chart==hi.chart=='OO'
            val=(hi.reaction_model-lo.reaction_model)/lo.reaction_model
            extra=dict(P20=lo.reaction_model,P24p2=hi.reaction_model)
        samples.append(dict(scan=kind,wT_mm=t,wB_mm=b,step=step,n_events=len(ev),criterion=val,**extra,**checked))
        print(samples[-1],flush=True)
        pd.DataFrame(samples).to_csv(OUT/(kind+('_local_track.csv' if local else '_root_track.csv')),index=False)
        return val
    bracket=(6.875,7.) if kind=='recovery' else ((8.,9.) if kind=='instant' else (5.,6.))
    if local:
        spec=json.loads((OUT/(kind+'_root.json')).read_text())
        main='wB' if kind=='tail' else 'wT'; other='wT' if kind=='tail' else 'wB'
        root=spec['root_mm'];unit=(.004 if kind=='tail' else .01)
        orth_mode='backward; wT=10 is upper bound' if kind=='tail' else 'centered'
        memo={}
        def point(offset):
            if offset not in memo:memo[offset]=fun(root,.1,offset)
            return memo[offset]
        out={'control':main,'orthogonal':other,'actual_coordinates_mm':{'wB':root if kind=='tail' else (5 if kind=='instant' else 8),'wT':10 if kind=='tail' else root},
             'orthogonal_method':orth_mode,'orthogonal_halfstep_mm':unit,'test_increment_U_mm':.1}
        dm=(spec['step01_bracket_values'][1]-spec['step01_bracket_values'][0])/.004
        for h in (unit,unit/2):
            if kind=='tail':dp=(3*spec['step01_criterion_at_root']-4*point(-h)+point(-2*h))/(2*h)
            else:dp=(point(h)-point(-h))/(2*h)
            out['derivative_other_per_mm_h'+str(h)]=dp
        out['derivative_main_per_mm']=dm
        out['derivative_other_per_mm']=dp
        out['abs_sensitivity_other_over_main']=abs(dp/dm)
        out['abs_sensitivity_other_over_main_equal_fractional_width']=abs(dp*out['actual_coordinates_mm'][other]/(dm*out['actual_coordinates_mm'][main]))
        out['boundary_slope_dmain_dother']=-dp/dm
        (OUT/(kind+'_local_sensitivity.json')).write_text(json.dumps(out,indent=2))
        return
    root=scipy.optimize.brentq(fun,*bracket,xtol=2e-7)
    refined=fun(root,.1)
    # Preserve the local sign bracket with independently seeded, finer full-stroke sweeps.
    sides=[fun(root+delta,.1) for delta in [-.002,.002]]
    (OUT/(kind+'_root.json')).write_text(json.dumps(dict(root_mm=root,step02_root_bracket=bracket,step01_criterion_at_root=refined,
        step01_width_bracket=[root-.002,root+.002],step01_bracket_values=sides),indent=2))

def rise_check():
    par=('RL',15,7)
    m,_,_=run_mapped.make(*par)
    src=ARCH/'Boundary_Sequence_2026-09-22/data/mapped/RL_Y15_T7_B10_h0p2_PR2.json'
    j=json.loads(src.read_text())
    cert=[e for e in j['certificates'] if finite(e)]
    e=cert[1];U=e['U_event_mm']
    checks={}
    for label in ['before','after']:
        state=e[label];q=np.fromstring(state['q'],sep=';')
        C=np.vstack([m.derivatives(q)[0],m.active(state['chart'])[0]])
        multip=np.linalg.lstsq(C.T,-m.energy_egh(q)[1],rcond=None)[0]
        y=np.r_[q,multip]
        checks[label]=dict(P_from_dual=multip[1]/ext.S,P_native=state['reaction_model'],
            U=state['U'],p_upper=-multip[-1],source_residual=max(abs(m.residual(y,state['chart'],U))),E_from_q=m.energy_egh(q)[0],E_native=state['energy'])
        assert abs(checks[label]['P_from_dual']-checks[label]['P_native'])<1e-10
        assert checks[label]['source_residual']<1e-8
    out=dict(registered_shift_mm=15,wT_mm=7,wB_mm=10,chart_before=e['chart_before'],chart_after=e['chart_after'],
         stationary_point=e['critical_point'],released_eig=e['released_eigen'],landing_eig=e['landing_eigen'],
         candidate_count=e['candidate_count'],candidate_methods=e['candidate_methods'],signed_drop_fraction=e['force_drop_fraction'],
         endpoints=checks,additional_traces=[])
    for h in [.2,.1,.05,.025]:
        m,_,_=run_mapped.make(*par)
        d,c,a=ext.run_adaptive(m,step=h,umax=2.)
        # Shortened stroke replays the ingress to the three early events only.
        out['additional_traces'].append(dict(step=h,events=[dict(U=e['U_event_mm'],event=e['event'],chart=e['chart_before'],D_pct=100*e['force_drop_fraction'],
            dq=e['delta_q_norm'],G=e['energy_drop']) for e in c if finite(e)],**registration(d,a,2.)))
        (OUT/'force_rise_audit.json').write_text(json.dumps(out,indent=2))
        print(out['additional_traces'][-1],flush=True)

if __name__=='__main__':
    if sys.argv[1]=='rise':rise_check()
    else:root_run(sys.argv[1],local='--sensitivity' in sys.argv)
