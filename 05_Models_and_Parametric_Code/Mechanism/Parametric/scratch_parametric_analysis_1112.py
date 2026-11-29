from pathlib import Path
import os,sys,json,shutil,hashlib,time
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
sys.dont_write_bytecode=True
import numpy as np,pandas as pd
R=Path(r'F:\codex-home%\visualizations\2026\11\11\01a1c9f3-af21-7a50-8b47-1bf91ab8136d\_tmp_main6')
O=R/'Analysis/Parametric';O.mkdir(parents=True,exist_ok=True)
C=Path(r'F:\CodexOutputs\日常小问题\Manuscript_Coherent_Reanalysis_20261109')
SRC=Path(r'F:\CodexOutputs\Slit_Geometry_Transition_Maps_20261103\five')
OLD=Path(r'F:\CodexOutputs\日常小问题\Six_Figures_Design_Response_Revision_20261104\_tmp\fig5')
sys.path.insert(0,str(C/'Code'));sys.path.insert(0,str(SRC))
import first_site_solver as fs
from adaptive_from_seated import run_adaptive,stable
beam=fs.beam
manifest=[]
for p in [C/'Data/common_results_resolved.json',C/'Data/common_refs.json',C/'Data/common_final_summary.json',OLD/'step_refinement_check.json',OLD/'summary.json',OLD/'boundary_cone_check.json',C/'Code/first_site_solver.py',SRC/'adaptive_from_seated.py']:
 dst=O/'Sources'/p.name;dst.parent.mkdir(exist_ok=True);shutil.copy2(p,dst);manifest.append(dict(source=str(p),copy=str(dst),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
D=json.loads((C/'Data/common_results_resolved.json').read_text());by={z['case_id']:z for z in D};refs=json.loads((C/'Data/common_refs.json').read_text())
states=[]
for cid in [4924,4990,5056]:
 cfg={k:by[cid][k] for k in ['case_id','arch','y2','y4','alpha_ratio','target']};cfg.update(step=.025,degree=6,quad=24,umax=18)
 z=fs.evaluate(cfg,keep=True);assert z['status']=='release';z['archive_Uc']=by[cid]['Uc'];z['difference_Uc']=z['Uc']-by[cid]['Uc'];states.append(z)
 print('REF',cid,z['first'],z['Uc'],z['difference_Uc'],flush=True)
(O/'common_examples_refined.json').write_text(json.dumps(beam.clean(states),indent=2),encoding='utf-8')
rows=[];summaries=[]
for y2 in [33.6,34.0,34.4,34.8,35.2,35.6,36.0]:
 for step in [.125,.0625]:
  case='extension_%g_%g'%(y2,step);beam.CASES[case]=((48+y2-59.2)/2,(y2+59.2-80)/2,0,'identity');m,g=beam.make(case,'uniform')
  tic=time.time()
  try:
   d,events,audit=run_adaptive(m,step=step/.8,umax=11/.8,verbose=False,allow_unbracketed=False)
   stem='y2_'+str(y2).replace('.','p')+'_step_'+str(step).replace('.','p')
   d.to_csv(O/(stem+'_path.csv'),index=False)
   summ=dict(y2_mm=y2,step_mm=step,events=[dict(U_mm=e['U_event_mm']*.8,event=e['event'],source=e['chart_before'],destination=e['chart_after'],force_drop_fraction=e['force_drop_fraction']) for e in events],audit=audit)
   branch=[]
   for rr in d.itertuples():
    q=np.fromstring(rr.q,sep=';');rec=m.solve_chart(q,rr.chart,rr.U)
    p=np.full(5,np.nan);j=0
    for i,c in enumerate(rr.chart):
     if c=='C':p[i]=-rec[0][m.N+2+j];j+=1
    P=rec[0][m.N+1]/m.scale_length_mm*beam.factors(m)[2]
    vals=dict(y2_mm=y2,step_mm=step,U_mm=rr.U*.8,chart=rr.chart,sample_role=rr.sample_role,reaction_N=P,min_curvature=rec[2],kkt=rec[3],feasible=bool(rec[4]),one_sided_stable=bool(stable(m,rec)),minimum_closed_moment=float(np.nanmin(p)),p2=p[1])
    rows.append(vals)
    if rr.chart=='CCOOC':branch.append(vals)
   if branch:
    a=next(e for e in summ['events'] if e['destination']=='CCOOC');b=next((e for e in summ['events'] if e['source']=='CCOOC'),None)
    inner=[r for r in branch if r['sample_role']=='regular']
    summ['stage']=dict(U_start_mm=a['U_mm'],U_end_mm=b['U_mm'] if b else 11.,duration_mm=(b['U_mm'] if b else 11.)-a['U_mm'],fully_bracketed=b is not None,interior_points=len(inner),min_curvature=min(r['min_curvature'] for r in inner),min_closed_moment=min(r['minimum_closed_moment'] for r in inner),force_range_N=[min(r['reaction_N'] for r in inner),max(r['reaction_N'] for r in inner)],all_feasible=all(r['feasible'] and r['one_sided_stable'] for r in inner))
   else:summ['stage']=None
   summaries.append(summ);print('PATH',y2,step,[(e['source'],e['destination'],round(e['U_mm'],6)) for e in summ['events']], 'sec',round(time.time()-tic,2),flush=True)
  except Exception as exc:
   summaries.append(dict(y2_mm=y2,step_mm=step,error=repr(exc)));print('ERROR',y2,step,repr(exc),flush=True)
  pd.DataFrame(rows).to_csv(O/'stage_extension_states.csv',index=False)
  (O/'stage_extension_summary.json').write_text(json.dumps(beam.clean(summaries),indent=2),encoding='utf-8')
checks=[]
for y2 in sorted(set(z['y2_mm'] for z in summaries)):
 pair=[z for z in summaries if z['y2_mm']==y2]
 if all('events' in z for z in pair):
  a,b=pair;sa=[(x['source'],x['destination']) for x in a['events']];sb=[(x['source'],x['destination']) for x in b['events']]
  if sa==sb:
   err=max([abs(x['U_mm']-y['U_mm']) for x,y in zip(a['events'],b['events'])],default=0.)
   checks.append(dict(y2_mm=y2,same_itinerary=True,max_event_U_difference_mm=err))
  else:checks.append(dict(y2_mm=y2,same_itinerary=False))
(O/'stage_extension_convergence.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
m=fs.make(dict(arch='RLRLR',y2=32.4,y4=49.2))
reg=dict(core_length_mm=80,nominal_width_mm=10,depth_mm=16,kerf_mm=beam.KERF,root_radius_mm=beam.RADIUS,ligament_mm=beam.LIGAMENT,local_parameters=beam.clean(m.params),reference_C10_MPa=.130872,reference_D1_inverse_MPa=.153846,reference_E_MPa=beam.factors(m)[0],boundary='Full-width core ends fixed in transverse translation and orientation; upper core shortening. No terminal necks or T-shoulders.',preparation='All-closed state solved at Ucore=4mm and required to be contact-admissible and stable. Numerical approach from U=0 uses the closed chart and does not establish a physical admissible virgin-to-seated route.',visualization='Finite-width reconstruction from beam centreline and section rotations; physical slit lip nodes superposed. Not a continuum finite-element field.')
(O/'model_registration.json').write_text(json.dumps(reg,indent=2),encoding='utf-8')
(O/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(__file__,O/Path(__file__).name)
print('DONE PARAMETRIC',len(rows),len(checks),flush=True)
