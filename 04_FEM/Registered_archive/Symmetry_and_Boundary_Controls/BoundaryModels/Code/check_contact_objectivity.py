"""Document old endpoint floating-point artifact and common corrected kernel."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
import numpy as np
from boundary_pose_solver import PoseModel,ActualModel,ROOT,rotation,dump,OLD,sha

def main():
 old=ActualModel('s10');new=PoseModel('s10');angles=[0.,1e-6,1e-4,.001,.01,.17]
 rows=[]
 for theta in angles:
  R=rotation(theta);u=(new.X@R.T-new.X).ravel();a=old.evaluate(u);b=new.evaluate(u)
  rows.append(dict(rotation_rad=theta,old_contact_energy_Nmm=a['contact_energy'],corrected_contact_energy_Nmm=b['contact_energy'],corrected_material_energy_Nmm=b['material_energy'],old_active_contact_samples=a['active_contact_samples'],corrected_active_contact_samples=b['active_contact_samples'],corrected_max_gradient_N=float(max(abs(b['gradient'])))))
 states=np.load(OLD/'StationaryCoarse/s10/states.npz')['U'];deformed=[]
 for k in [1,3]:
  u=states[k].ravel();a=new.evaluate(u)
  for theta in [.001,.17]:
   R=rotation(theta);v=((new.X+u.reshape(-1,2))@R.T+[1.2,-.7]-new.X).ravel();b=new.evaluate(v)
   gref=a['gradient'].reshape(-1,2)@R.T
   deformed.append(dict(old_saved_state_index=k,rotation_rad=theta,corrected_contact_energy_Nmm=a['contact_energy'],rotated_contact_energy_Nmm=b['contact_energy'],energy_difference_Nmm=b['energy']-a['energy'],gradient_covariance_max_error_N=float(max(abs(b['gradient']-gref.ravel())))))
 result=dict(rigid_reference_scans=rows,deformed_state_rotation_checks=deformed,fix='In the independent conservative local closest-segment kernel ONLY, classify a projection in [-1e-10,1+1e-10] as on-segment. The exact endpoint previously toggled to an interior-corner penetration branch due to roundoff; positive kerf was spuriously penalised after a rigid rotation.',old_source=OLD/'Sources/vendor_contact_solver.py',old_source_sha256=sha(OLD/'Sources/vendor_contact_solver.py'),corrected_source=ROOT/'Sources/contact_endpoint_tolerant.py',corrected_source_sha256=sha(ROOT/'Sources/contact_endpoint_tolerant.py'),both_boundary_modes_use_corrected_kernel=True,original_outputs_overwritten=False,new_result_scope='All new boundary-control runs use this common kernel. Numerical tolerances do not supply nonlocal contact or identify the real interface.',pass_rigid_reference=max(abs(r['corrected_contact_energy_Nmm'])for r in rows)<1e-10,pass_deformed_rotation=max(abs(r['energy_difference_Nmm'])for r in deformed)<1e-8 and max(r['gradient_covariance_max_error_N']for r in deformed)<1e-7)
 dump(ROOT/'QA/Contact_Endpoint_Objectivity_Repair.json',result);print(json.dumps(result,default=str,ensure_ascii=False))
if __name__=='__main__':main()
