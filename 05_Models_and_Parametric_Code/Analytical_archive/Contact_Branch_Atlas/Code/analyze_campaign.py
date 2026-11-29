"""Event energy, physical mode fields and relaxed interaction along computed paths."""
from pathlib import Path
import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
from scipy.linalg import null_space,eigh
from campaign_model import ResponseModel,OUT,clean
from matrix_model import MatrixModel


def components(m):
    mm=MatrixModel(m.case);T=mm.Tinv
    comp={}
    for e,(S,K) in enumerate(zip(mm.selectors,mm.element_K)):
        axial=np.zeros_like(K);axial[0,0]=K[0,0]
        kind=m.elastic[e][2]
        comp[f'e{e}_axial']=T.T@S.T@axial@S@T
        bending=T.T@S.T@(K-axial)@S@T
        if m.case.startswith('EXP_') and e in [0,7]:
            bc=m.case.rsplit('_',1)[1];typ=bc[-1] if e==0 else bc[1]
            bending*=10**m.logs[['c','r'].index(typ)]
        comp[f'e{e}_{kind}_bending']=bending
    comp['mouth_alignment']=T.T@mm.Cmouth.T@mm.Kmouth@mm.Cmouth@T
    comp['opening_self']=T.T@mm.P.T@np.diag(np.diag(mm.Kdir))@mm.P@T
    kd=mm.Kdir-np.diag(np.diag(mm.Kdir))
    comp['direct_interaction']=T.T@mm.P.T@(kd*m.coupling_scale)@mm.P@T
    assert np.max(abs(sum(comp.values())-m.K))<1e-12
    return comp


def interaction(m,y,ch,U):
    q=y[:m.N];_,J,Hc,*_=m.geometry(q,U);HE=m.energy(q)[2];HG=np.einsum('k,kij->ij',y[m.N:m.N+2],Hc);HL=HE+HG
    T=m.eye[m.TIDX];C=np.vstack([J,T]);lm=np.linalg.lstsq(C.T,-m.energy(q)[1],rcond=None)[0]
    B=np.block([[HL,C.T],[C,np.zeros((4,4))]])
    rhs=np.zeros((len(B),3));rhs[-2:,:2]=np.eye(2);rhs[m.N+1,2]=-1/m.S
    dy=np.linalg.solve(B,rhs);K=-dy[-2:,:2];kU=-dy[-2:,2];r=-lm[-2:]
    Zint=null_space(C);internal=np.linalg.eigvalsh(Zint.T@HL@Zint)[0]
    A=[i for i,c in enumerate(ch) if c=='C'];O=[i for i,c in enumerate(ch) if c=='O']
    tp=np.zeros(2)
    if O:tp[O]=-np.linalg.solve(K[np.ix_(O,O)],kU[O])
    rp=kU+K@tp;qp=dy[:m.N,2]+dy[:m.N,:2]@tp
    ZA=null_space(np.vstack([J,m.active(ch)]));active=np.linalg.eigvalsh(ZA.T@HL@ZA)[0]
    cond=float(np.linalg.cond(m.jacobian(y,ch,U)))
    row=dict(U_mm=U,chart=ch,internal_eigen=internal,active_eigen=active,regular=bool(internal>1e-9 and active>1e-8 and cond<1e11),cond=cond,
        K11=K[0,0],K12=K[0,1],K22=K[1,1],k1U=kU[0],k2U=kU[1],r1=r[0],r2=r[1],
        dp1_dU=rp[0],dp2_dU=rp[1],interaction_load1=(K@tp)[0],interaction_load2=(K@tp)[1],
        dx1_dU=(m.observables(q)[1]@qp)[0],dx2_dU=(m.observables(q)[1]@qp)[1],
        K12_direct=m.direct12*m.coupling_scale,
        K12_geometric=float((dy[:m.N,:2].T@HG@dy[:m.N,:2])[0,1]),
        K12_material=float((dy[:m.N,:2].T@HE@dy[:m.N,:2])[0,1]),
        schur_identity_error=float(np.max(abs(dy[:m.N,:2].T@HL@dy[:m.N,:2]-K))))
    return row


def event_analysis(m,event,index,tag,comp):
    y,ch,U=m.state(event['before']);ya,cha,Ua=m.state(event['after']);q=y[:m.N];qa=ya[:m.N]
    assert abs(U-Ua)<1e-9
    _,J,Hc,*_=m.geometry(q,U);HE=m.energy(q)[2];HG=np.einsum('k,kij->ij',y[m.N:m.N+2],Hc);HL=HE+HG
    release=event['release_chart'];Z=null_space(np.vstack([J,m.active(release)]));Zold=null_space(np.vstack([J,m.active(ch)]))
    p,D,w,recs=m.fields(q,npts=15)
    metric=np.einsum('p,pki,pkj->ij',w,D,D)/w.sum();G=Z.T@metric@Z
    val,V=eigh(Z.T@HL@Z,G);v=Z@V[:,0]
    released=[i for i in range(2) if ch[i]=='C' and release[i]=='O']
    if released and v[m.TIDX[released[0]]]<0:v=-v
    elif not released and m.observables(q)[1][0]@v<0:v=-v
    field=np.einsum('pki,i->pk',D,v)
    pa=m.fields(qa,npts=15)[0];jump=pa-p
    jump_rms=np.sqrt(np.sum(w*np.sum(jump**2,axis=1))/w.sum())
    E=m.energy(q)[0];Ea=m.energy(qa)[0]
    oldval=eigh(Zold.T@HL@Zold,Zold.T@metric@Zold,eigvals_only=True)[0]
    finite=bool(jump_rms>1e-4)
    rows=dict(tag=tag,case=m.case,scheme=m.scheme,index=index,U_mm=U,event=event['event'],source_chart=ch,release_chart=release,landing_chart=cha,
        source_energy=E,landing_energy=Ea,energy_release=E-Ea,finite=finite,jump_RMS_mm=jump_rms,
        source_eigen=oldval,released_eigen=val[0],material_curvature=v@HE@v,geometric_curvature=v@HG@v,
        curvature_identity_error=abs(v@HL@v-val[0]),metric_min_eigen=np.linalg.eigvalsh(G)[0],
        dx1_mm=event['delta_x1_mm'],dx2_mm=event['delta_x2_mm'],
        x1_before=event['before']['x1'],x1_after=event['after']['x1'],x2_before=event['before']['x2'],x2_after=event['after']['x2'],
        crossing=bool(finite and (event['before']['x1']*event['after']['x1']<0 or event['before']['x2']*event['after']['x2']<0)),
        residual=max(np.max(abs(m.residual(y,ch,U))),np.max(abs(m.residual(ya,cha,U)))),
        mode_feasible=bool(all(v[m.TIDX[i]]>=-1e-10 for i in released)),
        effective_slit_count=float(np.sum(v[m.TIDX]**2)**2/np.sum(v[m.TIDX]**4)))
    emode=w*np.sum(field**2,axis=1);ejump=w*np.sum(jump**2,axis=1)
    for region in sorted(set(r['region'] for r in recs)):
        mask=np.array([r['region']==region for r in recs]);rows['Pmode_'+region]=float(emode[mask].sum()/emode.sum())
        rows['Pjump_'+region]=float(ejump[mask].sum()/ejump.sum()) if finite else 0.
    terms=[]
    for name,K in comp.items():terms.append(dict(tag=tag,index=index,component=name,energy_before=.5*q@K@q,energy_after=.5*qa@K@qa,release=.5*q@K@q-.5*qa@K@qa,mode_curvature=v@K@v))
    extra=m.energy(q)[0]-.5*q@m.K@q;extraa=m.energy(qa)[0]-.5*qa@m.K@qa
    terms.append(dict(tag=tag,index=index,component='identified_local_enrichment',energy_before=extra,energy_after=extraa,release=extra-extraa,mode_curvature=v@(HE-m.K)@v))
    terms.append(dict(tag=tag,index=index,component='geometric_tangent',energy_before=None,energy_after=None,release=None,mode_curvature=v@HG@v))
    assert abs(sum(t['release'] or 0 for t in terms)-(E-Ea))<1e-10
    frows=[]
    if finite:
        pp,DD,ww,rr=m.fields(q,npts=35,plot=True);ppa=m.fields(qa,npts=35,plot=True)[0];ff=np.einsum('pki,i->pk',DD,v)
        for point,landing,f,r in zip(pp,ppa,ff,rr):frows.append(dict(tag=tag,index=index,region=r['region'],element=r['element'],xi=r['xi'],x=point[0],y=point[1],landing_x=landing[0],landing_y=landing[1],mode_x=f[0],mode_y=f[1]))
    return clean(rows),clean(terms),clean(frows)


def main():
    events=[];terms=[];fields=[];paths=[];fail=[]
    for p in sorted((OUT/'Data/Events').glob('*.json')):
        info=json.loads(p.read_text());tag=p.stem
        if 'case' not in info:continue
        m=ResponseModel(info['case'],info['scheme'],info.get('logs',[0,0]),info.get('coupling_scale',1),info.get('barrier_scale',1));comp=components(m)
        for k,e in enumerate(info['events']):
            try:
                a,b,c=event_analysis(m,e,k,tag,comp);events.append(a);terms.extend(b);fields.extend(c)
            except Exception as ex:fail.append(dict(tag=tag,index=k,stage='event',error=repr(ex)))
        d=pd.read_csv(OUT/'Data/Paths'/(tag+'.csv'))
        for i,rec in d.iterrows():
            try:
                y,ch,U=m.state(rec);row=interaction(m,y,ch,U);row.update(tag=tag,case=m.case,scheme=m.scheme,path_index=i,sample_role=rec.sample_role)
                paths.append(clean(row))
            except Exception as ex:fail.append(dict(tag=tag,index=i,stage='path',error=repr(ex)))
        print('ANALYSIS',tag,len(d),len(info['events']),flush=True)
    pd.DataFrame(events).to_csv(OUT/'Data/Analysis/event_mechanisms.csv',index=False)
    pd.DataFrame(terms).to_csv(OUT/'Data/Analysis/energy_and_curvature_components.csv',index=False)
    pd.DataFrame(fields).to_csv(OUT/'Data/Analysis/event_fields.csv',index=False)
    pd.DataFrame(paths).to_csv(OUT/'Data/Analysis/path_interaction.csv',index=False)
    (OUT/'Data/Analysis/analysis_failures.json').write_text(json.dumps(fail,indent=2))
    print('TOTAL',len(events),len(paths),'FAILURES',len(fail),flush=True)

if __name__=='__main__':main()
