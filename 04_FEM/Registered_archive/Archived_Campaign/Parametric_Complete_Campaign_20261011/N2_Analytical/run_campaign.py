"""40 registered N2 projection branches + two untouched source controls.

Retain incomplete paths, failures, unbracketed transitions and rigid-field
registration failures. Neither these data nor external FEM are fitting input.
"""
from pathlib import Path
import argparse,time,traceback,json
import registered_beam as b
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor,as_completed
HERE=b.HERE

def finite(e):
    fold=e['event']=='lambda' and (e.get('critical_point') or {}).get('confirmed',False) and abs(e['released_eigen'])<1e-7
    release=e['event'].startswith('release') and e['released_eigen']<-1e-9
    return bool((fold or release) and e['landing_eigen']>1e-8 and e['delta_q_norm']>1e-6 and e['energy_drop']>1e-10)

def metrics(d,cert):
    u=d.U.to_numpy();out={};op=[]
    for i in (1,2):
        a=d[f'A{i}'].to_numpy();val=None
        for k in np.flatnonzero((a[1:]>=.05)&(a[:-1]<.05))+1:
            end=np.searchsorted(u,u[k]+.15,side='right')
            if end<len(u) and np.all(a[k:end+1]>=.05-1e-8):
                val=float(u[k-1]+(u[k]-u[k-1])*(.05-a[k-1])/(a[k]-a[k-1]));break
        out[f'S{i}_opening_U_mm']=val
        if val is not None:op.append((val,f'S{i}'))
        out[f'S{i}_max_aperture_A']=float(a.max());out[f'S{i}_final_aperture_A']=float(a[-1])
        peak=np.maximum.accumulate(a)
        out[f'S{i}_max_aperture_reduction']=float(np.where(peak>=.05,peak-a,0.).max())
        x=d[f'x{i}'].to_numpy();out[f'S{i}_reference_return_mm']=float(np.maximum(0,np.maximum.accumulate(abs(x))-abs(x)).max())
        closed=np.array([ch[i-1]=='C' for ch in d.chart]);out[f'S{i}_recontact_count']=int(np.sum((~closed[:-1])&closed[1:]&(peak[:-1]>=.05)))
    out['opening_word']='→'.join(site for _,site in sorted(op)) or 'none'
    ee=[e for e in cert if finite(e)];out['finite_count']=len(ee)
    # A whole-structure fold is labelled F; release_i identifies a contact
    # trigger. Aperture activation across that event is a distinct operator.
    word=[];activ=[]
    for e in ee:
        word.append('S'+e['event'][-1] if e['event'].startswith('release') else 'F')
        aa=[f'S{i}' for i in (1,2) if e['before'][f'A{i}']<.05<=e['after'][f'A{i}']]
        activ.append('+'.join(aa) or 'none')
    out['finite_trigger_word']='→'.join(word) or 'none';out['finite_aperture_activation_word']='→'.join(activ) or 'none'
    out['first_finite_U_mm']=float(ee[0]['U_event_mm']) if ee else None
    out['first_finite_nominal_core_strain']=out['first_finite_U_mm']/110 if ee else None
    out['first_finite_grip_strain']=out['first_finite_U_mm']/120 if ee else None
    out['max_event_force_loss_fraction']=max([0.]+[float(e.get('force_drop_fraction',0)) for e in ee])
    out['max_event_state_jump_norm']=max([float(e['delta_q_norm']) for e in ee],default=0.)
    f=d.reaction_model.to_numpy();du=np.diff(u);df=np.diff(f);same=d.chart.to_numpy()[1:]==d.chart.to_numpy()[:-1]
    role=d.sample_role.to_numpy();regular=(du>1e-10)&same&(role[1:]=='regular')&~np.isin(role[:-1],['event_before','unbracketed_transition'])
    slopes=df[regular]/du[regular];out['regular_min_stiffness_model_per_mm']=float(slopes.min()) if len(slopes) else None
    peak=float(max(abs(f)));out['regular_min_normalized_stiffness_Lcore']=float(slopes.min()*110/peak) if len(slopes) and peak else None
    out['regular_negative_stiffness_U_span_mm']=float(du[regular&(df<-1e-10)].sum())
    out['regular_negative_stiffness_present']=bool(np.any(regular&(df<-1e-10)))
    out['max_kkt']=float(d.kkt.max());out['all_admissible']=bool(d.admissible.all());out['Umax_mm']=float(u.max());out['force_own_peak_model']=peak
    return out

def shapes(m,d):
    selected={0,len(d)-1}
    selected.update(np.flatnonzero(d.sample_role.isin(['event_before','event_after']).to_numpy()).tolist())
    for u in np.arange(1,25):selected.add(int(np.argmin(abs(d.U.to_numpy()-u))))
    states=[]
    for j in sorted(selected):
        row=d.iloc[j];q=np.array([float(x) for x in row.q.split(';')]);n=m.nodes(q)
        carrier=[]
        if hasattr(m,'segments'):
            for s in m.segments:
                aa=s['angle0_rad']+s['basis']@q
                dx=s['dlen_mm'][:,None]*(1+q[s['element']])*np.c_[np.cos(aa),np.sin(aa)]
                p=np.vstack([n[s['start']]*b.S,n[s['start']]*b.S+np.cumsum(dx,axis=0)])
                carrier.append(dict(start=s['start'],end=s['end'],points_mm=p,endpoint_error_mm=float(abs(p[-1]-n[s['end']]*b.S).max())))
        else:
            for e,(a,z,kind) in enumerate(m.elastic):
                if kind.startswith('neck'):continue
                ii=np.flatnonzero(m.aggregate[m.elastic_term[e]]);aa=m.aP[ii]+m.aC[ii]@q
                dx=(m.aL[ii]*b.S*(1+q[e]))[:,None]*np.c_[np.cos(aa),np.sin(aa)]
                p=np.vstack([n[a]*b.S,n[a]*b.S+np.cumsum(dx,axis=0)])
                carrier.append(dict(start=a,end=z,points_mm=p,endpoint_error_mm=float(abs(p[-1]-n[z]*b.S).max())))
        states.append(dict(index=j,U_mm=float(row.U),sample_role=row.sample_role,chart=row.chart,A1=float(row.A1),A2=float(row.A2),
            force_model=float(row.reaction_model),nodes_mm={k:v*b.S for k,v in n.items()},carriers=carrier))
    return dict(states=states,selection='Every bracketed pre/post state plus nearest regular states at integer U (mm), initial and final. Complete q trajectory is in branch.csv.',
        graphical_sampling='Cumulative exact carrier Gauss increments; endpoint equals the actual model node. Quadrature points are integration samples, not uniform material point locations.')

def make_control(family):
    old,spec,g=b.legacy.make(family,0.,10.,2)
    m=b.RegisteredBeam(copy_g:=dict(old.g),spec['params'],b=spec['b'],w=spec['w'],pr=2,quad=6)
    m.scale_length_mm=b.S;m.nslit=2
    errors={key:float(abs(getattr(m,key)-getattr(old,key)).max()) for key in ('K','aL','aP','aC','aE','tL','tp','tC','tE')}
    errors['initial_nodes_max_error_mm']=max(float(abs(m.initial[k]-old.initial[k]).max()*b.S) for k in m.initial)
    assert max(errors.values())<1e-12
    source=b.SOURCE.parent/'Section6_Literature_Revision_2026-09-22/boundary'
    csv=source/f'data/paths/{family}_T10_B10.csv'
    oldd=pd.read_csv(csv)
    # Independently replay every archived state against the reproduced law.
    maxE=maxC=0.
    for _,row in oldd.iterrows():
        q=np.array([float(x) for x in row.q.split(';')])
        maxE=max(maxE,abs(m.energy_egh(q)[0]-float(row.energy)))
        maxC=max(maxC,float(abs(m.closure(q,float(row.U))).max()))
    m.registration_QA=dict(source_control=True,source_baseline_max_array_error=errors,archived_states=len(oldd),archived_energy_replay_max_error=maxE,
        archived_closure_replay_max_error=maxC,source_path=str(csv),source_sha256=b.sha(csv),frozen_parameters=spec,
        source_law='Original effective carrier section 8.5 mm, frozen eta and local law, physical carrier envelope 10 mm, source gap approximately0.30mm.',
        nominal_core_gauge_mm=110.,actual_grip_gauge_mm=120.,identical_continuum_field=False)
    reg=next(r for r in b.read(HERE.parent/'Geometry/GRID_MANIFEST.json')['source_controls'] if r['family']==f'N2_{family}')
    assert b.sha(reg['inp_path'])==reg['inp_sha256']==b.sha(reg['source_path'])
    reg.update(case_id=f'N2_{family}_SOURCE_CONTROL',group_membership=['outside_grid_source_control'],
        g0_physical_mm=.3,position_physical_mm=0.,archived_branch_path=str(csv),archived_branch_sha256=b.sha(csv))
    return m,reg

def run(arg):
    item,step,umax,deadline,quad=arg
    cid=item['case_id'] if isinstance(item,dict) else f'N2_{item}_SOURCE_CONTROL'
    sub=HERE/'Results'/cid/f'h{step:g}_q{quad}'
    sub.mkdir(parents=True,exist_ok=True)
    previous=sub/'result.json'
    if previous.exists():
        prior=HERE/'Previous_Attempts'/(cid+f'_h{step:g}_q{quad}_'+b.sha(previous)[:12]+'.json')
        prior.parent.mkdir(parents=True,exist_ok=True)
        if not prior.exists():prior.write_bytes(previous.read_bytes())
    started=time.time();z=dict(case_id=cid,step_mm=step,U_target_mm=umax,quadrature=quad,fit_parameters_added=0)
    z['implementation_sha256']={str(p.name):b.sha(p) for p in (HERE/'registered_beam.py',HERE/'run_campaign.py')}
    try:
        m,r=make_control(item) if isinstance(item,str) else b.make(item,quad)
        z.update(registration=r,model_registration_QA=m.registration_QA)
        z['derivative_QA']=b.qa(m)
        m.evaluation_deadline=time.time()+deadline
        d,cert,audit=b.run_adaptive(m,step=step,umax=umax)
        d.to_csv(sub/'branch.csv',index=False)
        b.dump(sub/'shape_sequence.json',shapes(m,d))
        z.update(status='complete' if d.U.max()>umax-1e-7 else 'partial',metrics=metrics(d,cert),certificates=cert,audit=audit,
            branch_path=str(sub/'branch.csv'),shape_path=str(sub/'shape_sequence.json'))
        z['strict_field_status']='source_control' if isinstance(item,str) else ('registered' if m.registration_QA['strict_material_map_registration_pass'] else 'rigid_section_field_registration_failure_retained')
        z['branch_qualification']='Bounded local metastable path. Unbracketed transitions, incomplete paths and rod projection are retained; no claim of branch completeness or continuum bifurcation equivalence.'
    except Exception as ex:
        z.update(status='failed',error=repr(ex),traceback=traceback.format_exc())
    z['seconds']=time.time()-started;b.dump(sub/'result.json',z)
    print(cid,z['status'],round(z['seconds'],2),z.get('metrics',{}).get('opening_word'),z.get('error',''),flush=True)
    return {k:v for k,v in z.items() if k not in ('certificates','audit','derivative_QA')}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--single');ap.add_argument('--workers',type=int,default=2)
    ap.add_argument('--step',type=float,default=.2);ap.add_argument('--umax',type=float,default=24.2);ap.add_argument('--deadline',type=float,default=300)
    ap.add_argument('--quad',type=int,default=16);ap.add_argument('--controls',action='store_true');a=ap.parse_args()
    regs=b.read(HERE.parent/'Geometry/GRID_MANIFEST.json')['cases'];items=[r for r in regs if r['family'] in ('N2_RR','N2_RL')]
    if a.controls:items=['RR','RL']
    if a.single:items=[r for r in items if (r if isinstance(r,str) else r['case_id'])==a.single]
    args=[(r,a.step,a.umax,a.deadline,a.quad) for r in items]
    if a.workers==1:results=[run(r) for r in args]
    else:
        # Legacy modules prepend copied wheels for their original interpreter.
        # Windows spawn inherits sys.path, so exclude those copied binary wheels
        # from the fresh child rather than importing an incompatible NumPy ABI.
        b.sys.path[:]=[p for p in b.sys.path if not Path(p).name=='deps']
        with ProcessPoolExecutor(max_workers=a.workers) as pool:results=[f.result() for f in as_completed([pool.submit(run,r) for r in args])]
    b.dump(HERE/(f'CAMPAIGN_h{a.step:g}_q{a.quad}_'+('CONTROLS' if a.controls else 'GRID')+'.json'),results)

if __name__=='__main__':main()
