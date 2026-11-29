from pathlib import Path
import sys, shutil, json
sys.path.insert(0,r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\python_packages')
sys.stdout.reconfigure(encoding='utf-8');sys.dont_write_bytecode=True
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
S=Path(r'H:\OneDriveTemp\D2\Research\slide6\slit snapping writing\Data and codes\Si\coarse_kink_xy_snap_map_20260717')
D=O/'Data/kink_original';D.mkdir(exist_ok=True)
for p in list(S.glob('*.py'))+list((S/'tables').glob('*')):
 if p.is_file(): shutil.copy2(p,D/p.name)
sys.path.insert(0,str(D));from asymmetric_reduced_model import Params,closed_continuation_free_vertical
import numpy as np,pandas as pd
rows=[]
for y in np.unique(np.r_[np.arange(-20,25.01,1),22.5,24.5]):
 df,ss=closed_continuation_free_vertical('height',Params(lx=4.374433/50,kink_y_ratio=y/100),eps_max=.12,n=241)
 rows.append({'y_k':y,'epsilon':ss['switch_eps_closed_gtheta'],'ok_steps':int(df.ok.sum())})
 print(y,rows[-1]['epsilon'],flush=True)
pd.DataFrame(rows).to_csv(O/'Data/kink_height_recomputed.csv',index=False)
print('HEIGHT_SWEEP_COMPLETE',flush=True)

