from concurrent.futures import ProcessPoolExecutor,as_completed
from ablation import *
if __name__=='__main__':
 jobs=[('RL_T8_B8',v,.05) for v in ['full','one_element','rotation_slaved','straight']]+[('RR_T2_B4',v,.05) for v in ['full','straight']]+[(c,'full_noV',.1) for c in ['RL_T8_B8','RR_T2_B4','EXP_RR_TrBc']]
 with ProcessPoolExecutor(max_workers=3) as pool:
  fs={pool.submit(run,*j):j for j in jobs}
  for f in as_completed(fs):
   try:print('DONE',fs[f],f.result()['status'],flush=True)
   except Exception as e:print('FAIL',fs[f],repr(e),flush=True)
