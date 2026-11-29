"""Portable reconstruction, physical-mode and energy analysis of frozen 29-q data.

Run with Python + NumPy + SciPy. No archived model modules are imported.
All energies use the inherited dimensionless effective energy; they are not joules.
"""
from pathlib import Path
import json,csv,os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from scipy.linalg import null_space,eigh
from scipy.optimize import root
OUT=Path(__file__).resolve().parent
def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    return x
def dump(name,x):(OUT/name).write_text(json.dumps(clean(x),indent=2))
def csvout(name,rows):
    if not rows:return
    with (OUT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
from portable_model import Model

def participation(field,w,records):
    integrals=w*np.sum(field**2,axis=1);total=integrals.sum();regions={}
    for val,rec in zip(integrals,records):regions[rec['region']]=regions.get(rec['region'],0)+float(val)
    return {k:v/total for k,v in regions.items()},float(np.sqrt(total/w.sum()))
def energy_components(m,q):
    z={k:float(.5*q@K@q) for k,K in m.components.items()}
    for i,k in enumerate(m.TIDX):
        t=max(0,q[k])/m.barrier_w;z['slit%d_enrichment'%(i+1)]=float(m.barrier_b*m.root_k[i]*m.barrier_w**2*t**4*np.exp(-t))
    assert abs(sum(z.values())-m.energy(q)[0])<1e-12
    return z

events=[];energyrows=[];moderows=[];fieldrows=[];snapshotrows=[];verification=[]
for case in ['RR_T8_B8','RL_T8_B6','RL_T8_B8','RR_T2_B4']:
    m=Model(case);archive=json.loads((OUT/(case+'_events_archived.json')).read_text())
    for ie,cert in enumerate(archive['certificates']):
        if cert['event'].startswith('contact'):continue
        y,ch,U=m.state(cert['before']);q=y[:m.N];qa=np.fromstring(cert['after']['q'],sep=';')[:m.N]
        c,J,Hc,*_=m.geometry(q,U);HL=m.energy(q)[2]+np.einsum('i,ijk->jk',y[m.N:m.N+2],Hc)
        Cr=np.vstack([J,m.active(cert['release_chart'])]);Z=null_space(Cr);Kp=Z.T@HL@Z;ev,V=eigh(Kp);oldmode=Z@V[:,0]
        positions,D,w,records=m.fields(q)
        G=np.einsum('p,pki,pkj->ij',w,D,D)/w.sum();Gp=Z.T@G@Z
        metric_eigs=eigh(Gp,eigvals_only=True)
        assert metric_eigs[0]>1e-8,(case,cert['event'],metric_eigs)
        physicalvals,physicalvecs=eigh(Kp,Gp);mode=Z@physicalvecs[:,0]
        released=[i for i,c in enumerate(ch) if c=='C' and cert['release_chart'][i]=='O']
        if released and mode[m.TIDX[released[0]]]<0:mode=-mode
        elif not released and m.observables(q)[1][0]@mode<0:mode=-mode
        field=np.einsum('pki,i->pk',D,mode);parts,rms=participation(field,w,records)
        oldfield=np.einsum('pki,i->pk',D,oldmode);oldparts,oldrms=participation(oldfield,w,records)
        co=np.vstack([J,m.active(ch)]);Zo=null_space(co);old_ev=eigh(Zo.T@HL@Zo,eigvals_only=True)[0]
        Za=null_space(np.vstack([J,m.active(ch),m.eye[m.TIDX]]));frozen_theta=eigh(Za.T@HL@Za,eigvals_only=True)[0]
        x,obsJ=m.observables(q);xa,_=m.observables(qa)
        pa,_,_,_=m.fields(qa);jparts,jrms=participation(pa-positions,w,records)
        before=energy_components(m,q);after=energy_components(m,qa)
        id=case+'__'+str(ie)+'__'+cert['event']
        checks={'energy_before_error':m.energy(q)[0]-cert['before']['energy'],'energy_after_error':m.energy(qa)[0]-cert['after']['energy'],'released_eigen_error':float(ev[0]-cert['released_eigen']),'stationarity_inf':float(np.max(np.abs(m.residual(y,ch,U)))),'closure_inf':float(np.max(np.abs(c)))}
        verification.append(dict(id=id,**checks));assert max(abs(v) for v in checks.values())<2e-8,(id,checks)
        mu=[];count=0
        for i,c in enumerate(ch):
            if c=='C':mu.append({'site':i+1,'mu_compressive':float(-y[m.N+2+count])});count+=1
        row=dict(id=id,case=case,event=cert['event'],U_mm=U,source_chart=ch,release_chart=cert['release_chart'],landing_chart=cert['after']['chart'],active_eigen=float(old_ev),released_eigen=float(ev[0]),physical_metric_eigen=float(physicalvals[0]),material_H_min=float(eigh(m.energy(q)[2],eigvals_only=True)[0]),theta_frozen_eigen=float(frozen_theta),landing_eigen=cert['landing_eigen'],energy_before=m.energy(q)[0],energy_after=m.energy(qa)[0],energy_drop=m.energy(q)[0]-m.energy(qa)[0],force_drop_fraction=cert['force_drop_fraction'],delta_x1_mm=float(xa[0]-x[0]),delta_x2_mm=float(xa[1]-x[1]),x1_before=float(x[0]),x1_after=float(xa[0]),x2_before=float(x[1]),x2_after=float(xa[1]),physical_mode_RMS_mm=rms,landing_field_RMS_mm=jrms,physical_metric_min_eigen=float(metric_eigs[0]),physical_metric_condition=float(metric_eigs[-1]/metric_eigs[0]),physical_mode_opening_derivatives=mode[m.TIDX],physical_mode_mouth_derivatives_mm=obsJ@mode,release_contact_feasible=bool(all(mode[m.TIDX[i]]>=-1e-10 for i in released)),closed_contact_multipliers=mu,mode_participation=parts,archived_coordinate_mode_participation=oldparts,landing_participation=jparts,released_negative_eigen_count=int(np.sum(ev<-1e-9)),critical_point=cert.get('critical_point'))
        events.append(row)
        for comp in before:energyrows.append(dict(id=id,case=case,event=cert['event'],U_mm=U,component=comp,before=before[comp],after=after[comp],delta_after_minus_before=after[comp]-before[comp]))
        material_components=dict(m.components)
        for i,k in enumerate(m.TIDX):
            eh=np.zeros_like(m.K);t=max(0,q[k])/m.barrier_w;eh[k,k]=m.barrier_b*m.root_k[i]*t*t*(12-8*t+t*t)*np.exp(-t);material_components['slit%d_enrichment'%(i+1)]=eh
        material_components['geometric_closure']=np.einsum('i,ijk->jk',y[m.N:m.N+2],Hc)
        for comp,H in material_components.items():moderows.append(dict(id=id,case=case,event=cert['event'],U_mm=U,component=comp,physical_metric_rayleigh=float(mode@H@mode),archived_coordinate_rayleigh=float(oldmode@H@oldmode)))
        pos,Dp,wp,recs=m.fields(q,npts=41,plot=True);posa,_,_,_=m.fields(qa,npts=41,plot=True);fp=np.einsum('pki,i->pk',Dp,mode)
        for r,xy,v,z in zip(recs,pos,fp,posa):fieldrows.append(dict(id=id,case=case,event=cert['event'],U_mm=U,element=r['element'],region=r['region'],xi=r['xi'],x_mm=float(xy[0]),y_mm=float(xy[1]),mode_dx_mm=float(v[0]),mode_dy_mm=float(v[1]),landing_x_mm=float(z[0]),landing_y_mm=float(z[1])))
        for role,qrole in [('before',q),('after',qa)]:
            n=m.geometry(qrole,U)[3]
            for name,xy in n.items():snapshotrows.append(dict(id=id,case=case,event=cert['event'],U_mm=U,role=role,node=name,x_mm=float(xy[0]*m.S),y_mm=float(xy[1]*m.S)))
        print(id,'U',U,'released',ev[0],'P',parts,'energy drop',row['energy_drop'],flush=True)

static=[];staticstates=[];m=Model('RL_T8_B6')
with (OUT/'RL_T8_B6_path_archived.csv').open() as f:path=list(csv.DictReader(f))
seed=min(path,key=lambda r:abs(float(r['U'])-10.6));y,ch,U=m.state(seed,True)
for U in np.linspace(10.4,11.,61):
    rr=root(lambda z:m.residual(z,ch,U),y,jac=lambda z:m.jacobian(z,ch,U),tol=1e-11);y=rr.x;q=y[:m.N]
    err=float(np.max(np.abs(m.residual(y,ch,U))));assert err<1e-10
    J=m.jacobian(y,ch,U);rhs=np.zeros(len(y));rhs[m.N+1]=-1/m.S;dy=np.linalg.solve(J,rhs)
    x,xq=m.observables(q);slope=xq@dy[:m.N]
    fd=[]
    for h in [1e-3,1e-4,1e-5]:
        pairs=[]
        for sign in [-1,1]:
            ur=U+sign*h;yr=root(lambda z:m.residual(z,ch,ur),y+sign*h*dy,jac=lambda z:m.jacobian(z,ch,ur),tol=1e-11).x
            assert np.max(abs(m.residual(yr,ch,ur)))<1e-10
            pairs.append(m.observables(yr[:m.N])[0])
        fd.append((pairs[1]-pairs[0])/(2*h))
    Z=null_space(J[m.N:,:m.N]);mineig=eigh(Z.T@J[:m.N,:m.N]@Z,eigvals_only=True)[0]
    rec=dict(U_mm=float(U),chart=ch,x1_mm=float(x[0]),x2_mm=float(x[1]),dx1_dU=float(slope[0]),dx2_dU=float(slope[1]),lambda_min=float(mineig),reaction=float(y[m.N+1]/m.S),energy=float(m.energy(q)[0]),KKT_residual_inf=err,derivative_FD_h1e3_maxerror=float(max(abs(slope-fd[0]))),derivative_FD_h1e4_maxerror=float(max(abs(slope-fd[1]))),derivative_FD_h1e5_maxerror=float(max(abs(slope-fd[2]))))
    rec.update(dx1_dU_FD_h1e4=float(fd[1][0]),dx2_dU_FD_h1e4=float(fd[1][1]))
    _,_,_,nodepos,nodeJ=m.geometry(q,U)
    for site in [1,2]:
        rootJ=(nodeJ['S%dm'%site][0]+nodeJ['S%dp'%site][0])*m.S/2
        root_slope=float(rootJ@dy[:m.N]);rec['dx%d_root_translation_dU'%site]=root_slope
        rec['dx%d_lip_rotation_dU'%site]=float(slope[site-1]-root_slope)
    static.append(rec);staticstates.append(dict(**rec,q=q.tolist(),dy_dU=dy.tolist()))

dump('event_mechanics.json',events);dump('verification.json',verification);dump('static_return_states.json',staticstates)
csvout('event_summary.csv',[{k:v for k,v in r.items() if not isinstance(v,(dict,list,np.ndarray))} for r in events])
csvout('event_energy_components.csv',energyrows);csvout('event_mode_curvature_components.csv',moderows)
csvout('event_mode_fields.csv',fieldrows);csvout('event_node_snapshots.csv',snapshotrows);csvout('static_return_verified.csv',static)
print('Static maximum finite-difference error h=1e-4:',max(r['derivative_FD_h1e4_maxerror'] for r in static))
