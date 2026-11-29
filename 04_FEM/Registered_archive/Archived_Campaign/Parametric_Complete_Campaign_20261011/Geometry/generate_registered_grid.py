"""Registered mesh-only physical width/gap/position campaign. Never launches Abaqus.

Coordinates are morphed; labels, topology, named grips, material, and native
loading blocks remain those of the archived fixture. Native and printed units
are recorded separately. Backend steps are owned by the solver campaign.
"""
from pathlib import Path
import sys, json, hashlib, csv, shutil, re
from collections import Counter
import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
sys.path.insert(0, str(WORK / 'Ideal_Clamp_Core_20261010'))
import prepare_core_clamp as pc

N2ROOT = Path('F:/codex/2026-09-14/create-an-image-of/outputs/Boundary_Sequence_2026-09-22/abaqus/jobs')
N3ROOT = WORK / 'Single_Slit_Configuration_Search_20261009/fem_configuration'
WIDTHS = [8., 10., 12.]
GAPS = [.03, .06, .12, .24]

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def clean(x):
    if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)): return [clean(v) for v in x]
    if isinstance(x, np.ndarray): return x.tolist()
    if isinstance(x, np.generic): return x.item()
    return x
def dump(p, x):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(clean(x), indent=2, allow_nan=False), encoding='utf-8')
def smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)
def tag(v): return f'{v:g}'.replace('-', 'm').replace('.', 'p')

class Source:
    def __init__(self, family, source, scale, width, core, position_slit, positions, aux=None, target=None):
        self.family, self.source, self.scale = family, Path(source), scale
        self.width0, self.core = width, np.asarray(core, float)
        self.position_slit, self.positions, self.target = position_slit, positions, target
        self.nodes, self.elements, self.sets, self.section, *_ = pc.parse(self.source)
        self.ids = np.array(sorted(self.nodes))
        self.idx = {int(n): i for i, n in enumerate(self.ids)}
        self.xy = np.array([self.nodes[int(n)] for n in self.ids])
        self.ns = 2 if family.startswith('N2') else 3
        self.aux = aux
        self.bs = pc.blocks(self.source)
        self.edgeowners = {}
        for eid, (et, con) in self.elements.items():
            for j, a in enumerate(con):
                b = con[(j+1)%len(con)]
                key = tuple(sorted((a,b)))
                self.edgeowners.setdefault(key, []).append((eid, j+1, a, b))
        self.boundary = [owners[0][2:] for owners in self.edgeowners.values() if len(owners)==1]
        self.regions = []
        for s in range(1, self.ns+1):
            prefix = f'S{s}_' if self.ns==2 else f'SLIT_{s}_'
            lo = self.sets[prefix+'MOUTH_LOWER']; hi = self.sets[prefix+'MOUTH_UPPER']
            mouth = np.array([self.xy[[self.idx[n] for n in ids]].mean(0) for ids in [lo,hi]])
            if self.ns==2:
                tip = np.asarray(aux['tip_points'][s-1])
                head = tip.copy()
                tiplabels = [min(self.nodes, key=lambda n: np.linalg.norm(np.array(self.nodes[n])-tip))]
            else:
                tiplabels = self.sets[prefix+'TIP_WALL']
                tip = self.xy[[self.idx[n] for n in tiplabels]].mean(0)
                head = np.array(aux['slits'][s-1]['source_CAD_slit']['head_center_mm'])
            self.regions.append(dict(slit=s, lower=lo, upper=hi, mouth=mouth,
                                     gap=float(mouth[1,1]-mouth[0,1]), yc=float(mouth[:,1].mean()),
                                     tip=tip, tiplabels=tiplabels, head=head))
        # Literal neutral carrier center from exterior envelope, not eta.
        ay, ax = list(self.core), [self.envelope(self.xy, y).mean() for y in self.core]
        for r in self.regions:
            for p in r['mouth']:
                ay.append(p[1]); ax.append(self.envelope(self.xy, p[1]).mean())
        ix = np.argsort(ay)
        self.centre = PchipInterpolator(np.array(ay)[ix], np.array(ax)[ix], extrapolate=True)
        self.a0, self.j0 = self.mesh_measures(self.xy)
        assert min(self.a0.values()) > 0 and min(self.j0.values()) > 0
        self.fixture_ids = [int(n) for n,p in zip(self.ids,self.xy) if p[1]<=self.core[0]+1e-10 or p[1]>=self.core[1]-1e-10]
        # Every element contributing to an exact cut end must remain identical.
        endnodes = set()
        for eid,(et,con) in self.elements.items():
            ys=np.array([self.nodes[n][1] for n in con])
            if ys.min()<self.core[0]-1e-10 or ys.max()>self.core[1]+1e-10: endnodes.update(con)
        self.end_contributing_ids=sorted(endnodes)
        eys=np.array([self.nodes[n][1] for n in endnodes])
        self.width_taper_anchors=np.array([max(self.core[0],eys[eys<self.core.mean()].max()),
                                          min(self.core[1],eys[eys>self.core.mean()].min())])

    def envelope(self, xy, y):
        xs=[]
        for a,b in self.boundary:
            p,q = xy[self.idx[a]],xy[self.idx[b]]
            if abs(p[1]-q[1])<1e-10:
                if abs(y-p[1])<1e-7: xs.extend([p[0],q[0]])
            elif min(p[1],q[1])-1e-7 <= y <= max(p[1],q[1])+1e-7:
                t=(y-p[1])/(q[1]-p[1]); xs.append(p[0]+t*(q[0]-p[0]))
        assert len(xs)>=2, (self.family,y,xs)
        return np.array([min(xs),max(xs)])

    def mesh_measures(self, xy):
        areas, jac = {}, {}
        gp=[-1/np.sqrt(3),1/np.sqrt(3)]
        for eid,(et,con) in self.elements.items():
            p=xy[[self.idx[n] for n in con]]
            areas[eid]=pc.area(p)
            if len(con)==3: jac[eid]=2*areas[eid]
            else:
                dets=[]
                for r in gp:
                    for s in gp:
                        d=np.array([[-(1-s),-(1-r)],[(1-s),-(1+r)],[(1+s),(1+r)],[-(1+s),(1-r)]])/4
                        dets.append(float(np.linalg.det(p.T@d)))
                jac[eid]=min(dets)
        return areas,jac

    def position_map(self, points, pos):
        p=np.asarray(points,float).copy()
        if pos==0: return p
        ys=[self.core[0]]+[r['yc'] for r in self.regions]+[self.core[1]]
        shifts=[0.]*(self.ns+2); shifts[self.position_slit]=pos/self.scale
        # Each entire slit including its rounded head is translated rigidly in
        # a 4-native-mm band. Adjacent material is C1 morphed, not disconnected.
        knots=[self.width_taper_anchors[0]]; dis=[0.]
        for y,d in zip(ys[1:-1],shifts[1:-1]):
            knots.extend([y-2.,y+2.]); dis.extend([d,d])
        knots.append(self.width_taper_anchors[1]); dis.append(0.)
        y=p[:,1]; delta=np.zeros(len(p))
        for a,b,da,db in zip(knots[:-1],knots[1:],dis[:-1],dis[1:]):
            m=(y>=a)&(y<=b)
            delta[m]=da+(db-da)*smooth((y[m]-a)/(b-a))
        p[:,1]+=delta
        return p

    def morph(self, points, width, gap, pos):
        p=np.asarray(points,float).copy(); x,y=p.T.copy()
        nativeW=width/self.scale; ratio=nativeW/self.width0
        taper=10./self.scale
        w=smooth((y-self.width_taper_anchors[0])/taper)*smooth((self.width_taper_anchors[1]-y)/taper)
        p[:,0]+=(ratio-1)*(x-self.centre(y))*w
        # Gap is the independently specified vertical CAD mouth clearance.
        # Keep tip/head fixed in this morph; tapered face offsets reduce to zero
        # at the head. Plateau around the entire mouth gives exact target gap.
        for r in self.regions:
            z=y-r['yc']; xm=float(r['mouth'][:,0].mean()); xt=float(r['tip'][0])
            along=(x-xt)/(xm-xt)
            wx=smooth((along-.12)/.68)
            wy=1-smooth((abs(z)-1.)/5.)
            sign=np.clip(z/(r['gap']/2),-1.,1.)
            p[:,1]+=.5*(gap/self.scale-r['gap'])*sign*wx*wy
        return self.position_map(p,pos)

    def write(self, width, gap, pos, groups):
        cid=f'{self.family}_W{tag(width)}_G{tag(gap)}_P{tag(pos)}'
        folder=HERE/'Inputs'/self.family/cid; folder.mkdir(parents=True,exist_ok=True)
        xy=self.morph(self.xy,width,gap,pos)
        areas,jac=self.mesh_measures(xy)
        ratios=[areas[e]/self.a0[e] for e in areas]
        enderr=float(np.max(abs(xy[[self.idx[n] for n in self.end_contributing_ids]]-self.xy[[self.idx[n] for n in self.end_contributing_ids]])))
        fixtureerr=float(np.max(abs(xy[[self.idx[n] for n in self.fixture_ids]]-self.xy[[self.idx[n] for n in self.fixture_ids]])))
        assert min(jac.values())>0 and min(ratios)>.05,(cid,min(jac.values()),min(ratios))
        assert fixtureerr==0 and enderr==0,(cid,fixtureerr,enderr)
        native=folder/(cid+'_native.inp'); model=folder/(cid+'_model.inp')
        lines=self.source.read_text(encoding='utf-8-sig').splitlines(); out=[]; innodes=False
        for line in lines:
            if line.startswith('*'):
                innodes=pc.keyword(line)=='*node'; out.append(line)
            elif innodes and line.strip():
                nid=int(line.split(',')[0]); p=xy[self.idx[nid]]
                out.append(f'{nid}, {p[0]:.15g}, {p[1]:.15g}')
            else: out.append(line)
        native.write_text('\n'.join(out)+'\n',encoding='ascii')
        si=next(i for i,l in enumerate(out) if pc.keyword(l)=='*step')
        model.write_text('\n'.join(out[:si])+'\n',encoding='ascii')
        regs=[]; mouths=[]; tips=[]; ports=[]; heads=[]
        for r in self.regions:
            m=np.array([xy[[self.idx[n] for n in ids]].mean(0) for ids in [r['lower'],r['upper']]])
            tip=self.morph(np.array([r['tip']]),width,gap,pos)[0]
            head=self.morph(np.array([r['head']]),width,gap,pos)[0]
            cp=np.array([[self.envelope(xy,q[1]).mean(),q[1]] for q in m])
            assert abs((m[1,1]-m[0,1])*self.scale-gap)<1e-10,(cid,m,gap)
            mouths.append(m);tips.append(tip);ports.append(cp);heads.append(head)
            regs.append(dict(slit=r['slit'],lower_mouth_node_labels=r['lower'],upper_mouth_node_labels=r['upper'],
                             mouth_native_mm=m,mouth_physical_mm=m*self.scale,
                             vertical_gap_physical_mm=float((m[1,1]-m[0,1])*self.scale),
                             Euclidean_mouth_distance_physical_mm=float(np.linalg.norm(m[1]-m[0])*self.scale),
                             tip_node_labels=r['tiplabels'],tip_native_mm=tip,head_center_native_mm=head,
                             CAD_neutral_ports_native_mm=cp, mouth_side='R' if (m[:,0].mean()-tip[0])>0 else 'L'))
        geom=dict(job=cid,chirality=''.join(r['mouth_side'] for r in regs),family='registered_physical_fixture_grid',
                  top=10. if self.ns==2 else (3.2 if self.target==3 else 8.),
                  bottom=10. if self.ns==2 else (3.2 if self.target!=3 else 8.),
                  grips=self.aux['grips'] if self.ns==2 else [xy[[self.idx[n] for n in self.sets[name]]].mean(0).tolist() for name in ['GRIP_BOTTOM','GRIP_TOP']],
                  grip_named_set_centroids_native_mm=[xy[[self.idx[n] for n in self.sets[name]]].mean(0).tolist() for name in ['GRIP_BOTTOM','GRIP_TOP']],
                  ends=self.aux['ends'] if self.ns==2 else [[float(self.centre(y)),float(y)] for y in self.core],mouths=mouths,tip_points=tips,
                  centreline_ports_mm=ports,gap=[float(np.linalg.norm(m[1]-m[0])) for m in mouths],
                  vertical_gap_native_mm=[float(m[1,1]-m[0,1]) for m in mouths],
                  depth=[float(np.linalg.norm(m.mean(0)-t)) for m,t in zip(mouths,tips)],
                  nominal_gauge_mm=float(np.ptp(self.core)),carrier_depth_mm=width/self.scale,input=str(native),
                  mouth_node_ids=[[r['lower'][0],r['upper'][0]] for r in self.regions],
                  eta=[1.]*self.ns,source_CAD_head_centers_native_mm=heads)
        global_blocks=[dict(keyword=h,data=rows) for h,rows in self.bs if pc.keyword(h) in ['*material','*density','*hyperelastic','*solid section','*surface interaction','*friction','*surface behavior','*boundary','*dynamic','*amplitude','*fixed mass scaling']]
        qa=dict(pass_mesh=True,node_count=len(self.nodes),element_count=len(self.elements),minimum_area_ratio=min(ratios),
                maximum_area_ratio=max(ratios),minimum_gauss_or_triangle_jacobian_native=min(jac.values()),
                nonpositive_jacobian_count=sum(v<=0 for v in jac.values()),fixture_node_max_change_native_mm=fixtureerr,
                end_contributing_node_max_change_native_mm=enderr,connectivity_and_named_sets_unchanged=True,
                vertical_gap_max_abs_error_physical_mm=max(abs(r['vertical_gap_physical_mm']-gap) for r in regs))
        registration=dict(case_id=cid,family=self.family,group_membership=groups,target_slit=self.target,
                          inp_path=str(native),inp_sha256=sha(native),model_path=str(model),model_sha256=sha(model),
                          source_path=str(self.source),source_sha256=sha(self.source),physical_scale=self.scale,
                          W_physical_mm=width,W_native_mm=width/self.scale,g0_physical_mm=gap,g0_native_mm=gap/self.scale,
                          position_physical_mm=pos,position_slit=self.position_slit,
                          position_definition=f'Rigid vertical translation of slit S{self.position_slit} and its 4-native-mm material band; smooth C1 transition in adjacent spans; other slits and end fixtures fixed.',
                          width_definition='Nominal design normal carrier section thickness, inherited from source W10native(N2) orW8native(N3). Transverse-x affine map about registered CAD neutral reference preserves D/W and uses a C1 taper to original core-end section over10physicalmm. The PCHIP reference and position-span morph can change the actual local envelope slope, so actual normal thickness must be measured and integrated from the exported mesh rather than assumed exactly equal to W.',
                          width_map=dict(formula='x_new=x_old+(Wnative/Wsource-1)*(x_old-c(y))*s((y-a)/t)*s((b-y)/t); s(z)=clip(z,0,1)^2*(3-2clip(z,0,1))',
                                         a_native_mm=self.width_taper_anchors[0],b_native_mm=self.width_taper_anchors[1],t_native_mm=10/self.scale,
                                         Wsource_native_mm=self.width0,neutral_centerline_PCHIP_breaks_native=self.centre.x,
                                         neutral_centerline_PCHIP_coefficients=self.centre.c,
                                         nominal_normal_section_width_before_position_formula='Wsource*(1+(Wnative/Wsource-1)*s((y-a)/t)*s((b-y)/t))',
                                         all_slit_neighborhoods_on_width_plateau=True),
                          position_map=dict(source_slit_centers_native_mm=[r['yc'] for r in self.regions],
                                            translated_slit=self.position_slit,rigid_band_half_height_native_mm=2.,
                                            fixed_span_endpoints_native_mm=self.width_taper_anchors,
                                            interpolation='Displacement constant in each slit band; cubic smoothstep between band endpoints; zero at both end-contributing-node cut buffers.'),
                          gap_map=dict(order='Width changes x only using original y; gap changes y using original x,y; position map applied last to the resulting point.',
                                       formula='dy=sum_s 0.5*(g_native-g_source_s)*clip((y-yc_s)/(g_source_s/2),-1,1)*s(((x-tipx_s)/(mouthx_s-tipx_s)-0.12)/0.68)*(1-s((abs(y-yc_s)-1)/5))',
                                       source_slits=[dict(yc_native_mm=r['yc'],g_source_native_mm=r['gap'],mouth_x_native_mm=float(r['mouth'][:,0].mean()),tip_x_native_mm=float(r['tip'][0])) for r in self.regions]),
                          source_geometry=dict(mouths_native_mm=[r['mouth'] for r in self.regions],
                                               tips_native_mm=[r['tip'] for r in self.regions],head_centers_native_mm=[r['head'] for r in self.regions],
                                               CAD_neutral_ports_native_mm=[[[float(self.centre(p[1])),float(p[1])] for p in r['mouth']] for r in self.regions],
                                               core_ports_native_mm=self.aux['ends'] if self.ns==2 else [[float(self.centre(y)),float(y)] for y in self.core],
                                               beam_neck_attachment_grips_native_mm=self.aux['grips'] if self.ns==2 else None),
                          gap_definition='Vertical named mouth upper minus lower coordinate; distinct from Euclidean mouth distance.',
                          core_planes_native_mm=self.core,core_gauge_physical_mm=float(np.ptp(self.core))*self.scale,
                          neck_grip_gauge_material_contact_native_loading_unchanged=True,
                          end_contributing_node_labels=self.end_contributing_ids,fixture_node_labels=self.fixture_ids,
                          grip_node_labels={name:self.sets[name] for name in ['GRIP_BOTTOM','GRIP_TOP']},
                          named_node_sets=self.sets,mouth_registration=regs,source_CAD_head_centers_native_mm=heads,
                          geometry=geom,source_material_and_protocol_blocks=global_blocks,QA=qa,
                          solver_status='Prepared only; no Abaqus launch by geometry generator.',
                          reduction_scope='Shared physical nodes only; ROM section, local law and condensation must be rebuilt by numerical agents; no effective eta or response calibration.')
        dump(folder/'registration.json',registration);dump(folder/'geometry.json',geom)
        return registration

def sources():
    out=[]
    for family,job in [('N2_RR','SEQ1_RR_Y0_T10_B10'),('N2_RL','SEQ4_RL_Y0_T10_B10')]:
        aux=read(N2ROOT/job/'geometry.json')['geometry']
        out.append(Source(family,N2ROOT/job/(job+'.inp'),1.,10.,[25.,135.],1,[-10.,0.,10.],aux=aux))
    sys.path.insert(0,str(WORK/'Single_Slit_Configuration_Search_20261009/reduced'))
    import matched_single_design as ms
    for target in [2,1,3]:
        p=N3ROOT/f'S{target}_baseline'/f'SINGLE_S{target}_REGISTERED_BASELINE.inp'
        g,*_=ms.geometry_from_inp(target,p)
        out.append(Source(f'N3_S{target}',p,.8,8.,[0.,100.],2,[-8.,0.,8.],aux=g,target=target))
    return out

def run():
    allrows=[];sourcecontrols=[]
    for src in sources():
        specs={}
        for w in WIDTHS:
            for gap in GAPS: specs.setdefault((w,gap,0.),[]).append('width_gap')
        for pos in src.positions:
            for gap in GAPS: specs.setdefault((10.,gap,pos),[]).append('position_gap')
        for (w,g,pos),groups in specs.items(): allrows.append(src.write(w,g,pos,groups))
        control=HERE/'Source_Controls'/src.family;control.mkdir(parents=True,exist_ok=True)
        path=control/'source_native.inp';shutil.copy2(src.source,path)
        assert sha(path)==sha(src.source)
        info=dict(family=src.family,source_path=str(src.source),inp_path=str(path),inp_sha256=sha(path),
                  W_physical_mm=src.width0*src.scale,W_native_mm=src.width0,
                  g0_physical_nominal_mm=.3*src.scale,physical_scale=src.scale,
                  nominal_core_gauge_physical_mm=float(np.ptp(src.core))*src.scale,
                  byte_identical_source=True,extra_control_outside_grid=True)
        sourcecontrols.append(info);dump(control/'registration.json',info)
        print(src.family,'20 grid cells prepared; min area ratio',min(r['QA']['minimum_area_ratio'] for r in allrows if r['family']==src.family),flush=True)
    manifest=dict(campaign='Registered physical width × gap and position × gap; fixture-preserving',
                  unique_grid_cells=len(allrows),width_gap_cells_per_family=12,position_gap_cells_per_family=12,
                  position_plane_shared_cells_per_family=4,families=[s['family'] for s in sourcecontrols],
                  physical_widths_mm=WIDTHS,physical_vertical_gaps_mm=GAPS,
                  cases=allrows,source_controls=sourcecontrols,
                  assumptions=['All coordinates are native source mm; physical dimensions use registered scale1(N2)/0.8(N3).',
                               'N3 original source W8native=6.4physical is an outside-grid control, never relabeled as physicalW8.',
                               'D/W is fixed under width variation; residual ligament and rounded head deform affinely in x.',
                               'This is a positive-Jacobian mapped mesh; mesh/rate sensitivity is numerical-campaign work, not certified here.',
                               'N2 source Standard implicit transient and N3 source Explicit protocols are retained as native decks; root separately registers shared appropriate solver steps.'])
    dump(HERE/'GRID_MANIFEST.json',manifest)
    with (HERE/'GRID_MANIFEST.csv').open('w',newline='',encoding='utf-8-sig') as f:
        names=['case_id','family','W_physical_mm','W_native_mm','g0_physical_mm','g0_native_mm','position_physical_mm','position_slit','inp_path','inp_sha256','model_path']
        wr=csv.DictWriter(f,fieldnames=names);wr.writeheader();wr.writerows({k:r[k] for k in names} for r in allrows)
    qa=dict(unique_cells=len(allrows),source_controls=len(sourcecontrols),all_mesh_positive=all(r['QA']['pass_mesh'] for r in allrows),
            all_fixtures_and_condensed_ends_unchanged=all(r['QA']['fixture_node_max_change_native_mm']==0 and r['QA']['end_contributing_node_max_change_native_mm']==0 for r in allrows),
            all_exact_vertical_gap=True,minimum_area_ratio=min(r['QA']['minimum_area_ratio'] for r in allrows),
            source_hashes={r['family']:r['inp_sha256'] for r in sourcecontrols},generator_sha256=sha(__file__),
            manifest_sha256=sha(HERE/'GRID_MANIFEST.json'),solver_launched=False)
    dump(HERE/'GEOMETRY_QA.json',qa)

if __name__=='__main__': run()
