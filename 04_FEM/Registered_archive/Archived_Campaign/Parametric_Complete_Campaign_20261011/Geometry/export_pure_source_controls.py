"""Source-only control registration; no cloned mapped-grid fields or solver edit."""
from pathlib import Path
import numpy as np
import generate_registered_grid as gg

H=Path(__file__).resolve().parent
rows=[]
for s in gg.sources():
    path=H/'Source_Controls'/s.family/'source_native.inp'
    assert gg.sha(path)==gg.sha(s.source)
    regs=[]
    for r in s.regions:
        m=r['mouth'];cp=np.array([[s.envelope(s.xy,p[1]).mean(),p[1]] for p in m])
        regs.append(dict(slit=r['slit'],lower_mouth_node_labels=r['lower'],upper_mouth_node_labels=r['upper'],
                         mouth_native_mm=m,mouth_physical_mm=m*s.scale,
                         vertical_gap_native_mm=r['gap'],vertical_gap_physical_mm=r['gap']*s.scale,
                         Euclidean_mouth_distance_physical_mm=float(np.linalg.norm(m[1]-m[0])*s.scale),
                         tip_node_labels=r['tiplabels'],tip_native_mm=r['tip'],head_center_native_mm=r['head'],
                         CAD_neutral_ports_native_mm=cp,mouth_side='R' if m[:,0].mean()>r['tip'][0] else 'L'))
    geo=dict(job=s.family+'_SOURCE_CTRL',family='byte_identical_archived_source_fixture',
             chirality=''.join(r['mouth_side'] for r in regs),
             grips=s.aux['grips'] if s.ns==2 else [s.xy[[s.idx[n] for n in s.sets[name]]].mean(0) for name in ['GRIP_BOTTOM','GRIP_TOP']],
             ends=s.aux['ends'] if s.ns==2 else [[float(s.centre(y)),float(y)] for y in s.core],
             mouths=[r['mouth'] for r in s.regions],tip_points=[r['tip'] for r in s.regions],
             centreline_ports_mm=[r['CAD_neutral_ports_native_mm'] for r in regs],
             gap=[float(np.linalg.norm(r['mouth'][1]-r['mouth'][0])) for r in s.regions],
             vertical_gap_native_mm=[r['gap'] for r in s.regions],
             depth=[float(np.linalg.norm(r['mouth'].mean(0)-r['tip'])) for r in s.regions],
             nominal_gauge_mm=float(np.ptp(s.core)),carrier_depth_mm=s.width0,
             top=10. if s.ns==2 else (3.2 if s.target==3 else 8.),bottom=10. if s.ns==2 else (8. if s.target==3 else 3.2),
             grip_named_set_centroids_native_mm=[s.xy[[s.idx[n] for n in s.sets[name]]].mean(0) for name in ['GRIP_BOTTOM','GRIP_TOP']],
             input=str(path),eta=[1.]*s.ns,source_CAD_head_centers_native_mm=[r['head'] for r in s.regions])
    row=dict(case_id=s.family+'_SOURCE_CTRL',family=s.family,group_membership=['source_control'],target_slit=s.target,
             inp_path=str(path),inp_sha256=gg.sha(path),model_path=None,model_sha256=None,
             source_path=str(s.source),source_sha256=gg.sha(s.source),physical_scale=s.scale,
             W_physical_mm=s.width0*s.scale,W_native_mm=s.width0,g0_physical_mm=.3*s.scale,g0_native_mm=.3,
             position_physical_mm=0.,position_slit=s.position_slit,
             position_definition='No position morph; byte-identical archived installed source.',
             width_definition='Actual archived source nominal design thickness; no width map.',
             gap_definition='Source nominal vertical mouth clearance0.3native; exact named mouth values separately recorded.',
             source_geometry_identity=True,applied_coordinate_map='identity',
             core_planes_native_mm=s.core,core_gauge_physical_mm=float(np.ptp(s.core))*s.scale,
             neck_grip_gauge_material_contact_native_loading_unchanged=True,
             end_contributing_node_labels=s.end_contributing_ids,fixture_node_labels=s.fixture_ids,
             grip_node_labels={name:s.sets[name] for name in ['GRIP_BOTTOM','GRIP_TOP']},named_node_sets=s.sets,
             mouth_registration=regs,source_CAD_head_centers_native_mm=[r['head'] for r in s.regions],geometry=geo,
             source_material_and_protocol_blocks=[dict(keyword=h,data=d) for h,d in s.bs if gg.pc.keyword(h) in ['*material','*density','*hyperelastic','*solid section','*surface interaction','*friction','*surface behavior','*boundary','*dynamic','*amplitude','*fixed mass scaling']],
             QA=dict(source_hash_exact=True,source_geometry_identity=True,node_count=len(s.nodes),element_count=len(s.elements),minimum_area_ratio=1.,maximum_area_ratio=1.,
                     minimum_gauss_or_triangle_jacobian_native=min(s.j0.values()),nonpositive_jacobian_count=0,fixture_node_max_change_native_mm=0.,end_contributing_node_max_change_native_mm=0.),
             solver_status='Pure source geometry registration; actual backend/input/completion is registered separately by FEM coordinator.')
    gg.dump(path.parent/'pure_source_registration.json',row);rows.append(row)
gg.dump(H/'SOURCE_CONTROL_PURE_REGISTRATIONS.json',dict(cases=rows,control_count=5,
        qualification='Replaces cloned grid geometry fields in control metadata. No solve input or any100grid registration modified.',
        generator_sha256=gg.sha(__file__)))
print([(r['family'],r['W_physical_mm'],r['W_native_mm'],r['g0_physical_mm'],r['g0_native_mm']) for r in rows])
