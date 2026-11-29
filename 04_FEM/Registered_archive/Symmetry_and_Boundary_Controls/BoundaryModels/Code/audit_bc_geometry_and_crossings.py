"""Exact direct-STL/core registration and proper nonlocal boundary crossings.

The crossing definition is the prior PaperLogic screen scaled consistently to
printed-mm coordinates. No-crossing is a necessary screen, not convergence.
"""
from pathlib import Path
import sys,json,csv
sys.dont_write_bytecode=True
import numpy as np
from boundary_pose_solver import ROOT,OLD,sha,dump

def crossing_screen(X,e,xy,centers):
 # Source definition used orientation products<-1e-10 in100%source mm.
 # Printed60% coordinates scale an orientation product by0.6**4.
 threshold=1e-10*.6**4;local_radius=3.2*.6
 ij=np.stack(np.triu_indices(len(e),1),axis=1);ee=e[ij];shared=np.any(ee[:,0,:,None]==ee[:,1,None,:],axis=(1,2));ij=ij[~shared]
 a,b=xy[e[:,0]],xy[e[:,1]];i,j=ij.T
 bb=(np.maximum(np.minimum(a[i],b[i]),np.minimum(a[j],b[j]))<=np.minimum(np.maximum(a[i],b[i]),np.maximum(a[j],b[j]))+1e-8*.6).all(axis=1);i,j=i[bb],j[bb]
 cross=lambda u,v:u[:,0]*v[:,1]-u[:,1]*v[:,0]
 o1=cross(b[i]-a[i],a[j]-a[i]);o2=cross(b[i]-a[i],b[j]-a[i]);o3=cross(b[j]-a[j],a[i]-a[j]);o4=cross(b[j]-a[j],b[i]-a[j]);keep=(o1*o2<-threshold)&(o3*o4<-threshold);i,j=i[keep],j[keep]
 distances=np.max(abs(X[e,1,None]-np.array(centers)[None,None,:]),axis=1);reg=np.argmin(distances,axis=1);reg[np.min(distances,axis=1)>local_radius]=-1;local=(reg[i]>=0)&(reg[i]==reg[j])
 return dict(proper_boundary_crossing_count=len(i),proper_nonlocal_boundary_crossing_count=int((~local).sum()),crossed_edge_index_pairs=np.c_[i,j],nonlocal_crossed_edge_index_pairs=np.c_[i[~local],j[~local]],local_reference_radius_mm=local_radius,orientation_product_threshold_mm4=threshold)

def geometry():
 src=Path('F:/CodexOutputs/五样件截面与Snap过程核查/Geometry/Data/geometry_dimensions_compared.json');data=json.loads(src.read_text(encoding='utf-8-sig'));rows=[]
 for r in data['records']:
  case=r['case'];z=np.load(OLD/'Data'/f'{case}_native_2d_installed.npz');ids=z['mouth_node_indices'];kerf=np.linalg.norm(z['reference_xy_mm'][ids[:,1]]-z['reference_xy_mm'][ids[:,0]],axis=1);roots=[q for q in data['slit_roots']if q['case']==case]
  actual=Path(r['delivered_stl']);assert sha(actual)==r['delivered_stl_sha256']
  rows.append(dict(case=case,actual_direct_print_STL=actual,actual_STL_sha256=sha(actual),actual_STL_hash_rechecked=True,current_2D_mesh=OLD/'Data'/f'{case}_native_2d_installed.npz',current_mesh_sha256=sha(OLD/'Data'/f'{case}_native_2d_installed.npz'),current_mesh_initial_mouth_kerf_mm=kerf,actual_STL_kerf_at_x0_mm=[q['actual_STL']['kerf_at_x0_mm']for q in roots],actual_STL_round_root_fitted_radius_mm=[q['actual_STL']['root_radius_fit_mm']for q in roots],actual_source_INP_round_root_fitted_radius_mm=[q['actual_INP']['root_radius_fit_mm']for q in roots],actual_STL_cut_depth_mm=[q['actual_STL']['cut_depth_at_centerline_mm']for q in roots],actual_STL_residual_ligament_mm=[q['actual_STL']['horizontal_residual_ligament_mm']for q in roots],actual_STL_core_area_mm2=r['stl_core_area_mm2'],native_core_area_mm2=r['scaled_native_mesh_area_mm2'],core_symmetric_difference_area_mm2=r['core_symmetric_difference_area_mm2'],core_boundary_Hausdorff_mm=r['core_boundary_Hausdorff_mm'],STL_arc_vertices_per_root=roots[0]['actual_STL']['arc_vertex_count'],INP_arc_vertices_per_root=roots[0]['actual_INP']['arc_vertex_count'],stem_length_each_mm=r['printed_T_stem_length_each_mm'],stem_width_mm=r['printed_T_stem_width_mm'],shoulder_height_mm=r['printed_T_shoulder_height_each_mm'],shoulder_width_mm=r['printed_T_shoulder_width_mm']))
 dump(ROOT/'Data/Direct_STL_vs_Current_2D_Geometry_Check.json',dict(source_audit=src,source_audit_sha256=sha(src),cases=rows,result='The actual delivered DIRECT-print files, not molding files, match the current2D core kerf0.18mm, round-root radius0.12mm, centrelinecut6.42mm and residual ligament1.08mm at printed60%. Small arc polygonisation/float rounding differences are recorded. STL differs in full T stems/shoulders, which remain absent in current core-onlyBC tests. This does not measure deposited-bead/sub-nozzle as-printed kerf or a constitutive law.',scale=0.6,actual_jaw_band='Initial image shows no resolved exposed narrow stem segment. Insertion band/free stem length cannot be identified; do not interpret18mm as a fully free stem.'))
 return rows
def main():
 geometry();runs=[]
 for folder in (ROOT/'Runs').glob('*/*'):
  if not(folder/'states.npz').exists():continue
  z=np.load(folder/'states.npz');m=np.load(folder/'mesh.npz');curves=json.loads((folder/'curve.json').read_text(encoding='utf-8-sig'));centers=m['X'][m['mouth'],1].mean(axis=1);rows=[]
  for k,xy in enumerate(z['xy']):
   r=crossing_screen(m['X'],m['boundary_edges'],xy,centers);r.update(state=k,input_native_frame=curves[k]['input_native_frame'],Uend_mm=curves[k]['U'],current_chart_positive_LDL=curves[k]['positive_definite'],converged=curves[k]['converged']);rows.append(r)
  dump(folder/'proper_boundary_crossings.json',rows);runs.append(dict(case=folder.parent.name,mode=folder.name,states=len(rows),maximum_nonlocal_crossings=max(r['proper_nonlocal_boundary_crossing_count']for r in rows),first_nonlocal_crossing_state=next((r['state']for r in rows if r['proper_nonlocal_boundary_crossing_count']),None)))
 dump(ROOT/'QA/Nonlocal_Crossing_Screen_Registration.json',dict(definition='Prior PaperLogic proper-edge intersection screen: exclude shared nodes; require both orientation products<-1e-10*0.6**4 mm^4. Local iff both edges lie wholly within3.2*0.6mm reference axial distance of the SAME reference slit center. Others are nonlocal crossings.',source_definition='F:/CodexOutputs/五样件对称性与破缺/PaperLogic/Code/export_uniform_staggered_native.py',scope='A zero count is screening only; local penalty overlap, tangent contact admissibility, mesh/rate and actual experimental BVP remain separate.',runs=runs));print(runs,flush=True)
if __name__=='__main__':main()
