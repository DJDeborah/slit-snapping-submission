"""Metastable active-set continuation with event bracketing and same-U checks.

This is not PALC and does not certify completeness or dynamic attraction.
It follows a local stable ancestor, explicitly solves adjacent charts, then
uses signed modal minimizations if needed. Among viable landings it selects
the nearest state, not the globally lowest energy. Original model code is
imported read-only; this helper does not modify any old files.
"""
from pathlib import Path
import json, time
import numpy as np
import pandas as pd
from scipy.linalg import null_space
from scipy.optimize import brentq, root
from fixed_u_multistart import study, OLD, HERE, energy_egh


def margins(m,r):
    y,ch=r[:2]
    out={'lambda':float(r[2])}
    active_index=0
    for i,c in enumerate(ch):
        if c=='C':
            out[f'release_{i+1}']=-float(y[m.N+2+active_index]);active_index+=1
        else:out[f'contact_{i+1}']=float(y[m.TIDX[i]]-m.lb[i])
    return out


def projection(m,r,chart):
    J,H=m.derivatives(r[0][:m.N]);A,_=m.active(chart)
    Z=null_space(np.vstack([J,A]))
    _,_,material_hessian=energy_egh(m,r[0][:m.N])
    HL=material_hessian+np.einsum('k,kij->ij',r[0][m.N:m.N+2],H)
    ev,V=np.linalg.eigh(Z.T@HL@Z)
    return ev,Z@V[:,0]


def stable(m,r,tol=1e-9):
    # A loose KKT residual can admit a spurious positive-eigenvalue state a
    # little beyond a fold. The path wrapper uses stricter stationarity than
    # the historical model's 1e-8 general admissibility threshold.
    if not r[4] or r[3]>1e-10 or r[2]<-tol:return False
    # A zero-multiplier contact cannot stabilize a feasible opening mode.
    # Check the weakest mode after removing weak contacts; if that mode is
    # feasible for either orientation it is a genuine critical-cone descent.
    weak=[];k=0;ch=list(r[1])
    for i,c in enumerate(r[1]):
        if c=='C':
            if abs(r[0][m.N+2+k])<1e-8:weak.append(i);ch[i]='O'
            k+=1
    if weak:
        ev,v=projection(m,r,''.join(ch))
        if ev[0]<-tol:
            vg=v[m.TIDX[weak]]
            if np.all(vg>=-1e-10) or np.all(vg<=1e-10):return False
    return True


def adjacent_charts(chart):
    return [chart]+[chart[:i]+('O' if c=='C' else 'C')+chart[i+1:] for i,c in enumerate(chart)]


def predicted_root(m,current,U0,U,return_predictor=False):
    """Tangent predictor removes tiny-load stagnation of a zero-q root seed."""
    q=current[0][:m.N]
    try:
        rhs=np.zeros(len(current[0]));rhs[m.N+1]=-1./study.S
        tangent=np.linalg.solve(m.jacobian(current[0],current[1],U0),rhs)
        trial=q+(U-U0)*tangent[:m.N]
        if np.max(abs(trial-q))>1.:trial=q
    except np.linalg.LinAlgError:trial=q
    result=m.solve_chart(trial,current[1],U)
    if result[3]>=1e-8 and np.max(abs(trial-q))>1e-14:
        alternate=m.solve_chart(q,current[1],U)
        if alternate[3]<result[3]:result=alternate
    return (result,trial) if return_predictor else result


def polish_critical_point(m,pre,U,Ulo,Uhi):
    """Solve augmented equilibrium + KKT-nullvector equations at a fold.

    The operation only refines a locally detected same-chart critical point;
    it is not a replacement for pseudo-arclength branch continuation.
    """
    y0=pre[0];ch=pre[1];k=len(y0)
    M=m.jacobian(y0,ch,U)
    _,_,VT=np.linalg.svd(M)
    v0=VT[-1]
    def augmented(z):
        y=z[:k];u=z[k];v=z[k+1:]
        return np.r_[m.residual(y,ch,u),m.jacobian(y,ch,u)@v,np.dot(v,v)-1.]
    sol=root(augmented,np.r_[y0,U,v0],options={'xtol':1e-10,'maxfev':3000})
    residual=float(np.max(abs(augmented(sol.x))))
    y=sol.x[:k];u=float(sol.x[k]);q=y[:m.N]
    bb=np.array(m.bounds)
    physical=bool(np.all(q>=bb[:,0]-1e-8) and np.all(q<=bb[:,1]+1e-8)
                  and np.all(y[m.N+2:]<=1e-8))
    near=bool(Ulo-.001<=u<=Uhi+.001)
    confirmed=bool(residual<1e-9 and physical and near)
    info=dict(augmented_residual_inf=residual,confirmed=confirmed,
              critical_U_mm=u,seed_U_mm=float(U),stationary_bracket=[float(Ulo),float(Uhi)],
              nfev=int(sol.nfev),definition='R(y,U)=0; KKT_Jacobian(y,U)v=0; v.v=1')
    if not confirmed:return pre,U,info
    ev,v=projection(m,(y,ch,0.,0.,True,np.zeros(m.N)),ch)
    rr=(y,ch,float(ev[0]),float(np.max(abs(m.residual(y,ch,u)))),physical,v)
    return rr,u,info


def landing_candidates(m,pre,U,release_chart=None,force_modes=False,exclude_critical_seed=False):
    """Find local stable candidates; return all distinct roots we found."""
    q=pre[0][:m.N]
    preferred=release_chart or pre[1]
    charts=list(dict.fromkeys(adjacent_charts(preferred)+adjacent_charts(pre[1])))
    candidates=[]
    def add(r,method):
        if exclude_critical_seed:
            # At a same-chart zero eigenvalue, the old marginal root is not
            # evidence of a stable landing. Finite nearby roots must be both
            # separated from it and strictly stable; continuous bifurcations
            # with no distinct same-U landing are explicitly left unresolved.
            if np.linalg.norm(r[0][:m.N]-q)<1e-4 or r[2]<1e-8:return
        if stable(m,r) and not any(np.max(abs(r[0][:m.N]-a[0][0][:m.N]))<1e-6 for a in candidates):
            candidates.append((r,method))
    for ch in charts:
        add(m.solve_chart(q,ch,U),'adjacent_chart_'+ch)
    ev,mode=projection(m,pre,preferred)
    if force_modes or not candidates:
        # Direct stationarity roots retain both minima and saddles. Only
        # admissible stable roots are eligible as a metastable landing.
        for amp in [-.3,-.1,-.03,.03,.1,.3]:
            seed=q+amp*mode
            add(m.solve_chart(seed,preferred,U),f'modal_root_{amp}')
            add(m.minimize(seed,U),f'modal_minimize_{amp}')
    if not candidates:
        add(m.minimize(q,U),'unperturbed_minimize')
    if ev[0]<-1e-9 or exclude_critical_seed:
        # No imposed-displacement work is supplied during a same-U jump.
        # Do not select a remote higher-energy stationary root merely because
        # it is close in this coordinate norm. The tolerance covers roundoff.
        pre_energy=energy_egh(m,q)[0]
        candidates=[a for a in candidates if energy_egh(m,a[0][0][:m.N])[0]<=pre_energy+1e-10]
    return candidates,ev,mode


def certificate(m,pre,post,U,event,release_chart,method,candidates,critical_point=None):
    a=m.record(pre,U);b=m.record(post,U)
    a['energy']=energy_egh(m,pre[0][:m.N])[0]
    b['energy']=energy_egh(m,post[0][:m.N])[0]
    ev,mode=projection(m,pre,release_chart)
    drop=(a['reaction_model']-b['reaction_model'])/max(abs(a['reaction_model']),1e-15)
    energy_drop=a['energy']-b['energy']
    distance=float(np.linalg.norm(pre[0][:m.N]-post[0][:m.N]))
    # Contact release must expose a negative tangent. A same-chart fold is
    # certified at zero eigenvalue instead, using the augmented equations.
    instability=bool(ev[0]<-1e-9 or (event=='lambda' and critical_point is not None
                     and critical_point.get('confirmed') and abs(ev[0])<1e-7))
    snap=bool(instability and stable(m,post) and post[2]>1e-8 and drop>.05 and energy_drop>1e-10)
    return dict(event=event,U_event_mm=float(U),chart_before=pre[1],
        release_chart=release_chart,chart_after=post[1],method=method,
        released_eigen=float(ev[0]),landing_eigen=float(post[2]),
        before=a,after=b,delta_q_norm=distance,
        delta_x1_mm=b['x1']-a['x1'],delta_x2_mm=b['x2']-a['x2'],
        force_drop_fraction=float(drop),energy_drop=float(energy_drop),
        static_snap=snap,static_snap_back=bool(snap and a['x2']>0>b['x2']),
        sign_reversal_x1=bool(a['x1']*b['x1']<0),sign_reversal_x2=bool(a['x2']*b['x2']<0),
        candidate_count=len(candidates),candidate_methods=[c[1] for c in candidates],
        critical_point=critical_point,
        landing_selection='nearest admissible stable candidate in generalized q, not global minimum',
        qualification='same imposed U; bounded local candidate search, not dynamic-attractor proof')


def run_adaptive(m,step=.25,umax=24.2,min_step=1e-4,event_tol=1e-9,verbose=False):
    """Return DataFrame, certificates and audit. Duplicate U encode jumps.

    Preserves old CSV columns, adding sample_role. At a jump, pre-event and
    post-event states are both saved at exactly the same prescribed U.
    Contact formation events are logged but are not called snaps.
    """
    t0=time.perf_counter();q=np.zeros(m.N);current=m.solve_chart(q,'OO',0.)
    if not stable(m,current):current=m.minimize(q,0.)
    if not stable(m,current):raise RuntimeError('No stable zero-load seed')
    U0=0.;rows=[dict(m.record(current,0.),sample_role='regular')];certs=[];audit=[]
    targets=list(np.unique(np.r_[np.arange(step,umax,step),umax]))
    budget=0
    while targets:
        budget+=1
        if budget>20000:raise RuntimeError('adaptive iteration cap')
        U=float(targets.pop(0))
        if U-U0<1e-10:continue
        q=current[0][:m.N];r,predicted_q=predicted_root(m,current,U0,U,return_predictor=True)
        converged=bool(r[3]<1e-10)
        predictor_step=float(np.linalg.norm(predicted_q-q))
        corrector_step=float(np.linalg.norm(r[0][:m.N]-predicted_q))
        state_step_rms=float(np.linalg.norm(r[0][:m.N]-q)/np.sqrt(m.N))
        branch_continuous=bool(corrector_step<=max(.005,.5*predictor_step)
                               and state_step_rms<=.01)
        pre_m=margins(m,current);post_m=margins(m,r) if converged else {}
        roots=[];local_critical=None
        if converged:
            for key,v0 in pre_m.items():
                v1=post_m[key]
                # Numerical zero at a prior contact event is tolerated.
                # The newly selected chart must carry the subsequent motion.
                threshold=1e-10 if key=='lambda' else 1e-11
                if v0>threshold and v1<-threshold:
                    def f(u):
                        z=predicted_root(m,current,U0,float(u))
                        if z[3]>=1e-10:raise ValueError('stationary branch lost in bracket')
                        return margins(m,z)[key]
                    try:
                        ur=brentq(f,U0,U,xtol=event_tol)
                        roots.append((ur,key))
                    except (ValueError,RuntimeError):pass
        if not roots and U-U0<=min_step and (not stable(m,r) or not branch_continuous):
            # A Newton solve may skip over a fold onto another stable root,
            # so endpoint eigenvalues can both be positive. After refinement,
            # solve the actual local critical equations before allowing that
            # unbracketed branch jump. A confirmed root must lie in this tiny
            # actual displacement interval, not merely close to the seed.
            trial_pre,trial_u,info=polish_critical_point(m,current,U0,U0,U)
            if info['confirmed'] and U0-.001<=trial_u<=U+1e-9:
                local_critical=(trial_pre,trial_u,info)
                roots.append((trial_u,'lambda'))
        if roots:
            ur,key=min(roots)
            pre=predicted_root(m,current,U0,ur)
            critical_point=None
            if key=='lambda':
                if local_critical is not None:pre,ur,critical_point=local_critical
                else:pre,ur,critical_point=polish_critical_point(m,pre,ur,U0,U)
                if not critical_point['confirmed']:
                    # A scalar eigenvalue root can be a discontinuity of the
                    # Newton-selected KKT branch, not a true zero eigenvalue.
                    # The augmented critical equations must confirm it; do
                    # not take a false same-chart event or marginal landing.
                    audit.append(dict(action='rejected_noncritical_eigen_bracket',
                        U0=U0,U1=U,scalar_root_U=ur,critical_point=critical_point))
                    if U-U0>min_step:
                        targets[:0]=[.5*(U0+U),U]
                        continue
                    cand,_,_=landing_candidates(m,current,U,force_modes=True)
                    if not cand:
                        audit.append(dict(action='failure',U=U,
                            reason='unconfirmed eigen bracket and no adjacent stable continuation'))
                        break
                    post,method=min(cand,key=lambda item:np.linalg.norm(item[0][0][:m.N]-q))
                    audit.append(dict(action='unbracketed_transition',U0=U0,U1=U,
                        chart_before=current[1],chart_after=post[1],method=method,
                        reason='unconfirmed eigen bracket at minimum step'))
                    current=post;U0=U;rows.append(dict(m.record(post,U),sample_role='unbracketed_transition'))
                    continue
            ch=list(current[1])
            if key.startswith('release'):ch[int(key[-1])-1]='O'
            elif key.startswith('contact'):ch[int(key[-1])-1]='C'
            release=''.join(ch)
            ev,_=projection(m,pre,release)
            cand,_,_=landing_candidates(m,pre,ur,release,
                    force_modes=bool(ev[0]<-1e-9 or key=='lambda'),exclude_critical_seed=key=='lambda')
            # Reject the just-released boundary root when it is not stable
            # against physically admissible opening; stable() handles this.
            if cand:
                post,method=min(cand,key=lambda item:np.linalg.norm(item[0][0][:m.N]-q))
                # At continuous release both charts represent the same state.
                # Select the newly active/inactive chart explicitly to avoid
                # returning to the old contact on the following load step.
                proposed=m.solve_chart(post[0][:m.N],release,ur)
                if stable(m,proposed) and np.linalg.norm(proposed[0][:m.N]-post[0][:m.N])<1e-6:
                    post=proposed;method+='; switched_to_event_chart'
                cert=certificate(m,pre,post,ur,key,release,method,cand,critical_point)
                certs.append(cert)
                if rows and rows[-1]['U']>ur+1e-12:
                    # Discard only this run's tiny nearcritical ghost tail,
                    # if augmented equations locate the exact fold just
                    # before an inexact saved stationary root. Never alter
                    # archived source files or historical path data.
                    removed=sum(z['U']>ur+1e-12 for z in rows)
                    rows=[z for z in rows if z['U']<=ur+1e-12]
                    audit.append(dict(action='retracted_nearcritical_inexact_states',
                                      U_critical=ur,previous_U0=U0,count=removed))
                rows.append(dict(m.record(pre,ur),sample_role='event_before'))
                rows.append(dict(m.record(post,ur),sample_role='event_after'))
                audit.append(dict(action='bracketed_event',U=ur,event=key,chart=post[1]))
                if verbose:print('event',key,round(ur,9),pre[1],post[1],cert['delta_x1_mm'],cert['delta_x2_mm'],flush=True)
                current=post;U0=ur;targets.insert(0,U)
                continue
        # Accept an ordinary same-chart root only if it stayed admissible
        # and stable. A very large unbracketed increment receives refinement.
        if stable(m,r) and branch_continuous:
            current=r;U0=U
            rows.append(dict(m.record(r,U),sample_role='regular'));continue
        # Adjacent exact KKT roots precede minimization. If a chart switches
        # without a successful bracket, refine first instead of hiding it.
        if U-U0>min_step:
            middle=.5*(U0+U)
            targets[:0]=[middle,U]
            audit.append(dict(action='step_bisection',U0=U0,U1=U,
                predictor_step_norm=predictor_step,corrector_step_norm=corrector_step,
                state_step_rms=state_step_rms,
                reason='same-chart root absent/unstable or predictor-corrector branch-continuity guard'))
            continue
        cand,_,_=landing_candidates(m,current,U,force_modes=False)
        if not cand:
            cand,_,_=landing_candidates(m,current,U,force_modes=True)
        if not cand:
            audit.append(dict(action='failure',U=U,reason='no local admissible stable candidate'))
            break
        post,method=min(cand,key=lambda item:np.linalg.norm(item[0][0][:m.N]-q))
        audit.append(dict(action='unbracketed_transition',U0=U0,U1=U,chart_before=current[1],chart_after=post[1],method=method))
        current=post;U0=U;rows.append(dict(m.record(post,U),sample_role='unbracketed_transition'))
    d=pd.DataFrame(rows)
    checks=dict(seconds=time.perf_counter()-t0,Umax=float(d.U.max()),target_Umax=float(umax),
        max_kkt=float(d.kkt.max()),max_RS_length_error_mm=float(d.max_RS_length_error_mm.max()),
        all_saved_chart_admissible=bool(d.admissible.all()),
        unbracketed_transitions=sum(z['action']=='unbracketed_transition' for z in audit),
        bracketed_events=len(certs),audit=audit,
        limitation='No pseudo-arclength continuation; bounded local metastable selection, not branch completeness or dynamic landing certification.')
    return d,certs,checks


def benchmark():
    shared=json.loads((OLD/'results'/'RL_SHARED_BASELINE.json').read_text())
    output=[]
    for step in [.5,.125]:
        m=study.model(shared['params'],'RL_T8_B8',2)
        d,c,a=run_adaptive(m,step=step,umax=5.,verbose=True)
        d.to_csv(HERE/f'adaptive_shared_RL08_step{step:g}.csv',index=False)
        output.append(dict(step=step,certificates=c,audit=a))
        print('BENCH',step,a,flush=True)
    (HERE/'ADAPTIVE_BENCHMARK.json').write_text(json.dumps(output,indent=2),encoding='utf-8')


def full_smoke():
    refined=json.loads((OLD/'results'/'RL_REFINED.json').read_text())
    variants={
        'shared':json.loads((OLD/'results'/'RL_SHARED_BASELINE.json').read_text()),
        'timing':next(r for r in refined if r['route']=='timing'),
        'selected':next(r for r in refined if r['route']=='mechanism')}
    output=[]
    for name,v in variants.items():
        for case in ['RL_T8_B8','RL_T6_B6']:
            m=study.model(v['params'],case,2)
            d,c,a=run_adaptive(m,step=.5,umax=24.2,verbose=True)
            d.to_csv(HERE/f'adaptive_{name}_{case}_full.csv',index=False)
            output.append(dict(name=name,case=case,params=v['params'],certificates=c,audit=a))
            print('SMOKE',name,case,a['Umax'],a['unbracketed_transitions'],a['seconds'],flush=True)
            (HERE/'ADAPTIVE_FULL_SMOKE.json').write_text(json.dumps(output,indent=2),encoding='utf-8')


if __name__=='__main__':benchmark()
