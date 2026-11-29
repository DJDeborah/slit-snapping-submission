"""Finite-width visualization of the archived 120-mm slit-beam ROM.

The stored q determines compatible centrelines, independent section directors,
and rigid lips. Carrier/neck ribbons retain their declared mechanical widths
(8.5/8 mm). They are a ROM section reconstruction, not an FE material-domain
solution or the nominal 10-mm external specimen contour. Port-adjacent ribbons
are clipped to the material side of their rigid lip supporting lines to avoid
painting over an opening; missing 2D junction material is not synthesized.

No solves or fitting. load_model reads the archived portable *_model.json.
"""
from pathlib import Path
import json
import numpy as np


class FrozenKinematics:
    """Read-only kinematics of portable_model.Model, without SciPy/solver code."""
    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        self.__dict__.update(data)
        self.ref = {k: np.asarray(v, float) for k,v in data['ref'].items()}
        self.initial = {k: np.asarray(v, float) for k,v in data['initial'].items()}
        for key in ['aL','aP','aC','aE','aggregate','BIDX','GIDX','TIDX']:
            setattr(self,key,np.asarray(data[key]))

    def geometry(self,q,U=0.):
        q=np.asarray(q,float)[:self.N]
        p=self.aP+self.aC@q
        vv=self.aL[:,None]*(1+self.aE@q)[:,None]*np.c_[np.cos(p),np.sin(p)]
        points=self.ref['B']+np.vstack([np.zeros(2),np.cumsum(self.aggregate@vv,axis=0)])
        closure=self.ref['B']-self.ref['T']+np.array([0.,U/self.S])+vv.sum(axis=0)
        return closure,None,None,dict(zip(self.names,points)),None

    def observables(self,q):
        nodes=self.geometry(q)[3]
        vals=[]
        for i in [1,2]:
            a,b='R'+str(2*i-1),'R'+str(2*i)
            vals.append((nodes[a][0]+nodes[b][0]-self.initial[a][0]-self.initial[b][0])*self.S/2)
        return np.asarray(vals),None


def load_model(case,model_dir):
    return FrozenKinematics(Path(model_dir)/(case+'_model.json'))


def element_section(model,q,e,n=81):
    """Centreline and director normal, exactly the portable arc interpolation."""
    q=np.asarray(q,float)[:model.N]
    nodes=model.geometry(q,0.)[3]
    a,b,kind=model.elastic[e]
    v0=model.ref[b]-model.ref[a]
    length=float(np.linalg.norm(v0)*model.S)
    p0=float(np.arctan2(v0[1],v0[0]))
    xi=np.linspace(0.,1.,n)
    def rotation(z):
        z=np.asarray(z,float)
        if kind.startswith('neck'):
            return np.full_like(z,q[model.BIDX[e]])
        out=6*z*(1-z)*q[model.BIDX[e]]
        if a in model.DIDX:out=out+(1-4*z+3*z*z)*q[model.DIDX[a]]
        if b in model.DIDX:out=out+(-2*z+3*z*z)*q[model.DIDX[b]]
        return out
    gx,gw=np.polynomial.legendre.leggauss(6)
    gx=(gx+1.)/2.;gw=gw/2.
    z=xi[:,None]*gx[None,:]
    phi=p0+rotation(z)
    partial=length*(1.+q[e])*xi[:,None]*np.sum(gw[None,:,None]*np.stack([np.cos(phi),np.sin(phi)],axis=-1),axis=1)
    centre=np.asarray(nodes[a])[None,:]*model.S+partial
    angle=p0+rotation(xi)
    normal=np.c_[-np.sin(angle),np.cos(angle)]
    enderr=float(np.linalg.norm(centre[-1]-np.asarray(nodes[b])*model.S))
    return centre,normal,dict(element=e,region=kind,nodes=[a,b],reference_length_mm=length,end_error_mm=enderr)


def _half_plane(poly,origin,tangent,keep_point,tol=1e-10):
    """Clip polygon to lip line's material side, Sutherland-Hodgman."""
    v=np.asarray(tangent,float)
    n=np.array([-v[1],v[0]],float)
    n=n/np.linalg.norm(n)
    if n@(np.asarray(keep_point)-origin)<0:n=-n
    def value(p):return float(n@(p-origin))
    result=[]
    if not len(poly):return np.empty((0,2))
    prev=np.asarray(poly[-1]);vp=value(prev)
    for curr in poly:
        curr=np.asarray(curr);vc=value(curr)
        pin=vp>=-tol;cin=vc>=-tol
        if pin!=cin:
            # Linear boundary-edge intersection. Sign change implies nonzero denominator.
            result.append(prev+(curr-prev)*(vp/(vp-vc)))
        if cin:result.append(curr)
        prev,vp=curr,vc
    return np.asarray(result).reshape(-1,2)


def section_data(model,q,carrier_width=8.5,neck_widths=(8.,8.),n=81,clip_ports=True):
    """Return ribbons, exact lip arms and mouth points in physical mm."""
    q=np.asarray(q,float)[:model.N]
    nodes={k:np.asarray(v)*model.S for k,v in model.geometry(q,0.)[3].items()}
    ribbons=[];centres=[];metadata=[]
    # Adjacent port cap and an interior point of each material carrier.
    port={2:('S1m','R1','start'),3:('S1p','R2','end'),4:('S2m','R3','start'),5:('S2p','R4','end')}
    for e,(_,_,kind) in enumerate(model.elastic):
        c,normal,meta=element_section(model,q,e,n=n)
        width=float(neck_widths[0] if kind=='neck_bottom' else neck_widths[1] if kind=='neck_top' else carrier_width)
        raw=np.vstack([c+normal*width/2.,(c-normal*width/2.)[::-1]])
        poly=raw
        if clip_ports and e in port:
            root,mouth,keep=port[e]
            keep_point=c[0] if keep=='start' else c[-1]
            poly=_half_plane(poly,nodes[root],nodes[mouth]-nodes[root],keep_point)
        meta.update(width_mm=width,clip_ports=bool(clip_ports and e in port),vertices_before=len(raw),vertices_after=len(poly))
        centres.append(c);ribbons.append(poly);metadata.append(meta)
    arms=[np.asarray([nodes[a],nodes[b]]) for a,b in [('S1m','R1'),('S1p','R2'),('S2m','R3'),('S2p','R4')]]
    mouths=[np.asarray([nodes['R'+str(2*i-1)],nodes['R'+str(2*i)]]) for i in [1,2]]
    return dict(ribbons=ribbons,centrelines=centres,arms=arms,mouths=mouths,nodes=nodes,elements=metadata,
        carrier_width_mm=float(carrier_width),neck_widths_mm=list(map(float,neck_widths)),
        section_type='finite-width ROM ribbon with independent directors and exact rigid lips',
        nominal_physical_body_width_mm=10.,
        limitation='A width-retaining beam reconstruction, not native FE material displacement. Port ribbons clipped at lip supporting lines; missing 2D junction material is not invented.')


def draw_section(ax,model,q,facecolor='#dce6ea',edgecolor='#344651',alpha=1.,
                 mouth_colors=('#006d77','#9e2b59'),show_centrelines=False,
                 carrier_width=8.5,neck_widths=(8.,8.),clip_ports=True,
                 origin=None,linewidth=.55,marker_size=12.,arm_width=1.,n=81):
    """Draw filled mechanical-width sections. Returns all numerical geometry.

    ax limits are left to the caller, allowing matched physical scales.
    origin=None retains absolute model coordinates; origin=(x,y) is a pure
    translation. All widths and positions remain in mm.
    """
    from matplotlib.patches import Polygon
    shift=np.zeros(2) if origin is None else np.asarray(origin,float)
    d=section_data(model,q,carrier_width,neck_widths,n,clip_ports)
    for poly in d['ribbons']:
        if len(poly)>=3:ax.add_patch(Polygon(poly-shift,closed=True,facecolor=facecolor,edgecolor=edgecolor,lw=linewidth,alpha=alpha,zorder=2))
    if show_centrelines:
        for c in d['centrelines']:ax.plot(*(c-shift).T,color='#7c8c96',lw=.45,alpha=alpha,zorder=3)
    for k,arm in enumerate(d['arms']):ax.plot(*(arm-shift).T,color=mouth_colors[k//2],lw=arm_width,alpha=alpha,zorder=4)
    for i,pts in enumerate(d['mouths']):
        ax.scatter(*(pts-shift).T,s=marker_size,c=mouth_colors[i],edgecolors='white',linewidths=.35,alpha=alpha,zorder=5)
    for key in ['B','T']:
        pp=d['nodes'][key]-shift
        ax.plot([pp[0]-4,pp[0]+4],[pp[1],pp[1]],color=edgecolor,lw=1.1,alpha=alpha,zorder=5)
    allpts=np.vstack([p for p in d['ribbons'] if len(p)]+d['arms'])-shift
    ax.update_datalim(allpts);ax.autoscale_view();ax.set_aspect('equal')
    d['drawing_translation_mm']=shift.tolist()
    return d


def verify_state(model,q,U=None,stored_x=None):
    """Geometry checks independent of stationarity: endpoints, mouths, closure."""
    q=np.asarray(q,float)[:model.N]
    d=section_data(model,q)
    nodes0={k:np.asarray(v)*model.S for k,v in model.geometry(np.zeros(model.N),0.)[3].items()}
    qzero_error=max(np.linalg.norm(nodes0[k]-model.ref[k]*model.S) for k in model.names)
    centre_error=max(z['end_error_mm'] for z in d['elements'])
    lengths=[]
    for a,b in [('S1m','R1'),('S1p','R2'),('S2m','R3'),('S2p','R4')]:
        lengths.append(abs(np.linalg.norm(d['nodes'][b]-d['nodes'][a])-np.linalg.norm(model.ref[b]-model.ref[a])*model.S))
    x=model.observables(q)[0]
    answer=dict(q0_node_reference_error_mm=float(qzero_error),max_centreline_end_error_mm=float(centre_error),max_rigid_lip_length_error_mm=float(max(lengths)),mouth_x_mm=x.tolist())
    if U is not None:answer['closure_error_mm']=float(np.linalg.norm(model.geometry(q,float(U))[0])*model.S)
    if stored_x is not None:answer['mouth_observer_error_mm']=float(np.max(abs(x-np.asarray(stored_x))))
    return answer


if __name__=='__main__':
    import argparse,shutil
    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    args=parser.parse_args();out=Path(args.output)
    src=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-18 Full Mathematical Derivation\CC_RR_RL_Bifurcation_2026-09-22')
    new=Path(r'F:\CodexOutputs\项目演化审查\三大块主线重写_20261025\证据图')
    (out/'Code').mkdir(parents=True,exist_ok=True);md=out/'Source_Data/Models';md.mkdir(parents=True,exist_ok=True)
    for case in ['RR_T8_B8','RL_T8_B8']:
        shutil.copy2(src/'Inputs/frozen_models'/(case+'_model.json'),md/(case+'_model.json'))
    shutil.copy2(__file__,out/'Code/width_sections.py')
    states=[]
    for case,ename in [('RR_T8_B8','release_1'),('RL_T8_B8','release_1'),('RL_T8_B8','release_2')]:
        ev=json.loads((src/'Inputs/Archived'/(case+'__arc__base.json')).read_text())
        record=next(e['before'] for e in ev['events'] if e['event']==ename)
        states.append(dict(case=case,label=case[:2]+' '+ename,record=record,source='base event before'))
    roots=pd.read_csv(new/'RR8_8_U20_stationary_root_examples.csv')
    for chart in ['CC','OC','CO']:
        rec=roots[(roots.chart==chart)&(roots.status=='stable')].iloc[0].to_dict()
        states.append(dict(case='RR_T8_B8',label='RR U20 '+chart,record=rec,source='classified stationary root'))
    fig,axes=plt.subplots(1,6,figsize=(15,5.5))
    checks=[]
    for a,state in zip(axes,states):
        m=load_model(state['case'],md);rec=state['record'];q=np.fromstring(rec['q'],sep=';')[:m.N]
        d=draw_section(a,m,q,show_centrelines=True,origin=m.ref['B']*m.S)
        v=verify_state(m,q,rec['U'],[rec['x1'],rec['x2']]);v.update(label=state['label'],U=float(rec['U']),source=state['source']);checks.append(v)
        a.set(xlim=(-40,45),ylim=(-5,125));a.axis('off');a.set_title(state['label']+'\nU='+format(float(rec['U']),'.5f')+' mm',fontsize=10)
    fig.text(.02,.03,'Finite-width ROM section reconstruction: carrier 8.5 mm, necks 8 mm. Exact stored centrelines/directors and rigid lips; nominal physical body width 10 mm is a separate geometry.',fontsize=9)
    fig.tight_layout(rect=(0,.05,1,1));fig.savefig(out/'ROM_width_sections_six_preview.png',dpi=180);plt.close(fig)
    (out/'Source_Data/width_section_geometry_checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(checks,ensure_ascii=False,indent=2))
