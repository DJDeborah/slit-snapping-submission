from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_controlled import Model,params,OUT,DESIGNS,dump
result={}
for name in DESIGNS:
 variants={}
 for h in [2.,1.2]:
  m=Model(params(name,h));u=np.zeros(m.ndof);a=m.evaluate(u);v=m.condensed(u,a);v.update(nodes=len(m.X),elements=len(m.C),residual=float(max(abs(a['gradient'][m.free]))));variants[str(h)]=v
 coarse=np.array(variants['2.0']['normalized_relaxed_coupling']);fine=np.array(variants['1.2']['normalized_relaxed_coupling'])
 result[name]=dict(variants=variants,max_normalized_entry_change=float(abs(fine-coarse).max()),S2_S4_coarse=float(coarse[1,3]),S2_S4_fine=float(fine[1,3]))
 dump(OUT/'initial_coupling_mesh_audit.json',result);print(name,result[name]['max_normalized_entry_change'],result[name]['S2_S4_fine'],flush=True)
