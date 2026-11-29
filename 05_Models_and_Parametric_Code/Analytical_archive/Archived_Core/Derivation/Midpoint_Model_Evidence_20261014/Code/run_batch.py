from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import sys,json
from ablation import run,ROOT

if __name__=='__main__':
 jobs=[(case,variant,.1) for case in ['RL_T8_B8','RR_T8_B8','RR_T2_B4','EXP_RR_TcBr','EXP_RR_TrBc'] for variant in ['full','rotation_slaved','one_element','straight'] if not (ROOT/'Data'/f'{case}_{variant}_h0.1.json').exists()]
 with ProcessPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(run,*j):j for j in jobs}
  for f in as_completed(futures):
   try:r=f.result();print('DONE',futures[f],r['status'],flush=True)
   except Exception as e:print('FAILED',futures[f],repr(e),flush=True)
