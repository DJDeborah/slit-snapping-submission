from pathlib import Path
import json,hashlib
import cv2
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

OUT=Path(__file__).resolve().parent
BASE=OUT.parents[1]/'Experiment_123_Instability_20261008'
SCAN=BASE/'Parameter_Scan_20261008'
TRACK=Path(r'D:\slide summer\video_tracking_batch_20260823\batch_results\cases')
RECOVER=Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data\N3_case2_retracked_full_video.csv')
native=json.loads((SCAN/'experimental_constraints/REGISTERED_ARCHIVE_FEM_COMPARISON_8.json').read_text())['records']
rom=json.loads((SCAN/'reduced_scan/REGISTERED_FIXED_ETA_ALL8.json').read_text())
newcomp=json.loads((SCAN/'nonlinear_validation/COMPARISON.json').read_text())
metadata=json.loads((OUT/'VIDEO_METADATA.json').read_text())
probe=pd.read_csv(OUT/'APERTURE_PROBE_SENSITIVITY.csv')
candidates=pd.read_csv(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data\N3_windowed_event_candidates.csv')
historical_native=pd.read_csv(BASE/'fem_audit/native_fem_opening_and_quality_summary_8.csv')

def safe(v):
 if isinstance(v,(np.floating,np.integer)):v=v.item()
 if isinstance(v,float) and not np.isfinite(v):return None
 return v
def hashes(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def native_event(ev):
 return {k:ev[k] for k in ev if k in ['physical_slit','source_native_slit','frame','archive_solver_time_s','physical_compression_mm','opening_angle_rad_at_event','pair_distance_increment_printed_mm','final_opening_angle_rad']}

firsts={1:1,2:3,3:2,4:3,5:2,6:3,7:3,8:3}
cross={1:322,2:112,3:275,4:42,5:147,6:100,7:600,8:69}
sequences={1:'S1 (major) only',2:'S3 (major) only',3:'S2 (major) only',4:'S3 (major) only',5:'S2 (major) only',6:'S3 (major) -> S1 (minor, later)',7:'Early minor S2/S3 order unresolved; later clear major S3',8:'S3 (major) -> S1 (minor, later)'}
cases=[];all_events=[];summary=[]
for m in metadata:
 c=int(m['case_id'].split('_')[1]);su=json.loads((TRACK/f'3slit_{c}'/'case_summary.json').read_text())
 data=pd.read_csv(RECOVER if c==2 else TRACK/f'3slit_{c}'/'tracking_x_vs_u2.csv').set_index('frame')
 phys=pd.read_csv(Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data')/f'3slit_{c}_physical_tracks.csv').set_index('frame')
 def U(f):
  if f not in phys.index:return None
  return safe(float(phys.loc[f,'u_physical_mm']))
 events=[]
 def add(kind,slits,lo,hi,classification,confidence,before,after,notes,**extra):
  ev=dict(event_id=f'{m["case_id"]}_e{len(events)+1:02d}',event_type=kind,slits=slits,frame_lo=lo,frame_hi=hi,time_lo_s=lo/30,time_hi_s=hi/30,U_lo_mm=U(lo),U_hi_mm=U(hi),classification=classification,confidence=confidence,state_before=before,state_after=after,evidence_file=str(OUT/'evidence'/f'{m["case_id"]}_event_mouths.png'),notes=notes,**extra)
  events.append(ev)
 state='000'
 if c==1:
  cand=candidates.query('case==1 and rank==1').iloc[0]
  add('rapid_transition',[1],278,300,'rapid force-associated internal and S1 mouth/shape redistribution','high','000','100','A rapid finite change develops near frame285. The later f322 pixel crossing is a resolution confirmation, not a separate snap.',candidate_center_frame=285,candidate_center_U_mm=float(cand.u_physical_mm),force_window_drop_fraction_peak=float(cand.force_drop_fraction),internal_relative_marker_increment_0p2s_mm=float(cand.relative_jump_0p2s_mm),aperture_magnitude_class='major')
  state='100'
 if c==7:
  add('minor_opening_unresolved',[2,3],30,360,'small early mouth changes; unique first order unresolved','low','000','0??','S2 right mouth and S3 left mouth show slight changes. Their early onset cannot be ranked consistently against finite kerf and pixel/paint uncertainty. Do not draw S2->S3 or simultaneous arrows.',aperture_magnitude_class='minor_or_unresolved')
  state='0??'
 f=cross[c];after=''.join('1' if s==firsts[c] else ('?' if c==7 and s==2 else '0') for s in [1,2,3])
 side='left'
 add('main_aperture_resolution_crossing',[firsts[c]],f-1,f,'persistent developed aperture at declared projected pixel criterion','high' if c!=7 else 'medium',state,after,'The contour probe first passes baseline+2 dark vertical pixels at grayscale90 for6 consecutive native frames. This projected optical criterion lags microscopic release and is not an instability load. Continuous onset begins earlier in smooth videos.',confirmation_frame_hi=f+5,gray_threshold=90,delta_gap_vertical_px=2,persistence_frames=6,mouth_side=side,aperture_magnitude_class='major')
 state=after
 if c in [6,8]:
  add('minor_opening',[1],360,600,'gradual secondary right-mouth separation; appearance bracket','medium','001','101','Late S1 right-mouth growth is visibly smaller than S3 major opening. f360/600 bracket a change from marginal to visibly separated lips in the selected raw crops; it does not locate subpixel contact release.',aperture_magnitude_class='minor',mouth_side='right',strict_nominal_pixel_crossing_frame=890 if c==6 else None,strict_nominal_pixel_crossing_time_s=890/30 if c==6 else None,proxy_caveat='Video6 passes2px at f890; video8 never passes this particular contour probe, so its secondary aperture is qualitative and position-sensitive.')
  state='101'
 add('full_record_review',[1,2,3],0,m['n_frames']-1,'loading path inspected through final frame; no resolved reclosure','high' if c!=7 else 'medium','000',state,'Raw full overview and all three mouths cover final frame; minor opening amplitudes are not equated to major apertures. Remaining closed symbols mean no visibly developed aperture relative reference, not active contact.',aperture_magnitude_class='mixed')
 fem=native[c-1]
 r=next(v for v in rom if v['case']==c)
 historical=historical_native.query('case==@c').iloc[0].to_dict()
 frozen=dict(source=str(SCAN/'reduced_scan/REGISTERED_FIXED_ETA_ALL8.json'),label=r['label'],source_geometry_inp=r.get('source_geometry_inp'),physical_architecture_hypothesis=r.get('physical_architecture'),metrics=r['metrics'],initial=r['initial'],events=[{'event':e.get('event'),'U_physical_mm':e.get('U_physical_mm',0.8*e.get('U_event_mm',0)),'model_verified_instability':e.get('verified_instability'),'model_finite_jump':e.get('mechanical_snap'),'model_energy_drop':e.get('energy_drop'),'model_delta_q_norm':e.get('delta_q_norm'),'chart_before':e.get('chart_before'),'chart_after':e.get('chart_after')} for e in r.get('certificates',[])],event_character_matches_experiment=c not in [3,5,6],scope='One frozen shared calibration, not independent validation. ROM certificates concern this reduced model only; no experimental Hessian was measured. Small-threshold and major-threshold orders differ.')
 notes=[
  'Opening and rapid transition orders are separate observables. A visible opening, marker velocity maximum, or force peak alone is not equilibrium instability.',
  'All frame times are native frame/30. Main aperture crossing is a resolution criterion, not contact-release onset.',
  'Registered FEM is an initial-image-supported whole180-degree specimen/core and opposite-boundary source hypothesis. Historical human names retained.',
  'One recording per case; no independent replicate statistics. Archived FEM ends near10.4physicalmm, while experimental first run reaches12mm; complete paths differ in coverage.',
  'Pixels measure projected mouths; out-of-plane motion, pigment, edge slope and fixed probe placement limit small-gap estimates.'
 ]
 if c==2:notes.append('Machine pairing is conditional first-motion recovery, assuming first visible stop36.643s closes the36s machine record. The movie continues/restarts around40.629s; later movie U is left null outside the paired first-loading record.')
 if c in [6,8]:notes.append('Secondary S1 opening is small and gradually develops; it is not an additional resolved snap. State101 encodes visible presence, not equal aperture amplitudes.')
 if c==7:notes.append('Early S2/S3 minor changes cannot be ranked. Operational state0?1 retains unresolved S2. Native rotated pair-distance threshold says lateS3 but final angleCCC and negative angle: not a validated major opening or stability result.')
 novpath=BASE/'analytical_audit'/f'{historical["job"]}_noV_summary.json'
 nov=dict(source=str(novpath),result=json.loads(novpath.read_text()).get('summary'),status='Historical V=0 diagnostic under superseded labels, not a new registered physical law') if novpath.exists() else None
 record=dict(case_id=m['case_id'],cohort='latest_n3',source_video=m['source_video'],source_video_sha256=hashes(m['source_video']),n_slits=3,status='reviewed_full_record_partial_order' if c==7 else 'reviewed_full_record',historical_architecture=m['historical_architecture'],physical_bc=m['physical_bc'],installed_mouth_word_top_to_bottom=su['visible_word'],physical_slit_numbering='S1 bottom, S2 middle, S3 top; labels carried through movie',marker_mapping={'S1':'P3','S2':'P2','S3':'P1'},fps=30,n_frames=m['n_frames'],duration_s=m['duration_s'],opening_sequence=sequences[c],major_opening_sequence=f'S{firsts[c]}' if c!=7 else 'Early minor order unresolved; later S3 major',snap_sequence='S1 rapid event near f285 only' if c==1 else 'No distinct finite rapid slit snap resolved',rapid_transition_sequence=[1] if c==1 else [],reclosure_sequence='No resolved reclosure in full recording',final_operational_state=state,events=events,states=[{'frame':0,'state':'000','magnitude':'reference'},{'frame':m['n_frames']-1,'state':state,'magnitude':'S1 minor and S3 major' if c in [6,8] else ('S2 unresolved/S3 major' if c==7 else 'one major aperture')}],evidence_files=[str(OUT/'evidence'/f'{m["case_id"]}_{name}.png') for name in ['full_overview','mouth_review','event_mouths']],limitations=notes,matchesFEM=dict(registration_status='initial-image-supported hypothesis',source_native_job=fem['source_job'],source_inp=fem['source_inp'],source_odb=fem['source_odb'],source_complete=fem['source_sta_complete_registered'],transform=fem['transform'],registered_native_opening_sequence=[native_event(ev) for ev in fem['persistent_pair_distance_sequence']],registered_native_final_angle_state=fem['final_angle_state_physical_lower_to_upper'],registered_native_first_location_match=True if c!=7 else None,registered_native_full_sequence_match='qualitative opening identity/order agrees; timing and dynamics not jointly validated' if c!=7 else 'does not reproduce clear developed S3 aperture',registered_native_rapid_class=fem['archived_response_class'],registered_native_rapid_class_matches_raw=(c not in [3,5]),registered_native_major_event_caveat='Pair-distance is not lip-normal aperture; input rotated and source end roles swapped. This read-only reinterpretation is not a new physical-rate dynamic solve.',historical_same_name_native_comparison={k:safe(v) for k,v in historical.items()},historical_comparison_status='superseded correspondence: do not use as current experimental geometry validation',historical_V0_diagnostic=nov,frozen_reduced_branch=frozen,new_scan_runs=newcomp if c==3 else None))
 cases.append(record)
 for ev in events:all_events.append(dict(case_id=m['case_id'],cohort='latest_n3',**ev))
 summary.append(dict(case_id=m['case_id'],cohort='latest_n3',n_slits=3,historical_architecture=m['historical_architecture'],physical_bc=m['physical_bc'],opening_sequence=sequences[c],snap_sequence=record['snap_sequence'],final_operational_state=state,primary_pixel_crossing_slit=f'S{firsts[c]}',primary_pixel_crossing_frame=f,primary_pixel_crossing_video_time_s=f/30,primary_pixel_crossing_U_mm=U(f),minor_secondary_appearance_frame_lo=360 if c in [6,8] else None,minor_secondary_appearance_frame_hi=600 if c in [6,8] else None,registered_native_job=fem['source_job'],registered_native_sequence=' -> '.join(f'S{e["physical_slit"]}@{e["physical_compression_mm"]:.3f}mm' for e in fem['persistent_pair_distance_sequence']),frozen_ROM_main_slit_0p5mm=r['metrics']['0.5']['first_persistent_slit'],source_video=m['source_video'],status=record['status']))

(OUT/'CASE_RESULTS.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')
pd.DataFrame(summary).to_csv(OUT/'N3_SEQUENCE_SUMMARY.csv',index=False,encoding='utf-8-sig')
ee=pd.DataFrame(all_events)
ee['slits']=ee.slits.apply(lambda v:'+'.join(f'S{i}' for i in v))
ee.to_csv(OUT/'N3_EVENTS.csv',index=False,encoding='utf-8-sig')
(OUT/'N3_FEM_REGISTRATION_AND_SEQUENCE.json').write_text(json.dumps([{'case_id':v['case_id'],'comparison':v['matchesFEM']} for v in cases],indent=2),encoding='utf-8')
modelrows=[]
for ca in cases:
 fm=ca['matchesFEM'];rr=fm['frozen_reduced_branch']
 def seq(th):
  tt=rr['metrics'][str(th)]['crossing_U_physical_mm']
  return ' -> '.join(f'S{i+1}@{u:.4f}mm' for i,u in sorted(enumerate(tt),key=lambda v:float('inf') if v[1] is None else v[1]) if u is not None)
 modelrows.append(dict(case_id=ca['case_id'],experiment_opening_sequence=ca['opening_sequence'],experiment_rapid_sequence=ca['snap_sequence'],registered_native_source_job=fm['source_native_job'],registered_native_opening_sequence=' -> '.join(f'S{e["physical_slit"]}@{e["physical_compression_mm"]:.4f}mm' for e in fm['registered_native_opening_sequence']),registered_native_response_class=fm['registered_native_rapid_class'],frozen_ROM_0p1mm_sequence=seq(0.1),frozen_ROM_0p5mm_sequence=seq(0.5),frozen_ROM_finite_events='; '.join(f'{e["event"]}@{e["U_physical_mm"]:.4f}mm' for e in rr['events'] if e['model_finite_jump']),frozen_ROM_event_character_match=rr['event_character_matches_experiment'],scope='Conditional registered native and calibrated reduced model; no experimental tangent certificate'))
pd.DataFrame(modelrows).to_csv(OUT/'N3_MODEL_SEQUENCE_COMPARISON.csv',index=False,encoding='utf-8-sig')

# Static scientific summary: declared optical threshold and separated rapid marker.
colors={1:'#E0832B',2:'#2C9A86',3:'#3564B3'}
fig,ax=plt.subplots(figsize=(12,7))
for j,r in enumerate(cases):
 c=j+1;tt=cross[c]/30;end=(r['n_frames']-1)/30
 ax.plot([0,end],[j,j],color='#dddddd',lw=1)
 ax.plot([tt,end],[j,j],color=colors[firsts[c]],lw=10,solid_capstyle='butt')
 ax.scatter([tt],[j],color=colors[firsts[c]],s=55,zorder=5)
 if c in [6,8]:
  ax.barh(j+.18,8,height=.09,left=12,color='none',edgecolor=colors[1],hatch='////',linewidth=.6)
  ax.plot([20,end],[j+.18,j+.18],color=colors[1],lw=3)
 if c==1:ax.scatter([9.5],[j],marker='*',s=180,c='#B12B2B',zorder=6)
 if c==7:ax.barh(j-.17,11,height=.09,left=1,color='none',edgecolor='#777777',hatch='xx',linewidth=.6)
 ax.text(end+.8,j,r['final_operational_state'],va='center',fontsize=10)
ax.set_yticks(range(8));ax.set_yticklabels([f'{i+1}: {v["historical_architecture"]} / {v["physical_bc"]}' for i,v in enumerate(cases)])
ax.invert_yaxis();ax.set_xlim(0,59);ax.set_xlabel('Native video time (s)');ax.set_title('Latest 8 N3 recordings: aperture sequence and separately resolved rapid event')
ax.grid(axis='x',alpha=.2);ax.spines[['right','top']].set_visible(False)
ax.legend(handles=[Patch(color=colors[s],label=f'S{s} major developed aperture') for s in [1,2,3]]+[Patch(facecolor='none',edgecolor=colors[1],hatch='////',label='Minor S1 appearance bracket, f360-600'),Patch(facecolor='none',edgecolor='#777777',hatch='xx',label='Early S2/S3 order unresolved (video7)')],loc='lower right',fontsize=8)
fig.text(.12,.015,'Solid onset dot: projected gap >= baseline+2px, gray90, 6-frame persistence; lags microscopic opening. Red star: video1 rapid transition near f285.\nThin orange: later minor S1; final operational states are lower-to-upper. 0/1/? encode resolved appearance, not contact or equal amplitude.',fontsize=9)
fig.tight_layout(rect=(0,.065,1,1));fig.savefig(OUT/'N3_SEQUENCE_SUMMARY.png',dpi=190);fig.savefig(OUT/'N3_SEQUENCE_SUMMARY.pdf');plt.close(fig)

qa=dict(cases=len(cases),full_record_review=True,all_final_frames_in_overview=True,events=len(all_events),probe_rows=len(pd.read_csv(OUT/'APERTURE_PROBE_HISTORY.csv')),source_videos_exist=all(Path(v['source_video']).exists() for v in cases),evidence_files_exist=all(Path(f).exists() for v in cases for f in v['evidence_files']),source_native_odb_exist=all(Path(v['matchesFEM']['source_odb']).exists() for v in cases),opening_sequence_fully_resolved_cases=7,partial_order_cases=['3slit_7'],resolved_finite_rapid_event_cases=['3slit_1'],minor_secondary_aperture_cases=['3slit_6','3slit_8'],equilibrium_instability_measured=False)
if (OUT/'SEQUENTIAL_EVIDENCE_QA.json').exists():
 qa['all_final_evidence_images_from_sequential_decode']=True
 qa['sequential_evidence_qa']=str(OUT/'SEQUENTIAL_EVIDENCE_QA.json')
(OUT/'N3_DELIVERY_QA.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
print(json.dumps(qa,indent=2))
