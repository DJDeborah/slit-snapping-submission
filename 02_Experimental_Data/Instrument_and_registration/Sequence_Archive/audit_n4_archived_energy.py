from pathlib import Path
import csv,json
import numpy as np

root=Path(__file__).resolve().parent
reg=json.loads((root/'FEM_N4/N4_NATIVE_NODE_REGISTRATION.json').read_text())['cases'];out=[]
for c in reg:
 p=Path(c['odb']).parent/'postprocess/energy_history.csv';rows=list(csv.DictReader(p.open()));ie=np.array([float(x['ALLIE_unit_depth']) for x in rows]);ke=np.array([float(x['ALLKE_unit_depth']) for x in rows]);ae=np.array([float(x['ALLAE_unit_depth']) for x in rows]);wk=np.array([float(x['ALLWK_unit_depth']) for x in rows]);et=np.array([float(x['ETOTAL_unit_depth']) for x in rows]);active=abs(ie)>.01*max(abs(ie))
 out.append(dict(case_id=c['case_id'],job=c['job'],source_energy_csv=str(p),energy_samples=len(rows),IE_peak_abs_native=max(abs(ie)),KE_over_absIE_max_after_1pctIE=max(abs(ke[active]/ie[active])),KE_over_absIE_final=abs(ke[-1]/ie[-1]),AE_over_absIE_max_after_1pctIE=max(abs(ae[active]/ie[active])),ETOTAL_drift_over_max_abs_work=(max(et)-min(et))/max(abs(wk)),fraction_negative_IE=float(np.mean(ie<0)),interpretation='Archive energy screen only. Dynamic peaks/oscillations are not equilibrium stability certificates; no physical loading-rate equivalence or explicit re-solve.'))
with (root/'FEM_N4/N4_ARCHIVE_ENERGY_AUDIT.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,list(out[0]));w.writeheader();w.writerows(out)
(root/'FEM_N4/N4_ARCHIVE_ENERGY_AUDIT.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps([dict(job=x['job'],max_KE_IE=round(x['KE_over_absIE_max_after_1pctIE'],3),final_KE_IE=round(x['KE_over_absIE_final'],4)) for x in out]))
