"""Frozen N2 fixture beam on registered physical width/gap/position inputs.

The carrier is the inherited finite-rotation PR rod, with a mapped intrinsic
reference and integrated varying section.  Its rigid slit-section projection
is quantified; the spatial gap morph is NOT represented as a continuum field.
No parameter is fitted and no archived source file is changed.
"""
from pathlib import Path
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import sys,json,copy,time,hashlib
sys.dont_write_bytecode=True
import numpy as np
import scipy.optimize,scipy.linalg,pandas,matplotlib,matplotlib.pyplot
from scipy.interpolate import PPoly
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
SOURCE=Path('F:/codex/2026-09-14/create-an-image-of/outputs/Boundary_Sequence_2026-09-22')
sys.path.insert(0,str(SOURCE/'code'))
import run_mapped as legacy
from external_geometry_model import ExternalGeometryRootBeam,model_geometry_qa,S
from adaptive_active_path import run_adaptive

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(v):
    if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(tuple,list,np.ndarray)):return [clean(x) for x in v]
    if isinstance(v,np.generic):return clean(v.item())
    if isinstance(v,float) and not np.isfinite(v):return None
    return v
def dump(p,v):
    Path(p).parent.mkdir(parents=True,exist_ok=True)
    Path(p).write_text(json.dumps(clean(v),indent=2,allow_nan=False),encoding='utf8')
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

class MaterialMap:
    def __init__(self,r):
        self.r=r;w=r['width_map'];self.w=w
        self.c=PPoly(np.array(w['neutral_centerline_PCHIP_coefficients']),np.array(w['neutral_centerline_PCHIP_breaks_native']),extrapolate=True)
        self.ratio=r['W_native_mm']/w['Wsource_native_mm']
        self.breaks=list(self.c.x)+[w['a_native_mm'],w['a_native_mm']+w['t_native_mm'],w['b_native_mm']-w['t_native_mm'],w['b_native_mm']]
        pp=r['position_map'];self.pknots=[pp['fixed_span_endpoints_native_mm'][0]]
        self.dis=[0.]
        for i,yc in enumerate(pp['source_slit_centers_native_mm'],1):
            self.pknots += [yc-2,yc+2]
            self.dis += [r['position_physical_mm']/r['physical_scale'] if i==pp['translated_slit'] else 0.]*2
        self.pknots += [pp['fixed_span_endpoints_native_mm'][1]];self.dis += [0.]
        self.breaks += self.pknots
        for s in r['gap_map']['source_slits']:
            yc=s['yc_native_mm'];g=s['g_source_native_mm']
            self.breaks += [yc-g/2,yc+g/2,yc-1,yc+1,yc-6,yc+6]
        self.breaks=np.unique(self.breaks)
    def __call__(self,points,position=True):
        p=np.asarray(points,float).reshape(-1,2).copy();x,y=p.T.copy();w=self.w
        taper=smooth((y-w['a_native_mm'])/w['t_native_mm'])*smooth((w['b_native_mm']-y)/w['t_native_mm'])
        p[:,0]+=(self.ratio-1)*(x-self.c(y))*taper
        for s in self.r['gap_map']['source_slits']:
            yc=s['yc_native_mm'];gs=s['g_source_native_mm'];xt=s['tip_x_native_mm'];xm=s['mouth_x_native_mm']
            z=y-yc;wx=smooth(((x-xt)/(xm-xt)-.12)/.68);wy=1-smooth((abs(z)-1)/5)
            p[:,1]+=.5*(self.r['g0_native_mm']-gs)*np.clip(z/(gs/2),-1,1)*wx*wy
        if not position:return p
        yy=p[:,1].copy();delta=np.zeros(len(p))
        for a,b,da,db in zip(self.pknots[:-1],self.pknots[1:],self.dis[:-1],self.dis[1:]):
            ix=(yy>=a)&(yy<=b);delta[ix]=da+(db-da)*smooth((yy[ix]-a)/(b-a))
        p[:,1]+=delta
        return p
    def jac(self,points):
        p=np.asarray(points,float).reshape(-1,2);h=1e-5
        return np.stack([(self(p+np.eye(2)[j]*h)-self(p-np.eye(2)[j]*h))/(2*h) for j in range(2)],axis=2)

class RegisteredBeam(ExternalGeometryRootBeam):
    def solve_chart(self,q,ch,U):
        if time.time()>getattr(self,'evaluation_deadline',float('inf')):raise TimeoutError('N2 frozen forward evaluation exceeded deadline')
        return super().solve_chart(q,ch,U)
    def record(self,r,U):
        z=super().record(r,U);z['strain_nominal_core_gauge']=float(U/110.)
        z['strain_grip']=float(U/120.)
        q=r[0][:self.N];n=self.nodes(q)
        z['rho_bottom_model']=float(q[self.DIDX['P1']]);z['rho_top_model']=float(q[self.DIDX['P3']])
        for i in (1,2):
            a,b=f'R{2*i-1}',f'R{2*i}'
            gap=float(np.linalg.norm(n[b]-n[a])*S);gap0=float(np.linalg.norm(self.initial[b]-self.initial[a])*S)
            z[f'S{i}_Euclidean_gap_mm']=gap;z[f'S{i}_Euclidean_gap_increment_mm']=gap-gap0
            z[f'S{i}_mouth_vertical_gap_mm']=float((n[b]-n[a])[1]*S)
        return z

def make(case,quad=16):
    r=read(case) if isinstance(case,(str,Path)) else copy.deepcopy(case)
    family=r['family'].split('_')[-1]
    old,spec,_=legacy.make(family,0.,10.,2)
    native=Path(r['inp_path']);assert sha(native)==r['inp_sha256']
    g=read(native.parent/'geometry.json')
    # The physical fixture coordinates remain byte-identical. Canonical port
    # averaging roundoff is retained in QA and removed from the reduced closure.
    gd=copy.deepcopy(g)
    portdelta={key:(np.array(g[key])-np.array(old.g[key])).tolist() for key in ('grips','ends')}
    assert np.max(abs(np.array(portdelta['ends'])))<2e-6
    assert r['QA']['fixture_node_max_change_native_mm']==0
    gd['grips']=old.g['grips'];gd['ends']=old.g['ends']
    gd['energy_modulus_normalized']=old.emod
    gd['carrier_depth_mm']=old.carrier_depth_mm
    m=RegisteredBeam(gd,spec['params'],b=spec['b'],w=spec['w'],pr=2,quad=quad)
    mp=MaterialMap(r)
    # The inherited section definition requires C and mouth R at equal y.
    # Map the frozen material points and expose the difference from this
    # CAD-port projection instead of claiming an identical continuum field.
    oldpts=np.array([old.ref[k]*S for k in ('C1','C2','C3','C4')])
    mapped=mp(oldpts);projected=np.array([m.ref[k]*S for k in ('C1','C2','C3','C4')])
    delta=projected-mapped
    for k in old.ref:
        if k.startswith('M'):m.ref[k]=mp([old.ref[k]*S])[0]/S
    # Rebuild each elastic term after moving the interior reference points.
    for e,ti in m.elastic_term.items():
        a,b,kind=m.elastic[e];v=m.ref[b]-m.ref[a]
        sign,L,phi,c,ei,name=m.terms[ti]
        m.terms[ti]=(sign,float(np.linalg.norm(v)),float(np.arctan2(v[1],v[0])),c,ei,name)
    m.tL=np.array([sign*L for sign,L,*_ in m.terms]);m.tp=np.array([t[2] for t in m.terms])
    gx,gw=np.polynomial.legendre.leggauss(quad)
    allL=[];allP=[];allC=[];allE=[];owners=[];newK=old.K.copy();segments=[]
    for e,(a,b,kind) in enumerate(m.elastic):
        if kind.startswith('neck'):continue
        p0=old.ref[a]*S;p1=old.ref[b]*S;vec=p1-p0;L0=np.linalg.norm(vec);t0=vec/L0
        ends=mp([p0,p1]);cor=np.array([m.ref[a]*S,m.ref[b]*S])-ends
        def curve(t):
            t=np.asarray(t);base=p0+t[:,None]*vec
            return mp(base)+(1-smooth(t))[:,None]*cor[0]+smooth(t)[:,None]*cor[1]
        def tangent(t):
            t=np.asarray(t);p=p0+t[:,None]*vec
            v=np.einsum('nij,j->ni',mp.jac(p),vec)
            ds=6*t*(1-t);return v+ds[:,None]*(cor[1]-cor[0])
        # Split at every material-map knot and transverse gap plateau knot.
        cuts=[0.,1.]
        if abs(vec[1])>1e-10:cuts += [float((y-p0[1])/vec[1]) for y in mp.breaks if 0<(y-p0[1])/vec[1]<1]
        if abs(vec[0])>1e-10:
            for slit in r['gap_map']['source_slits']:
                xt=slit['tip_x_native_mm'];xm=slit['mouth_x_native_mm']
                cuts += [float((xx-p0[0])/vec[0]) for xx in (xt+.12*(xm-xt),xt+.8*(xm-xt)) if 0<(xx-p0[0])/vec[0]<1]
        # The position map acts AFTER the spatial gap morph. Its actual knots
        # are therefore the roots of y_gap(t)=k, not the original y=k planes.
        if r['position_physical_mm']!=0:
            from scipy.optimize import brentq
            tt=np.linspace(0,1,65);yy=mp(p0+tt[:,None]*vec,position=False)[:,1]
            for knot in mp.pknots:
                for jj in np.flatnonzero((yy[:-1]-knot)*(yy[1:]-knot)<0):
                    cuts.append(float(brentq(lambda t:mp([p0+t*vec],position=False)[0,1]-knot,tt[jj],tt[jj+1],xtol=1e-14)))
        cuts=sorted(set(cuts));ts=[];ws=[]
        for aa,bb in zip(cuts[:-1],cuts[1:]):ts.extend(aa+(bb-aa)*(gx+1)/2);ws.extend((bb-aa)*gw/2)
        ts=np.array(ts);ws=np.array(ws);tan=tangent(ts);speed=np.linalg.norm(tan,axis=1);dlen=ws*speed;L=float(dlen.sum())
        # Material arclength coordinate computed using the same split quadrature.
        # Interior quadrature point arclength requires a prefix integral in its
        # own interval, not accumulated midpoint weights.
        prefix=0.;xis=[]
        for aa,bb in zip(cuts[:-1],cuts[1:]):
            points=aa+(bb-aa)*(gx+1)/2
            for tt in points:
                vv=aa+(tt-aa)*(gx+1)/2
                xis.append((prefix+float(((tt-aa)*gw/2*np.linalg.norm(tangent(vv),axis=1)).sum()))/L)
            vv=aa+(bb-aa)*(gx+1)/2;prefix+=float(((bb-aa)*gw/2*np.linalg.norm(tangent(vv),axis=1)).sum())
        xi=np.array(xis);cc=np.zeros((len(ts),m.N));dc=np.zeros_like(cc)
        cc[:,m.BIDX[e]]=6*xi*(1-xi);dc[:,m.BIDX[e]]=6*(1-2*xi)
        if a in m.DIDX:cc[:,m.DIDX[a]]=(1-xi)-3*xi*(1-xi);dc[:,m.DIDX[a]]=-4+6*xi
        if b in m.DIDX:cc[:,m.DIDX[b]]=xi-3*xi*(1-xi);dc[:,m.DIDX[b]]=-2+6*xi
        jac=mp.jac(p0+ts[:,None]*vec);jt=np.einsum('nij,j->ni',jac,t0)
        widths=old.carrier_depth_mm*np.linalg.det(jac)/np.linalg.norm(jt,axis=1)
        if min(widths)<=0:raise ValueError('Nonpositive mapped rod normal section')
        # Remove source constant-section contribution and replace by actual
        # mapped arclength / section integral. Local root and neck K unchanged.
        D=np.zeros((2,m.N));D[:,m.BIDX[e]]=-1
        if a in m.DIDX:D[0,m.DIDX[a]]=1
        if b in m.DIDX:D[1,m.DIDX[b]]=1
        newK[e,e]-=old.emod*old.carrier_depth_mm*L0
        newK-=D.T@(old.emod*old.carrier_depth_mm**3/(12*L0)*np.array([[4,2],[2,4]]))@D
        newK[e,e]+=old.emod*float((widths*dlen).sum())
        newK+=np.einsum('n,ni,nj->ij',old.emod*widths**3*dlen/(12*L**2),dc,dc)
        ti=m.elastic_term[e]
        allL.extend(dlen/S);allP.extend(np.arctan2(tan[:,1],tan[:,0]));allC.extend(cc)
        ee=np.zeros((len(ts),m.N));ee[:,e]=1.;allE.extend(ee);owners.extend([ti]*len(ts))
        samples=np.linspace(0,1,81);pt=curve(samples);endpoint_error=max(np.max(abs(pt[0]-m.ref[a]*S)),np.max(abs(pt[-1]-m.ref[b]*S)))
        segments.append(dict(element=e,start=a,end=b,kind=kind,t=ts,xi=xi,dlen_mm=dlen,angle0_rad=np.arctan2(tan[:,1],tan[:,0]),basis=cc,normal_section_effective_mm=widths,L_mm=L,
            reference_curve_mm=pt,reference_curve_parameter=samples,endpoint_projection_mm=cor,endpoint_error_mm=float(endpoint_error)))
    # Keep original neck and rigid slit/section terms exactly.
    for ti,(sign,L,phi,c,e,name) in enumerate(m.terms):
        if e is not None and not m.elastic[e][2].startswith('neck'):continue
        allL.append(sign*L);allP.append(phi);allC.append(c);ee=np.zeros(m.N)
        if e is not None:ee[e]=1.
        allE.append(ee);owners.append(ti)
    m.aL=np.array(allL);m.aP=np.array(allP);m.aC=np.array(allC);m.aE=np.array(allE)
    m.aggregate=np.zeros((len(m.terms),len(allL)));m.aggregate[owners,np.arange(len(allL))]=1.
    m.K=newK;m.cacheq=None;m.initial=m.nodes(np.zeros(m.N));m.segments=segments;m.scale_length_mm=S;m.nslit=2
    m.registration_QA=dict(case_id=r['case_id'],input_sha256=r['inp_sha256'],frozen_parameters=spec,
        exact_same_physical_input=True,identical_continuum_field=False,strict_material_port_map_max_error_mm=float(abs(delta).max()),
        strict_material_port_map_error_by_C_mm=delta,strict_material_map_registration_pass=bool(abs(delta).max()<2e-6),
        projection='Frozen eta sections projected to literal CAD neutral ports at each new mouth y; reference carrier material map corrected by cubic endpoint shifts. This is a quantified rod projection, not the whole 2D gap field.',
        carrier_section_rule='Inherited effective width 8.5/10 retained. Mapped normal effective width is 8.5 det(DF)/|DF t0|; axial/bending section energies integrated along mapped material arc.',
        carrier_effective_width_reduction=old.carrier_depth_mm/10.,energy_modulus_normalized=old.emod,
        original_law_parameters_unchanged=bool(np.array_equal(m.fit_params,old.fit_params)),opening_constants_max_change=float(abs(m.opening_constants-old.opening_constants).max()),
        neck_law='Original finite Euler necks, each width 10 mm and length 5 mm; grip positions/directors fixed. Not continuum-exact condensation.',
        fixed_port_metadata_delta_mm=portdelta,analytical_fixture_attachment_planes_mm=old.g['grips'],initial_closure_error=float(abs(m.closure(np.zeros(m.N),0)).max()),
        initial_mouth_error_mm=float(max(np.max(abs(m.initial[f'R{2*i+j+1}']*S-np.array(g['mouths'])[i,j])) for i in range(2) for j in range(2))),
        minimum_K_eigenvalue=float(np.linalg.eigvalsh(m.K)[0]),maximum_carrier_endpoint_error_mm=max(s['endpoint_error_mm'] for s in segments),
        quadrature=quad,pr=2,nominal_core_gauge_mm=110.,actual_grip_gauge_mm=120.)
    if m.registration_QA['initial_closure_error']>=1e-7:
        dump(HERE/'Construction_Failures'/(r['case_id']+f'_q{quad}.json'),m.registration_QA)
        raise ValueError('Reference closure quadrature error '+str(m.registration_QA['initial_closure_error']))
    assert m.registration_QA['initial_mouth_error_mm']<2e-6
    assert m.registration_QA['minimum_K_eigenvalue']>0
    return m,r

def qa(m):return model_geometry_qa(m,samples=2)

if __name__=='__main__':
    r=next(c for c in read(HERE.parent/'Geometry/GRID_MANIFEST.json')['cases'] if c['family']=='N2_RR')
    m,r=make(r);dump(HERE/'first_cell_registration_QA.json',dict(registration=m.registration_QA,derivatives=qa(m)))
    print(json.dumps(clean(m.registration_QA),indent=2))
