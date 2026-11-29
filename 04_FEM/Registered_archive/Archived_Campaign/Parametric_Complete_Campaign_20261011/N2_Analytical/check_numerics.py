from pathlib import Path
import registered_beam as b
import numpy as np,pandas as pd
from run_campaign import finite
HERE=b.HERE
CHECKS=[('N2_RR_W12_G0p03_P0','h0.1_q16','step halving'),('N2_RL_W8_G0p03_P0','h0.1_q16','step halving'),
        ('N2_RL_W8_G0p03_P0','h0.2_q32','quadrature doubling'),('N2_RR_W10_G0p03_Pm10','h0.2_q32','quadrature doubling')]
rows=[]
for cid,alt,kind in CHECKS:
    p=HERE/'Results'/cid/alt/'result.json';p0=HERE/'Results'/cid/'h0.2_q16/result.json'
    if not p.exists():rows.append(dict(case_id=cid,check=kind,status='pending'));continue
    a=b.read(p0);c=b.read(p);ma=a.get('metrics',{});mc=c.get('metrics',{})
    row=dict(case_id=cid,check=kind,status_a=a['status'],status_b=c['status'],opening_word_a=ma.get('opening_word'),opening_word_b=mc.get('opening_word'),
        finite_word_a=ma.get('finite_trigger_word'),finite_word_b=mc.get('finite_trigger_word'),finite_count_a=ma.get('finite_count'),finite_count_b=mc.get('finite_count'),
        first_finite_U_a=ma.get('first_finite_U_mm'),first_finite_U_b=mc.get('first_finite_U_mm'),
        unbracketed_a=a.get('audit',{}).get('unbracketed_transitions'),unbracketed_b=c.get('audit',{}).get('unbracketed_transitions'))
    ea=[e['U_event_mm'] for e in a.get('certificates',[]) if finite(e)];ec=[e['U_event_mm'] for e in c.get('certificates',[]) if finite(e)]
    row['max_finite_event_U_change_mm']=float(max(abs(np.array(ea)-np.array(ec)))) if len(ea)==len(ec) and ea else (0. if not ea and not ec else None)
    da=pd.read_csv(a['branch_path']);dc=pd.read_csv(c['branch_path']);us=np.linspace(.5,min(da.U.max(),dc.U.max())-.5,100)
    us=np.array([u for u in us if all(abs(u-ev)>.4 for ev in ea+ec)])
    dif={}
    for key in ('A1','A2','x1','x2','reaction_model'):
        dif[key]=float(np.max(abs(np.interp(us,da.U,da[key])-np.interp(us,dc.U,dc[key])))) if len(us) else None
    row['regular_path_max_difference']=dif
    row['status']='pass' if a['status']==c['status']=='complete' and row['opening_word_a']==row['opening_word_b'] and row['finite_word_a']==row['finite_word_b'] and (row['max_finite_event_U_change_mm'] is not None and row['max_finite_event_U_change_mm']<.01) else 'uncertain'
    # The continuation audit remains a separate uncertainty even if two step
    # sizes select the same sequence; no match hides an unbracketed transition.
    row['continuation_audit_qualified']=bool(row['unbracketed_a'] or row['unbracketed_b'])
    rows.append(row)
b.dump(HERE/'NUMERICAL_CONVERGENCE_QA.json',dict(checks=rows,scope='Selected boundary / multiple-event / shifted cells only. Equal event words do not certify all metastable branches or attraction basins.',tolerance_finite_event_U_mm=.01))
print(b.json.dumps(b.clean(rows),indent=2))
