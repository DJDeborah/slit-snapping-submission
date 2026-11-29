"""Run in the package with Python 3, NumPy and openpyxl: python 09_Provenance/Previous_Archive_Indexes/reproduce.py"""
from pathlib import Path
import csv,json,sys,collections
import numpy as np
from openpyxl import load_workbook
P=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
def rows(path):
 with (P/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def read(path):
 path=path.replace('06_FEM/','04_FEM/').replace('07_Models/','05_Models_and_Parametric_Code/')
 return json.loads((P/path).read_text('utf-8-sig'))
source='02_Experimental_Data/Plotted_channels/';model='05_Models_and_Parametric_Code/'
r={}
workbook=load_workbook(P/'02_Experimental_Data/Five_slit_machine/2026-10-27.xlsx',read_only=True,data_only=True)
samples=list(workbook.active.values)[1:];machine={}
for i,test in enumerate([1178,1180,1181,1182,1183],1):
 raw=np.asarray([[v[2],v[4],v[3]] for v in samples if v[1]==test],dtype=float)
 plotted=np.asarray([[float(f[k]) for k in ['machine_time_s','Ujaw_mm','P_global_N']] for f in rows(source+'Sample%d_Machine_PU.csv'%i)])
 assert raw.shape==plotted.shape and np.allclose(raw,plotted,rtol=0,atol=1e-10)
 machine[i]=raw
r['five_native_workbook_rows_by_test']={test:len(machine[i]) for i,test in enumerate([1178,1180,1181,1182,1183],1)}
means=[];_,u,p=machine[5].T
for e in rows(source+'specimen5_means_recomputed.csv'):
 lo,hi=float(e['U_start']),float(e['U_end']);mask=(u>=lo-1e-10)&(u<=hi+1e-10)
 val=float(np.sum(np.diff(u[mask])*(p[mask][1:]+p[mask][:-1])/2)/(hi-lo));assert abs(val-float(e['mean_N']))<1e-9;means.append(val)
assert np.allclose(means,[.6114,.3076,.2095],atol=.00005);r['specimen5_stage_means_N']=means
obs=[e for e in rows(source+'verified_marker_observations.csv') if e['sample']=='3' and e['observer']=='M2']
pair=next((a,b) for a,b in zip(obs,obs[1:]) if float(a['marker_dx_mm'])<0<float(b['marker_dx_mm']))
r['specimen3_crossing']=[{k:float(e[k]) for k in ['native_frame','Ujaw_mm','marker_dx_mm']} for e in pair]
assert np.allclose([float(e['marker_dx_mm']) for e in pair],[-8.13,7.96],atol=.005)
m=read(model+'Figure_inputs/return_decomposition.json')
assert abs(m['delta_x_model_root_mm']+m['delta_x_relative_lip_mm']-m['delta_x_mouth_mm'])<1e-10 and abs(m['delta_A1']-.193)<.0005
r['RL_return']=m
result={}
for e in rows(source+'recovery_complete_effect_sizes.csv'):
 w=float(e['wT_mm'])
 if w not in [6.78125,8]:continue
 hist=rows(source+('RL_T6p78125_B8.csv' if w<7 else 'RL_T8_B8.csv'))
 for lab in ['2','3']:
  time=float(e['U'+lab+'_mm']);ind=np.argmin([abs(float(x['U'])-time) for x in hist])
  # The saved history includes two states at the same event. Check its raw reactions.
  near=[float(x['reaction_model']) for x in hist if abs(float(x['U'])-time)<1e-7]
  assert any(abs(a-float(e['P'+lab+'_pre']))<1e-9 for a in near)
 a,b,c=map(float,(e['P2_pre'],e['P2_post'],e['P3_pre']))
 out=100*(c-a)/a;assert abs((c-b)-(a-b)-(c-a))<1e-12;result[str(w)]=out
assert np.allclose([result['6.78125'],result['8.0']],[6.39,-9.80],atol=.005)
r['ROM_pre_event_force_change_percent']=result
fem=read(model+'Figure_inputs/key_FEM_results.json')
r['FEM_pre_release_force_change_percent']={k:100*(v['2']['last_contact_F_N']/v['1']['last_contact_F_N']-1) for k,v in fem.items() if '6.78125' in k and isinstance(v,dict) and '1' in v}
assert np.allclose(sorted(r['FEM_pre_release_force_change_percent'].values()),[-10.48,-10.45],atol=.006)
grid=rows('09_Provenance/Previous_Archive_Indexes/width_grid.csv');r['widths']=dict(collections.Counter(x['family'] for x in grid));assert sorted(r['widths'].values())==[289,289]
scan=read(model+'Mechanism/Parametric/Sources/common_results_resolved.json');cnt=collections.Counter(x['status'] for x in scan);assert cnt=={'release':4678,'no_event':412,'not_seated':10}
r['five_slit_scan']=dict(cnt);r['negative_feasible_curvature']=sum(x['kappa_cone']<0 for x in scan if x['status']=='release');assert r['negative_feasible_curvature']==3448
ext=rows(model+'Mechanism/Parametric/stage_extension_results.csv');assert len(ext)==7 and sum(x['stage_present']=='True' for x in ext)==4
r['stable_CCOOC_intervals_mm']={x['y2_mm']:float(x['duration_mm']) for x in ext if x['stage_present']=='True'}
c0={x['placement']:read(x['history']) for x in rows('09_Provenance/Previous_Archive_Indexes/C0_assemblies.csv')};assert len(c0)==16
modes=rows('02_Experimental_Data/Assembly_mapping/full16_transfer_map.csv')
res={};raw_diff={}
for row in modes:
 a,b=c0[row['case']],c0[row['source']]
 assert np.array_equal(a['compression_mm'],b['compression_mm'])
 top=np.array(a['reaction_N']);reference_top=np.array(b['reaction_N'])
 corresponding=np.array(a['bottom_reaction_N'] if row['end_swap']=='True' else a['reaction_N'])
 orbit=row['orbit'];res[orbit]=max(res.get(orbit,0),float(np.max(np.abs(reference_top-corresponding))))
 raw_diff[orbit]=max(raw_diff.get(orbit,0),float(np.max(np.abs(top-np.array(b['reaction_N'])))))
r['C0_max_matched_reaction_residual_N']=res;r['C0_max_raw_driven_reaction_difference_N']=raw_diff
assert abs(res['A']-7.94e-5)<.005e-5 and abs(res['B']-6.40e-4)<.005e-4
assert all(res[k]<1e-9 for k in ['C','D','E','F'])
print(json.dumps(r,indent=2,ensure_ascii=False))

