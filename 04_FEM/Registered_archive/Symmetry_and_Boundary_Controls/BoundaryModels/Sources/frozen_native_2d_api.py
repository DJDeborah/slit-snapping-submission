"""Reusable fixed-installation, physical-mm native N5 CPS3 data API.

load_case(name) -> dictionary containing full fields and registration.
nearest_shortening(name_or_case, value_mm) -> actual saved frame, no interpolation.
section(name_or_case, frame) -> full physical xy and boundary segments.
"""
from pathlib import Path
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
CASES={'s6':'IMG_4071','staggered6':'IMG_4070','s24':'IMG_4072','s10':'IMG_4069','span12':'IMG_4068'}
def add_fixed_pair_observables(out):
 """Initial-material lip IDs are retained even if current y order exchanges."""
 mouth=out['mouth_xy_mm'];out['g3_mouth_distance_mm']=np.linalg.norm(mouth[:,2,1]-mouth[:,2,0],axis=-1)
 out['d24_free_corner_distance_mm']=np.linalg.norm(mouth[:,1,1]-mouth[:,3,0],axis=-1)
 out['d24_free_corner_node_indices']=np.array([out['mouth_node_indices'][1,1],out['mouth_node_indices'][3,0]])
 out['d24_free_corner_xy_mm']=np.stack([mouth[:,1,1],mouth[:,3,0]],axis=1)
 return out
def load_case(name):
 with np.load(ROOT/'Data'/f'{name}_native_2d_installed.npz') as z:out={k:z[k] for k in z.files}
 out['registration']=json.loads((ROOT/'Data'/f'{name}_source_registration.json').read_text(encoding='utf-8'))
 out['case']=name;out['video']=CASES[name]
 return add_fixed_pair_observables(out)
def load_stationary(name):
 """Independent analytic-energy 2D-element stationary model, not native Abaqus.

 Run export_stationary_2d.py again for a fresh snapshot while solving.
 """
 with np.load(ROOT/'Data'/f'{name}_stationary_2d_installed.npz') as z:out={k:z[k] for k in z.files}
 folder=(ROOT/'StationaryCoarse'/name) if (ROOT/'StationaryCoarse'/name/'states.npz').exists() else ROOT/'Stationary'/name
 out['registration']=json.loads((folder/'registration.json').read_text(encoding='utf-8'))
 out['case']=name;out['video']=CASES[name]
 return add_fixed_pair_observables(out)
def nearest_shortening(case,U_mm):
 c=load_case(case) if isinstance(case,str) else case
 return int(np.argmin(abs(c['core_shortening_mm']-U_mm)))
def section(case,frame):
 c=load_case(case) if isinstance(case,str) else case
 return c['xy_mm'][frame],c['xy_mm'][frame,c['boundary_edges']]
