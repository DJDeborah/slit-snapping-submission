"""Same-INP N3 carrier width/position model; immutable local potential law.

Carrier geometry and physical section width change together. CAD head centers
must come from the exact physical geometry morph rather than TIP translation.
"""
from pathlib import Path
import os,sys,json,hashlib,copy
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'Single_Slit_Configuration_Search_20261009/reduced'))
import matched_single_design as ms
import numpy as np

def clean_sha(z):return hashlib.sha256(json.dumps(ms.sr.adapter.nm.clean(z),sort_keys=True,separators=(',',':')).encode()).hexdigest()
def section_width_from_boundary(g,y):
    nodes={int(k):np.asarray(v,float) for k,v in g['boundary_node_xy_mm'].items()};xs=[]
    for a,b in g['boundary_edges_node_labels']:
        p,q=nodes[a],nodes[b]
        if abs(p[1]-q[1])<1e-10:
            if abs(y-p[1])<1e-8:xs.extend([p[0],q[0]])
        elif min(p[1],q[1])-1e-9<=y<=max(p[1],q[1])+1e-9:
            u=(y-p[1])/(q[1]-p[1]);xs.append(float(p[0]+u*(q[0]-p[0])))
    if len(xs)<2:raise ValueError(('No registered external boundary section',y))
    return float(max(xs)-min(xs))

def build_model(target,inp,boundary_json,head_centers_native_mm,carrier_width_native_mm,ports='CAD',section_quadrature=32):
    inp=Path(inp);g,*_=ms.geometry_from_inp(target,inp);n=3
    heads=np.asarray(head_centers_native_mm,float)
    assert heads.shape==(3,2),heads.shape
    for i in range(n):g['slits'][i]['source_CAD_slit']['head_center_mm']=heads[i].copy()
    # The initial carrier is tilted. A vertical-section x span exceeds the
    # normal section thickness. Check away from the S2 position-warp support.
    actual_widths=[];width_diagnostics={}
    for y in [20.,80.]:
        wx=section_width_from_boundary(g,y)
        sx=(ms.sr.adapter.nm.envelope_at(g,y+.05)-ms.sr.adapter.nm.envelope_at(g,y-.05))/.1
        wn=wx/np.sqrt(1+sx*sx);actual_widths.append(float(wn))
        width_diagnostics[str(y)]=dict(x_span_native_mm=wx,centerline_dx_dy=float(sx),normal_thickness_native_mm=float(wn))
    h=float(carrier_width_native_mm)
    assert h>0
    assert all(np.isfinite(v) and v>0 for v in actual_widths),(h,actual_widths)
    ends=ms.endblocks_from_json(boundary_json);job=ms.BASEJOBS[target]
    zz={'cases':{job:{'job':job,'ends':{e:{'exact_cut':v} for e,v in ends.items()}}}}
    nm=ms.sr.adapter.nm;oldread=nm.readj;oldgeometry=nm.geometry
    def read(p):return zz if Path(p).name=='BOUNDARY_STIFFNESS.json' else oldread(p)
    nm.readj=read;nm.geometry=lambda unused:g
    try:m=nm.NSlitBeam(job,pr=2,rule='ordinal',coupling='signed',enriched=False,ports=ports,boundary='condensed')
    finally:nm.readj=oldread;nm.geometry=oldgeometry
    m.params['b']=0.;K_before=m.K.copy();Ksection_delta=np.zeros_like(m.K)
    # Exact separation of the baseline rectangular carrier contribution. Local
    # slit opening/joint/coupling and initial end matrices remain unchanged.
    e0=8.;emod=float(m.params['emod']);section_integrals=[]
    gx,gw=np.polynomial.legendre.leggauss(section_quadrature);tt=(gx+1)/2;ww=gw/2
    for e,(a,b) in enumerate(m.elastic):
        Lm=float(np.linalg.norm(m.ref[b]-m.ref[a])*m.scale_length_mm)
        pa=m.ref[a]*m.scale_length_mm;pb=m.ref[b]*m.scale_length_mm
        ys=pa[1]+tt*(pb[1]-pa[1]);hs=[]
        for y in ys:
            wx=section_width_from_boundary(g,float(y))
            sx=(nm.envelope_at(g,float(y)+.005)-nm.envelope_at(g,float(y)-.005))/.01
            hs.append(wx/np.sqrt(1+sx*sx))
        hs=np.asarray(hs)
        # Extra source-control cases retain the inherited uniform rectangular
        # h=8 beam section exactly, including its idealization of the corner
        # around S3. New physical grids all have h>=10 and are integrated.
        if h==e0:hs[:]=e0
        assert np.min(hs)>0
        Ksection_delta[e,e]+=emod*Lm*float(ww@(hs-e0))
        beta=np.zeros(m.N);beta[m.BIDX[e]]=1.
        da=np.zeros(m.N);db=np.zeros(m.N)
        if a in m.DIDX:da[m.DIDX[a]]=1.
        if b in m.DIDX:db[m.DIDX[b]]=1.
        D=np.vstack([da-beta,db-beta])
        curv=np.c_[-4+6*tt,-2+6*tt]
        kb=emod/(12*Lm)*np.einsum('i,ij,ik->jk',ww*(hs**3-e0**3),curv,curv)
        Ksection_delta+=D.T@kb@D
        section_integrals.append(dict(element=e,nodes=[a,b],length_native_mm=Lm,
            minimum_normal_section_width_native_mm=float(hs.min()),maximum_normal_section_width_native_mm=float(hs.max()),
            axial_mean_section_width_native_mm=float(ww@hs),bending_delta_2x2=kb.tolist(),
            quadrature_points=section_quadrature,normal_width_at_quadrature_native_mm=hs.tolist()))
    m.K=K_before+Ksection_delta
    assert np.max(abs(m.K-m.K.T))<1e-10
    mineig=float(np.linalg.eigvalsh(m.K)[0]);assert mineig>0,mineig
    m.params['carrier_width_native_mm']=h
    registration=dict(source_inp=str(inp.resolve()),source_inp_sha256=ms.sha(inp),physical_scale=.8,
        actual_boundary_width_checks_native_mm=width_diagnostics,
        nominal_minus_measured_width_max_abs_native_mm=float(max(abs(v-h) for v in actual_widths)),
        nominal_width_definition='Transverse-x affine design thickness about source CAD midline; actual local normal thickness is measured from morphed external envelope and integrated, and can differ under changed centerline slope.',
        carrier_section_width_native_mm=h,carrier_section_width_physical_mm=.8*h,
        installed_architecture=m.arch,ports=ports,CAD_head_centers_native_mm=heads.tolist(),
        actual_mouths_native_mm=m.mouths.tolist(),neutral_CAD_ports_native_mm=m.C.tolist(),
        actual_RS_lengths_native_mm=m.lengths_RS.tolist(),contact_angle_bounds_rad=m.lb.tolist(),
        physical_root_ports_native_mm=m.root_ports.tolist(),
        carrier_law='Geometry-integrated rectangular section: 32-point axial integral of actual normal h and Hermite-curvature bending integral of h^3 per elastic segment; original h=8 contribution subtracted and morphed one added; no new fit.',
        source_control_section='Outside-grid h=8 controls preserve the inherited uniform rectangular section exactly; section integration is enabled for every requested physical h=10/12.5/15 grid case.',
        section_integrals=section_integrals,
        local_law='Frozen inherited ordinal N2-to-N3 opening stiffness/joint stiffness/signed nearest-neighbour coupling; finite-gap contact reference recomputed from actual geometry.',
        local_law_parameters=dict(k=m.params['k'].tolist(),alpha=m.params['alpha'].tolist(),rho=float(m.params['rho']),b=0.),
        local_law_parameters_sha256=clean_sha(dict(k=m.params['k'],alpha=m.params['alpha'],rho=m.params['rho'],b=0.)),
        carrier_section_delta_matrix_sha256=clean_sha(Ksection_delta),complete_K_sha256=clean_sha(m.K),
        minimum_material_K_eigenvalue=mineig,
        limitation='Beam kinematics with geometry-integrated carrier section still approximates the finite morphed continuum; frozen local law under changed dimensions is a transfer hypothesis. No exact continuum internal condensation or dynamic-attractor proof.')
    return m,registration
