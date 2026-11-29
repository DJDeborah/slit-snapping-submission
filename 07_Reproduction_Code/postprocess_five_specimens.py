"""Re-export the five native machine tests and validate their plotted channels."""
from pathlib import Path
import csv,json,argparse
import numpy as np
from openpyxl import load_workbook
P=Path(__file__).resolve().parent.parent
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'_tmp/reproduced_five_specimens');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
w=load_workbook(P/'02_Experimental_Data/Five_slit_machine/2026-10-27.xlsx',read_only=True,data_only=True)
values=list(w.active.values);results=[]
for i,test in enumerate([1178,1180,1181,1182,1183],1):
 data=np.array([[r[2],r[4],r[3]] for r in values[1:] if r[1]==test],float)
 source=P/f'02_Experimental_Data/Plotted_channels/Sample{i}_Machine_PU.csv'
 with source.open(encoding='utf-8-sig') as f:ref=list(csv.DictReader(f))
 keys=['machine_time_s','Ujaw_mm','P_global_N'];expected=np.array([[float(r[k]) for k in keys] for r in ref])
 assert data.shape==expected.shape and np.allclose(data,expected,rtol=0,atol=1e-10)
 target=a.out/f'Sample{i}_from_machine_test_{test}.csv'
 with target.open('w',encoding='utf8',newline='') as f:writer=csv.writer(f);writer.writerow(keys);writer.writerows(data.tolist())
 results.append(dict(specimen=i,machine_test=test,rows=len(data),max_abs_difference=float(np.max(np.abs(data-expected))),output=str(target)))
w.close();(a.out/'verification.json').write_text(json.dumps(results,indent=2),encoding='utf8');print(json.dumps(results,indent=2))
