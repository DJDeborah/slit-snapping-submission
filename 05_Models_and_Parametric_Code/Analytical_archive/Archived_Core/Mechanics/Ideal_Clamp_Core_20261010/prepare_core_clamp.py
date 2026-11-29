"""Clip registered solid cores and clamp the complete two cut sections.

All uncut nodes/elements retain labels, coordinates, and element formulation.
Only cut polygons are triangulated.  No slit/material/threshold fitting occurs.
The native deck keeps the source loading protocol; the model deck is step-free.
"""
from pathlib import Path
from collections import defaultdict, Counter
import hashlib
import json
import re
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
N2_ROOT = Path('F:/codex/2026-09-14/create-an-image-of/outputs/Boundary_Sequence_2026-09-22/abaqus/jobs')
TOL = 1.e-8


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def blocks(path):
    out = []
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('**') or not line.strip():
            continue
        if line.startswith('*'):
            out.append([line, []])
        else:
            assert out, 'Data before keyword'
            out[-1][1].append(line)
    return out


def keyword(header):
    return header.split(',')[0].strip().lower()


def opts(header):
    return {k.strip().lower(): v.strip() for k, v in re.findall(r'([^,=]+)=([^,]+)', header)}


def parse(path):
    bs = blocks(path)
    nodes, elements, nsets, sections = {}, {}, {}, []
    inpart = False
    partname = None
    for h, rows in bs:
        key = keyword(h)
        if key == '*part':
            assert partname is None, 'Only a single specimen part is supported'
            partname = opts(h)['name']; inpart = True
        if key == '*end part':
            inpart = False
        if key == '*node' and inpart:
            for row in rows:
                a = row.split(','); nodes[int(a[0])] = [float(a[1]), float(a[2])]
        if key == '*element' and inpart:
            et = opts(h)['type'].upper()
            assert et in ['CPS3', 'CPS4', 'CPS4R'], et
            for row in rows:
                a = [int(t) for t in row.split(',') if t.strip()]
                assert len(a) == (4 if et == 'CPS3' else 5)
                elements[a[0]] = (et, tuple(a[1:]))
        if key == '*nset' and inpart:
            ids = [int(t) for row in rows for t in row.split(',') if t.strip()]
            if ', generate' in h.lower():
                assert len(ids) % 3 == 0
                ids = [n for i in range(0, len(ids), 3) for n in range(ids[i], ids[i+1]+1, ids[i+2])]
            nsets[opts(h)['nset']] = ids
        if key == '*solid section' and inpart:
            sections.append((h, rows))
    assert len(sections) == 1 and nodes and elements
    ai = next(i for i, (h, _) in enumerate(bs) if keyword(h) == '*end assembly')
    si = next(i for i, (h, _) in enumerate(bs) if keyword(h) == '*step')
    globalbs = [(h, rows) for h, rows in bs[ai+1:si] if keyword(h) != '*boundary']
    stepbs = bs[si:]
    return nodes, elements, nsets, sections[0], globalbs, stepbs, partname


def area(xy):
    a = np.asarray(xy, float)
    return .5 * float(np.dot(a[:, 0], np.roll(a[:, 1], -1)) - np.dot(a[:, 1], np.roll(a[:, 0], -1)))


def polygon_clip(poly, plane, keepabove, planeidx):
    # Vertex tuple is (topological key, coordinate). Adjacent elements use the
    # same edge key for a virtual cut node; coincident slit faces are not welded.
    out = []
    for (ka, a), (kb, b) in zip(poly, poly[1:] + poly[:1]):
        da = (a[1]-plane) * (1 if keepabove else -1)
        db = (b[1]-plane) * (1 if keepabove else -1)
        ina, inb = da >= -TOL, db >= -TOL
        if ina:
            aa = a.copy()
            if abs(aa[1]-plane) < TOL: aa[1] = plane
            out.append((ka, aa))
        if ina != inb:
            t = (plane-a[1])/(b[1]-a[1])
            if t <= TOL: continue
            if t >= 1-TOL: continue
            # A single element cannot span both widely separated cut planes.
            assert ka[0] == kb[0] == 'n', (ka, kb)
            key = ('edge', min(ka[1], kb[1]), max(ka[1], kb[1]), planeidx)
            v = a + t*(b-a); v[1] = plane
            out.append((key, v))
    dedup = []
    for z in out:
        if not dedup or np.linalg.norm(z[1]-dedup[-1][1]) > 1e-11: dedup.append(z)
    if len(dedup)>1 and np.linalg.norm(dedup[0][1]-dedup[-1][1]) < 1e-11: dedup.pop()
    return dedup


def triangulate(poly):
    # Fan with best worst triangle shape quality (only clipped convex polygons).
    candidates=[]
    for start in range(len(poly)):
        p=poly[start:]+poly[:start]
        triangles=[(p[0],p[i],p[i+1]) for i in range(1,len(p)-1)]
        qualities=[]
        for tri in triangles:
            v=np.asarray([a[1] for a in tri]); ar=area(v)
            l2=sum(np.dot(v[(j+1)%3]-v[j], v[(j+1)%3]-v[j]) for j in range(3))
            qualities.append(4*np.sqrt(3)*ar/l2)
        candidates.append((min(qualities), triangles))
    return max(candidates, key=lambda z:z[0])[1]


def lines_for_ids(ids):
    return [', '.join(map(str, ids[i:i+16])) for i in range(0,len(ids),16)]


def serialize(bs):
    return '\n'.join(line for h, rows in bs for line in [h]+rows)+'\n'


def prepare_case(spec):
    src=Path(spec['source']); original_hash=sha(src)
    nodes, elements, nsets, section, globalbs, stepbs, partname=parse(src)
    planes=[float(p[1]) for p in spec['ports']]
    assert planes[0]<planes[1]
    newnodes={}
    newelements={}; edgeids={}; mapping={}; changes=[]
    nextnode=max(nodes)+1; nextelem=max(elements)+1
    independent_core_area=0.; source_area=0.; clipped_eids=[]; removed=[]; originals=[]
    for eid,(et,conn) in elements.items():
        p=[(('n',n),np.asarray(nodes[n],float)) for n in conn]
        a0=area([v for _,v in p]); assert a0>0,(eid,a0)
        source_area+=a0
        p=polygon_clip(p,planes[0],True,0)
        if p: p=polygon_clip(p,planes[1],False,1)
        if len(p)<3 or area([v for _,v in p])<=1e-12:
            removed.append(eid); mapping[str(eid)]=[];continue
        ac=area([v for _,v in p]); independent_core_area+=ac
        unchanged=(len(p)==len(conn) and all(k==('n',n) for (k,_),n in zip(p,conn)))
        pieces=[p] if unchanged else triangulate(p)
        if unchanged: originals.append(eid)
        else: clipped_eids.append(eid)
        produced=[]
        for j,piece in enumerate(pieces):
            ids=[]
            for k,v in piece:
                if k[0]=='n': nid=k[1]
                else:
                    if k not in edgeids:
                        edgeids[k]=nextnode;nextnode+=1
                    nid=edgeids[k]
                if nid in newnodes: assert np.max(abs(np.asarray(newnodes[nid])-v))<1e-10
                newnodes[nid]=v.tolist();ids.append(nid)
            ne=eid if j==0 else nextelem
            if j>0:nextelem+=1
            newelements[ne]=(et if unchanged else 'CPS3',tuple(ids));produced.append(ne)
        mapping[str(eid)]=produced
        if not unchanged:changes.append(dict(source_element=eid,source_type=et,source_connectivity=list(conn),clipped_area_mm2=ac,produced_elements=produced,produced_types=['CPS3']*len(produced)))
    used=set(newnodes); bs=[]
    bs += [('*Heading',[f'Ideal full-section clamp: {spec["case_id"]}; source sha256 {original_hash}']),('*Preprint, echo=NO, model=NO, history=NO, contact=NO',[]),('*Part, name=SPECIMEN',[]),('*Node',[f'{n}, {v[0]:.15g}, {v[1]:.15g}' for n,v in sorted(newnodes.items())])]
    for et in sorted({t for t,_ in newelements.values()}):
        bs.append((f'*Element, type={et}',[', '.join(map(str,[e]+list(c))) for e,(t,c) in sorted(newelements.items()) if t==et]))
    filteredsets={name:sorted(set(ns)&used) for name,ns in nsets.items() if name.upper() not in ['GRIP_TOP','GRIP_BOTTOM','ALL_FACES']}
    filteredsets={k:v for k,v in filteredsets.items() if v}
    ends={}
    for side,pi in [('BOTTOM',0),('TOP',1)]:
        ids=sorted(n for n,v in newnodes.items() if abs(v[1]-planes[pi])<TOL)
        assert len(ids)>=2
        filteredsets['CORE_'+side]=ids
        # Compatibility alias now refers solely to the cut face (no stem).
        filteredsets['GRIP_'+side]=ids
        xy=np.asarray([newnodes[n] for n in ids]); origin=np.asarray(spec['ports'][pi])
        B=np.zeros((2*len(ids),3));B[::2,0]=1;B[1::2,1]=1;B[::2,2]=-(xy[:,1]-origin[1]);B[1::2,2]=xy[:,0]-origin[0]
        assert np.linalg.matrix_rank(B)==3
        ends[side.lower()]=dict(plane_y_mm=planes[pi],origin_mm=origin.tolist(),node_labels=ids,coordinates_mm=xy.tolist(),width_mm=float(np.ptp(xy[:,0])),node_count=len(ids),rigid_motion_matrix_rank=3,clamp_DOFs=[1,2],solid_rotation_DOF=False,meaning='Every cut-face node has U1=0; U2 is common (bottom 0, top prescribed compression). This removes all 3 planar rigid-section motions and permits no section warping.')
    for name,ids in sorted(filteredsets.items()):bs.append((f'*Nset, nset={name}',lines_for_ids(ids)))
    solidset=opts(section[0])['elset']
    bs += [(f'*Elset, elset={solidset}',lines_for_ids(sorted(newelements))), section, ('*End Part',[]), ('*Assembly, name=Assembly',[]), ('*Instance, name=SPECIMEN-1, part=SPECIMEN',[]), ('*End Instance',[])]
    for name,ids in sorted(filteredsets.items()):bs.append((f'*Nset, nset={name}, instance=SPECIMEN-1',lines_for_ids(ids)))
    bs += [('*End Assembly',[])]+globalbs+[('*Boundary',['CORE_BOTTOM, 1, 2','CORE_TOP, 1, 1'])]
    # Root may append a static step to the step-free model without changing mesh.
    folder=HERE/'inputs'/spec['case_id'];folder.mkdir(parents=True,exist_ok=True)
    model=folder/(spec['case_id']+'_model.inp');model.write_text(serialize(bs),encoding='ascii')
    native=folder/(spec['case_id']+'_native.inp')
    nativebs=[(h.replace('GRIP_BOTTOM','CORE_BOTTOM').replace('GRIP_TOP','CORE_TOP'),[r.replace('GRIP_BOTTOM','CORE_BOTTOM').replace('GRIP_TOP','CORE_TOP') for r in rows]) for h,rows in stepbs]
    field_changes=[]
    for j,(h,rows) in enumerate(nativebs):
        if keyword(h)=='*output' and ', field' in h.lower():
            newh='*Output, field, number interval=2000' if spec['family']=='N3' else '*Output, field, time interval=0.01, time marks=NO'
            field_changes.append(dict(original=h,replacement=newh));nativebs[j]=(newh,rows)
    native.write_text(serialize(bs+nativebs),encoding='ascii')
    newarea=sum(area([newnodes[n] for n in c]) for _,c in newelements.values())
    retained_original_node_errors=[np.max(abs(np.asarray(newnodes[n])-nodes[n])) for n in used if n in nodes]
    virtualmeta=[]
    for key,n in sorted(edgeids.items(),key=lambda z:z[1]):
        _,na,nb,pi=key;a=np.asarray(nodes[na]);b=np.asarray(nodes[nb]);w=(planes[pi]-a[1])/(b[1]-a[1])
        virtualmeta.append(dict(node_label=n,source_edge=[na,nb],cut_plane_index=pi,weights=[float(1-w),float(w)],coordinate_mm=newnodes[n]))
    # Independent topology and geometry checks on written mesh.
    boundaryedges=defaultdict(list)
    for e,(_,conn) in newelements.items():
        for a,b in zip(conn,conn[1:]+conn[:1]):boundaryedges[tuple(sorted((a,b)))].append(e)
    assert max(map(len,boundaryedges.values()))<=2
    minarea=min(area([newnodes[n] for n in c]) for _,c in newelements.values())
    cut_edge_QA={}
    for side,d in ends.items():
        ids=set(d['node_labels']);segs=[edge for edge,owners in boundaryedges.items() if len(owners)==1 and set(edge)<=ids]
        total=sum(np.linalg.norm(np.asarray(newnodes[a])-newnodes[b]) for a,b in segs)
        assert abs(total-d['width_mm'])<1e-7
        cut_edge_QA[side]=dict(cut_boundary_edge_count=len(segs),covered_section_length_mm=float(total),coverage_error_mm=float(abs(total-d['width_mm'])))
    mouths={k:v for k,v in nsets.items() if 'MOUTH' in k.upper()}
    assert all(set(ns)<=used for ns in mouths.values())
    assert sha(src)==original_hash
    steph=next(h for h,_ in stepbs if keyword(h)=='*step'); dynh,dynrows=next((h,r) for h,r in stepbs if keyword(h)=='*dynamic')
    dvals=[float(x) for x in dynrows[0].split(',') if x.strip()]
    duration=dvals[0] if 'explicit' in dynh.lower() else dvals[1]
    if spec['family']=='N3':
        bh,br=next((h,r) for h,r in stepbs if keyword(h)=='*boundary' and 'velocity' in h.lower())
        velocity=float(next(r for r in br if 'GRIP_TOP' in r).split(',')[-1]); aname=opts(bh)['amplitude']
        ah,ar=next((h,r) for h,r in globalbs if keyword(h)=='*amplitude' and opts(h)['name']==aname)
        amp=np.asarray([float(v) for row in ar for v in row.split(',') if v.strip()]).reshape(-1,2)
        umax=-velocity*float(np.trapz(amp[:,1],amp[:,0]))
    else:
        umax=-float(next(r for h,rs in stepbs if keyword(h)=='*boundary' for r in rs if 'GRIP_TOP, 2, 2' in r).split(',')[-1])
    slitsets={k:v for k,v in filteredsets.items() if 'SLIT' in k.upper() or 'MOUTH' in k.upper()}
    rec={**spec,'source_sha256':original_hash,'source_inp':str(src),'core_inp':str(native),'coreplanes':planes,'gauge_native_mm':planes[1]-planes[0],'length_scale':spec['length_scale_native_to_physical'],'ns':3 if spec['family']=='N3' else 2,'native_solver_procedure':'Explicit' if 'explicit' in dynh.lower() else 'Standard implicit transient','step_name':opts(steph)['name'],'Umax_native_mm':umax,'duration_s':duration,'top_clamp_set':'CORE_TOP','bottom_clamp_set':'CORE_BOTTOM','slit_named_sets':slitsets,'field_output_sampling_changes':field_changes,'source_part':partname,'model_input':str(model),'model_sha256':sha(model),'native_input':str(native),'native_sha256':sha(native),'source_node_count':len(nodes),'source_element_count':len(elements),'source_element_types':dict(Counter(t for t,_ in elements.values())),'core_node_count':len(newnodes),'core_element_count':len(newelements),'core_element_types':dict(Counter(t for t,_ in newelements.values())),'cut_planes_y_mm':planes,'core_height_native_mm':planes[1]-planes[0],'ends':ends,'source_area_native_mm2':source_area,'core_area_native_mm2':newarea,'independent_clipped_core_area_native_mm2':independent_core_area,'area_conservation_error_native_mm2':abs(newarea-independent_core_area),'minimum_core_element_area_native_mm2':minarea,'max_original_retained_node_coordinate_error_mm':max(retained_original_node_errors,default=0.),'uncut_element_count':len(originals),'uncut_element_labels':originals,'uncut_element_type_and_connectivity_preserved':True,'removed_element_labels':removed,'clipped_element_changes':changes,'virtual_cut_nodes':virtualmeta,'original_to_core_element_map':mapping,'all_registered_mouth_node_labels_retained':True,'mouth_sets':mouths,'cut_edge_QA':cut_edge_QA,'source_unchanged':True,'all_checks_pass':True,'contact_policy':'Original frictionless hard general contact ALL EXTERIOR retained; exact new clamped exterior faces are included.','boundary_policy':'No stems or extended fixtures remain. Entire cut sections receive ideal clamped displacement.','solver_policy':'Native deck preserves source solver, rate, material, and contact. Field output increased for event resolution. Model input contains model-data cards only; adapt solver/load separately and register that change.'}
    assert rec['area_conservation_error_native_mm2']<1e-7 and minarea>0
    (folder/'registration.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    return rec


def specs():
    out=[]
    registry=ROOT/'Single_Slit_Configuration_Search_20261009/FINAL_MATCHED_CONFIGURATION_INDEX.json'
    for i,c in enumerate(read(registry)['cases'],1):
        src=Path(c['actual_geometry_INP']);bc=Path(c['actual_boundary_matrices'])
        assert sha(src)==c['geometry_INP_sha256'] and sha(bc)==c['actual_boundary_sha256']
        p=read(bc)['nominal_core_ports_native']
        out.append(dict(case_id=f'N3_S{i}_CORE_CC',family='N3',family_descriptor='current_single_configuration',source=str(src),source_geometry_id=c['configuration_id'],ports=[p['PB'],p['PT']],ports_registration_source=str(bc),ports_registration_sha256=sha(bc),length_scale_native_to_physical=.8,matched_old_solver_input=c['new_FEM_input'],matched_old_odb=c['new_FEM_ODB'],qualification='N3 current 3-slit configurations; do not mix with old N2 wide-CC campaign.'))
    for job,fam in [('SEQ1_RR_Y0_T10_B10','RR'),('SEQ4_RL_Y0_T10_B10','RL')]:
        gd=N2_ROOT/job/'geometry.json';g=read(gd)
        src=N2_ROOT/job/(job+'.inp');assert sha(src)==g['input_sha256']
        out.append(dict(case_id=f'N2_{fam}_WIDE_CORE_CC',family='N2',family_descriptor='historical_wide_CC',source=str(src),source_geometry_id=job,ports=g['geometry']['ends'],ports_registration_source=str(gd),ports_registration_sha256=sha(gd),length_scale_native_to_physical=1.,matched_old_odb=str(src.with_suffix('.odb')),qualification='Historical 2-slit width10/10 cases; y=25..135 and gauge110mm. Native solver is Standard implicit transient; actual input has CPS3+CPS4.'))
    return out


def main():
    HERE.mkdir(exist_ok=True)
    records=[prepare_case(s) for s in specs()]
    result=dict(cases=records,script_sha256=sha(__file__),all_checks_pass=all(c['all_checks_pass'] for c in records),method='Exact horizontal clipping to independently registered core planes; uncut CPS3/CPS4 formulations preserved; cut polygons only triangulated; topological edge cut nodes shared; entire cut faces ideal clamped.',scope='This geometry registration does not certify dynamic quasi-static behavior or snap thresholds.')
    (HERE/'registration_core_clamp.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps([{k:c[k] for k in ['case_id','core_node_count','core_element_count','core_element_types','cut_planes_y_mm','core_area_native_mm2','area_conservation_error_native_mm2','minimum_core_element_area_native_mm2','uncut_element_count']}|{'virtual_cut_nodes':len(c['virtual_cut_nodes']),'clipped_original_elements':len(c['clipped_element_changes']),'cut_nodes':{s:d['node_count'] for s,d in c['ends'].items()}} for c in records],indent=2))


if __name__=='__main__':main()
