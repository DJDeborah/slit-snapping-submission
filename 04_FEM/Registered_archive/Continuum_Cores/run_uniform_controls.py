from regular_continuum import *
import regular_continuum as rc
from curved_geometry import UniformModel,baseline
rc.Model=UniformModel
ROOT=Path(__file__).resolve().parent
for name,changes in [('STEP_FINE',{}),('MESH_FINE',{'mesh_h':1.1}),('PENALTY_DOUBLE',{'penalty':80.})]:
    p=baseline();p.update(max_strain=.04);p.update(changes)
    rc.run_case(p,ROOT/'Uniform_Controls'/name,steps=80)
