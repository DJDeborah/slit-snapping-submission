from pathlib import Path
import json
import numpy as np
OUT=Path(__file__).resolve().parents[1]
DESIGNS={'A_uniform':('RLRLR',[20,35,50,65,80]),'B_short_ends':('RLRLR',[20,30,50,70,80]),'C_short_middle':('RLRLR',[20,40,50,60,80]),'D_one_flip':('RLLLR',[20,35,50,65,80]),'E_two_flip':('RRLLR',[20,35,50,65,80])}
def dump(path,obj):
 def clean(v):
  if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
  if isinstance(v,(list,tuple)):return [clean(x) for x in v]
  if isinstance(v,np.ndarray):return v.tolist()
  if isinstance(v,np.generic):return v.item()
  return v
 Path(path).write_text(json.dumps(clean(obj),indent=2,allow_nan=False),encoding='utf-8')
