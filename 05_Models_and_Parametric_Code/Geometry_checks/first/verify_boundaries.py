"""Fixed-law neck-width transitions, virgin ingress and same-U candidates.
Run after scan_first.py. Stable lower-energy endpoints are static candidates.
"""
from scan_first import *
def bracket_source(s,t,b,seed):
    z,fields=release(t,b,s,seed)
    if fields['p2']<=0 or fields['p1_prime']>=0:
        raise RuntimeError(('inadmissible branch',s,t,b))
    return z,fields
def critical_width(s,seeds,axis,fixed,left,right):
    def at(x):
        t,b=(fixed,x) if axis=='bottom' else (x,fixed)
        seed=seeds[int(round(t)),int(round(b))]
        return bracket_source(s,t,b,seed)
    x=brentq(lambda x:at(x)[1]['kappa_open'],left,right,xtol=2e-11)
    z,r=at(x);r.update(curvature(z),**trace(z,.045))
    assert r['verified'] and abs(r['mu_OC'])<1e-10
    # Evaluate local fixed-law derivatives by recomputing the contact-release
    # state. Same-scale logarithmic sensitivities are dimensionless.
    t,b=r['wT_mm'],r['wB_mm'];h=.001
    d_t=(release(t+h,b,s,z)[1]['kappa_open']-release(t-h,b,s,z)[1]['kappa_open'])/(2*h)
    d_b=(release(t,b+h,s,z)[1]['kappa_open']-release(t,b-h,s,z)[1]['kappa_open'])/(2*h)
    r.update(varied=axis,lower_bracket_mm=left,upper_bracket_mm=right,
      dkappa_dwT=d_t,dkappa_dwB=d_b,ratio_equal_percent_B_to_T=abs(b*d_b/(t*d_t)))
    return r
def candidate(s,t,b,seed):
    z,r=bracket_source(s,t,b,seed);r.update(curvature(z),**trace(z,.045))
    assert r['verified']
    if r['mu_OC']>=0:
        r.update(endpoint='local continuation',drop_pct=0.,delta_q_norm=0.);return r
    U=z[-1];q=z[:n];y=np.delete(z[:-1],-2);J=m.jacobian(y,'OC',U)
    Z=null_space(J[n:,:n]);_,v=eigh(Z.T@J[:n,:n]@Z)
    v=Z@v[:,0];v/=v[t1];cands=[];num=0
    for amp in [.003,.008,.015,.03,.05,.08,.13,.2,.35,.7]:
        for ch in ['OC','OO']:
            try:y2=solve(q+amp*v,ch,U)
            except RuntimeError:continue
            qt=y2[:n]; p=-y2[n+2:];g=qt[m.TIDX]-m.lb
            if min(g)<-1e-8 or (len(p) and min(p)<-1e-8):continue
            JJ=m.jacobian(y2,ch,U);zz=null_space(JJ[n:,:n]);ev=np.linalg.eigvalsh(zz.T@JJ[:n,:n]@zz)[0]
            dg=m.energy(q)[0]-m.energy(qt)[0];dq=np.linalg.norm(qt-q)
            if dg<1e-15 or ev<1e-10 or dq<1e-6:continue
            if any(np.linalg.norm(qt-yy[:n])<1e-6 for _,_,yy,*_ in cands):continue
            cands.append((dq,ch,y2,ev,dg))
    if not cands:r['endpoint']='not resolved';return r
    dq,ch,y2,ev,dg=min(cands,key=lambda c:c[0]);dx=m.observables(y2[:n])[0]-m.observables(q)[0]
    D=r['P_hat']-y2[n+1]/m.S
    r.update(endpoint=ch,drop_pct=100*D/r['P_hat'],P_hat_after=y2[n+1]/m.S,
         delta_q_norm=dq,dx1_mm=dx[0],dx2_mm=dx[1],G_hat=dg,D_hat=D,candidate_eig=ev,
         candidate_count=len(cands),candidate_resid=max(abs(m.residual(y2,ch,U))))
    return r
if __name__=='__main__':
    seeds=archive();s=.8
    bounds=[critical_width(s,seeds,'bottom',t,8,10) for t in [6,7,8,9,10]]
    bounds +=[critical_width(s,seeds,'top',b,8 if b==9 else 5,10 if b==9 else 6) for b in [9,10]]
    pd.DataFrame(bounds).to_csv(out/'physical_width_transitions_s080.csv',index=False)
    print('WIDTH',[(x['wT_mm'],x['wB_mm'],x['ratio_equal_percent_B_to_T']) for x in bounds],flush=True)
    examples=[candidate(s,8,b,seeds[8,b]) for b in [8,9,10]]
    pd.DataFrame(examples).to_csv(out/'same_input_geometry_examples.csv',index=False)
    print('LAND',[(r['wB_mm'],r['endpoint'],r.get('drop_pct')) for r in examples],flush=True)
    # In the lower-left corner of the (s*, wT, wB) map, find the point
    # where the upper multiplier also vanishes and the assumed single-release
    # chart loses strict complementarity.
    seed=seeds[2,10]; x=brentq(lambda s:release(2,10,s,seed)[1]['p2'],.2,1)
    z,r=release(2,10,x,seed);r.update(curvature(z),**trace(z,.045))
    pd.DataFrame([r]).to_csv(out/'simultaneous_release_margin.csv',index=False)
    print('COMPETING',r,flush=True)
