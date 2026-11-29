"""Full-field postprocessing of five registered stationary saddles.

No equilibrium continuation, geometry change, fitting or dynamic simulation.
Run with the project's numerical Python (E:/anaconda/python.exe).
"""
from pathlib import Path
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import sys, json, hashlib, shutil
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu, eigsh

ROOT=Path(__file__).resolve().parents[1]
WORK=Path(r'H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence')
OLD=WORK/'Geometry_Barrier_Revision_20261012'
sys.path.insert(0,str(OLD))
import source_geometry as sg
from continuum_energy_reference import derivatives5
sg.ROOT=ROOT/'Sources/Model'


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf8')


def mass_matrix(m):
    area=m.material.weight
    rows=[];cols=[];values=[]
    template=(np.ones((3,3))+np.eye(3))/12
    for cc,a in zip(m.C,area):
        for j in range(2):
            ix=2*cc+j
            rows.extend(np.repeat(ix,3));cols.extend(np.tile(ix,3));values.extend((a*template).ravel())
    return coo_matrix((values,(rows,cols)),shape=(m.ndof,m.ndof)).tocsr()


def inertia_lu(K):
    lu=splu(K.tocsc(),permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True})
    d=lu.U.diagonal();er=lu.U-diags(d)@lu.L.T
    residual=np.linalg.norm(er.data)/np.linalg.norm(lu.U.data)
    assert np.array_equal(lu.perm_r,lu.perm_c) and residual<1e-9
    return lu,dict(negative=int(sum(d<0)),positive=int(sum(d>0)),zero=int(sum(d==0)),LDL_residual=float(residual))


def elastic_split(m,u,d):
    mat=m.material
    F=(mat.BF@u[mat.dofs][...,None])[...,0].reshape(-1,2,2)+np.eye(2)
    D=(mat.BF@d[mat.dofs][...,None])[...,0].reshape(-1,2,2)
    det=np.linalg.det(F);ss=(F*F).sum(axis=(1,2));t=1/np.sqrt(det)
    for _ in range(40):
        fac=mat.c10*det**(-2/3)
        dt=fac*(-2/3*ss*t**(-5/3)+4/3*t**(1/3))+2*det/mat.d1*(det*t-1)
        dd=fac*(10/9*ss*t**(-8/3)+4/9*t**(-2/3))+2*det**2/mat.d1
        step=np.clip(dt/dd,-.8*t,.8*t);t-=step
        if max(abs(step))<1e-13:break
    p,h=derivatives5(np.column_stack([F.reshape(-1,4),t]),mat.c10,mat.d1)
    A=h[:,:4,:4]-h[:,:4,4,None]*h[:,None,4,:4]/h[:,4,4,None,None]
    S=np.linalg.solve(F,p[:,:4].reshape(-1,2,2))
    S=.5*(S+S.transpose(0,2,1))
    geom=np.einsum('piI,pIJ,piJ->p',D,S,D)
    whole=np.einsum('pi,pij,pj->p',D.reshape(-1,4),A,D.reshape(-1,4))
    elastic=whole-geom
    strain=.5*(np.einsum('pki,pkj->pij',F,D)+np.einsum('pki,pkj->pij',D,F))
    density=(strain*strain).sum(axis=(1,2))
    area=mat.weight;total_area=area.sum()
    ps=float((area@density)**2/(total_area*(area@(density*density))))
    return dict(elastic=float(area@elastic),prestress=float(area@geom),strain_participation=ps,
                min_elastic_density=float(elastic.min()),plane_stress_residual=float(max(abs(p[:,4])))),density


def characterize_field(m,M,d):
    # Six-point degree-four triangle quadrature integrates |d|^2 and |d|^4 exactly.
    bary=[];w=[]
    for a,b,weight in [(.445948490915965,.108103018168070,.223381589678011),
                       (.091576213509771,.816847572980459,.109951743655322)]:
        bary.extend([[a,a,b],[a,b,a],[b,a,a]]);w.extend([weight]*3)
    bary=np.array(bary);w=np.array(w)
    field=np.einsum('qa,eak->eqk',bary,d.reshape(-1,2)[m.C])
    Xq=np.einsum('qa,eak->eqk',bary,m.X[m.C])
    weights=m.material.weight[:,None]*w[None,:]
    square=(field*field).sum(axis=2);norm=float((weights*square).sum())
    assert np.isclose(norm,d@(M@d),rtol=1e-11)
    pa=float(norm**2/(m.material.weight.sum()*(weights*square**2).sum()))
    xi=m.X[:,1]/m.p['H'];base=xi**2*(1-xi)**2
    B=np.zeros((m.ndof,4))
    for k in range(4):
        co=np.zeros(k+1);co[k]=1
        B[0::2,k]=base*np.polynomial.legendre.legval(2*xi-1,co)
    scores=[];fit=None
    for count in (1,2,4):
        b=B[:,:count];g=b.T@(M@b);f=b.T@(M@d);coef=np.linalg.solve(g,f)
        scores.append(float(f@coef/norm));fit=b@coef
    hist,edges=np.histogram(Xq[:,:,1].ravel()/m.p['H'],bins=40,range=(0,1),weights=(weights*square).ravel()/norm)
    assert abs(hist.sum()-1)<1e-10
    return dict(area_participation=pa,transverse_fraction=float((weights*field[:,:,0]**2).sum()/norm),
                smooth_bending_projection=dict(zip(['1','2','4'],scores)),
                height_histogram=hist.tolist(),height_bin_centers=((edges[1:]+edges[:-1])/2).tolist()),fit


records=[];source_paths=[]
jobs=[(name,None,None) for name in ['N2_event1_S1','N2_event2_S2','N3_event1_S2','N4_event1_S3','N4_event2_S2']]
jobs += [(f'N4_control_h{h:g}_k{k:g}',h,k) for h,k in [(2.5,40),(1.75,40),(1.25,40),(.9,40),(1.25,20),(1.25,80)]]
for name,mesh_h,penalty in jobs:
    original_name=name if mesh_h is None else 'N4_event1_S3'
    folder=OLD/'Channels'/original_name;regpath=folder/'registration.json';reg=json.loads(regpath.read_text())
    if mesh_h is not None:reg['parameters'].update(mesh_h=mesh_h,penalty=penalty)
    p=reg['parameters'];n=reg['n'];dest=sg.ROOT/f'Geometry/N{n}';dest.mkdir(parents=True,exist_ok=True)
    shutil.copy2(OLD/f'Geometry/N{n}/registration.json',dest/'registration.json')
    state_path=folder/'root_2.npz' if mesh_h is None else WORK/f'Two_Slit_Energy_Story_20261013/StationaryChecks/h{mesh_h:g}_k{penalty:g}.npz'
    m=sg.SourceModel(p);z=np.load(state_path)
    assert np.array_equal(z['X'],m.X) and np.array_equal(z['C'],m.C)
    u=(z['U'] if mesh_h is None else z['U'][1]).ravel();a=m.evaluate(u);K=a['H'];M=mass_matrix(m)
    up=2*m.mouth[:,1]+1;lo=2*m.mouth[:,0]+1
    free=np.array([i for i in m.free if i not in up]);loc={int(v):i for i,v in enumerate(free)}
    P=coo_matrix((np.ones(len(free)+n),(np.r_[free,up],np.r_[np.arange(len(free)),[loc[int(i)] for i in lo]])),shape=(m.ndof,len(free))).tocsr()
    Kzz=(P.T@K@P).tocsc();lu,internal=inertia_lu(Kzz)
    cross=(P.T@K[:,up]).toarray();direct=K[up][:,up].toarray();relax=cross.T@lu.solve(cross)
    effective=.5*(direct-relax+(direct-relax).T);e,v=np.linalg.eigh(effective)
    Q=-(P@lu.solve(cross));Q[up,np.arange(n)]+=1
    vr=v[:,0];d=Q@vr
    if d[up[reg['target_slit']-1]]-d[lo[reg['target_slit']-1]]<0:d=-d;vr=-vr
    assert np.max(abs(d[up]-d[lo]-vr))<1e-11
    assert np.max(abs(P.T@(K@d)))<1e-10
    # Unique full negative direction in a mesh-consistent displacement metric.
    kf=K[m.free][:,m.free].tocsc();mf=M[m.free][:,m.free].tocsc()
    _,full_inertia=inertia_lu(kf)
    lam,vfull=eigsh(kf,M=mf,k=8,sigma=0,which='LM',tol=1e-10)
    negative=np.flatnonzero(lam<0)
    assert len(negative)==1 and full_inertia['negative']==1
    j=negative[0];mode=np.zeros(m.ndof);mode[m.free]=vfull[:,j]
    if mode@M@d<0:mode=-mode
    residual=np.linalg.norm(kf@mode[m.free]-lam[j]*(mf@mode[m.free]))/np.linalg.norm(kf@mode[m.free])
    modes={};arrays={}
    for label,dd in [('relaxed',d),('full',mode)]:
        dd=dd/np.sqrt(dd@(M@dd))
        f,fit=characterize_field(m,M,dd);split,strain_density=elastic_split(m,u,dd)
        contact=float(dd@(m.contact(u,True)['H']@dd));total=float(dd@(K@dd))
        assert np.isclose(split['elastic']+split['prestress']+contact,total,atol=1e-10,rtol=1e-7)
        gaps=dd[up]-dd[lo];weight=gaps*gaps/(gaps@gaps)
        f.update(split);f.update(contact=contact,total=total,opening_weights=weight.tolist(),
                              effective_openings=float(1/(weight@weight)),
                              prestress_over_elastic=split['prestress']/split['elastic'],
                              contact_over_elastic=contact/split['elastic'],
                              total_over_elastic=total/split['elastic'])
        modes[label]=f;arrays[label]=dd.reshape(-1,2);arrays[label+'_fit']=fit.reshape(-1,2)
        arrays[label+'_strain_density']=strain_density
    internal_lam=eigsh(Kzz,M=(P.T@M@P).tocsc(),k=1,sigma=0,which='LM',tol=1e-9,return_eigenvectors=False)[0]
    assert internal_lam>0 and internal['negative']==0
    test=mode/max(abs(mode));curv=float(test@(K@test));finite_difference=[]
    for eps in [p['W']*1e-5,p['W']*1e-6]:
        ap=m.evaluate(u+eps*test,False);am=m.evaluate(u-eps*test,False)
        fd=float(test@(ap['gradient']-am['gradient'])/(2*eps))
        finite_difference.append(dict(step_mm=eps,analytic=curv,finite_difference=fd,
            relative_error=abs(fd-curv)/abs(curv),
            active_samples=[am['active_contact_samples'],a['active_contact_samples'],ap['active_contact_samples']]))
    assert finite_difference[-1]['relative_error']<1e-3
    record=dict(channel=name,cohort='main' if mesh_h is None else 'robustness',n=n,geometry=p['sides'],H=p['H'],W=p['W'],strain=reg['strain'],
                penalty=p['penalty'],
                mesh_h=p['mesh_h'],nodes=len(m.X),elements=len(m.C),internal=internal,full_inertia=full_inertia,
                fixed_opening_lambda=float(internal_lam),full_negative_lambda=float(lam[j]),
                eigen_residual=float(residual),equilibrium_residual=float(max(abs(a['gradient'][m.free]))),
                relaxed_full_mass_overlap=float((d@(M@mode))**2/((d@(M@d))*(mode@(M@mode)))),
                modes=modes,directional_checks=finite_difference)
    records.append(record)
    np.savez_compressed(ROOT/'Data'/f'{name}_fields.npz',X=m.X,C=m.C,U=u.reshape(-1,2),mouth=m.mouth,**arrays)
    source_paths.extend([regpath,state_path,folder/'roots.json',OLD/f'Geometry/N{n}/registration.json'])
    dump(ROOT/'Data/full_field_characterization.json',dict(records=records,scope='Registered stationary saddles, not a count-controlled sweep.'))
    print(name, {label:{k:round(modes[label][k],5) for k in ['area_participation','strain_participation','effective_openings','prestress_over_elastic']} for label in modes},'overlap',record['relaxed_full_mass_overlap'],flush=True)

source_paths.extend([Path(sg.__file__),Path(sg.cg.__file__),Path(sys.modules['regular_continuum'].__file__),Path(sys.modules['continuum_energy_reference'].__file__)])
dump(ROOT/'Data/source_manifest.json',[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(set(source_paths))])
