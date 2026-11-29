import json,csv
from pathlib import Path
BASE=Path(__file__).resolve().parent
MAT=Path(r'F:\codex\2026-09-14\create-an-image-of\outputs\Experiment_Revision_2026-09-16\Materials')
registry=list(csv.DictReader((MAT/'09_Cohort_audit/COHORT_REGISTRY_50.csv').open(encoding='utf-8-sig')))[26:]
inv={r['case_id']:r for r in json.loads((BASE/'VIDEO_INVENTORY.json').read_text())}
screen={r['case_id']:r for r in json.loads((BASE/'TEMPORAL_SCREEN.json').read_text())}
anchors=json.loads((MAT/'07_Earlier_multislit/Three_slit_architecture_mapping/N3_CC_ANCHOR_MAPPING_AND_ELIGIBILITY.json').read_text())['mappings']
anchor={r['legacy_video_id']:r for r in anchors}
# Aperture identities are physical initial mounted bottom-to-top. Broad continuous
# event brackets describe resolved development, not the mathematical loss of contact.
specs={
'EXP_RL_TcBr':(2,'S1 -> S2','00 -> 10 -> 11',[],[(1,79,158,'opening','00','10'),(2,316,474,'opening','10','11')],[], 'Lower opening precedes later upper growth; both remain developed to the end.'),
'EXP_RR_TcBr':(2,'S1 only resolved','00 -> 10',[],[(1,74,148,'opening','00','10')],[], 'Lower mouth develops; upper lips remain visually close despite carrier rotation.'),
'EXP_RL_TrBc':(2,'S1 only resolved','00 -> 10',[],[(1,301,402,'opening','00','10')],[], 'Lower mouth develops and persists; upper slit has no resolved developed mouth.'),
'EXP_RR_TrBc':(2,'S1 -> S2, with S1 reclosure','00 -> 10 -> 01',['S2 opening / S1 reclosure'],[(1,146,292,'opening','00','10'),([1,2],301,307,'rapid_redistribution','10','01')],[], 'A lower-open state precedes a rapid switch to upper-open/lower-reclosed. Any transient two-open intermediate is not resolved here.'),
's1':(2,'S2 initially open; S2 amplifies; S1 unresolved','01 -> 01',[],[(2,0,406,'amplification','01','01')],[2], 'Upper mouth is already visibly developed at clip start. Lower region bows smoothly; no developed lower mouth is established.'),
's2':(2,'S2 -> S2 amplification; S1 unresolved','00 -> 01',[],[(2,203,405,'opening','00','01')],[], 'Upper notch/mouth develops with load; lower section remains smoothly curved.'),
's3':(2,'No developed slit aperture resolved','?? -> ??',[],[],[], 'Two nominal cut levels carry blue marks, but their lips are poorly resolved; the visible response is continuous carrier curvature through the final frame.'),
's4':(2,'S2 -> S1','00 -> 01 -> 11',[],[(2,195,293,'opening','00','01'),(1,293,391,'opening','01','11')],[], 'Upper opens first; lower opens later. Printed stringing obscures exact first lip separation. Both continue developing.'),
't1':(2,'S2 initially open; S2 amplifies; S1 unresolved','01 -> 01',[],[(2,0,402,'amplification','01','01')],[2], 'Upper mouth is developed in the initial state and amplifies; lower segment bends without a clearly developed mouth.'),
't2':(2,'S2 initially small-open; S2 amplifies; S1 unresolved','01 -> 01',[],[(2,0,447,'amplification','01','01')],[2], 'Upper initial mouth is small but discernible; later growth is smooth at reviewed scale. Stringing lowers lip confidence.'),
't3':(2,'S2 initially open -> S1','01 -> 11',[],[(1,98,196,'opening','01','11')],[2], 'Upper slit is pre-opened at video start; its true onset is left-censored. Lower slit then develops, followed by continued growth of both.'),
't4':(2,'S2 -> S1','00 -> 01 -> 11',[],[(2,196,294,'opening','00','01'),(1,392,589,'opening','01','11')],[], 'Upper develops first and lower follows; the middle carrier subsequently rotates through a near-horizontal state without an established discrete snap.'),
'0d3e1d7268':(4,'S4 late; other aperture order unresolved','0000 -> 0001',[],[(4,976,1172,'opening','0000','0001')],[], 'Uppermost mouth develops late during a smooth curved response. Smaller motions at the other cut levels do not establish their aperture openings.'),
'333fc06e4e':(4,'S3 -> S1','0000 -> 0010 -> 1010',[],[(3,243,364,'opening','0000','0010'),(1,1091,1455,'opening','0010','1010')],[], 'Upper inner slit opens first, then bottom slit. The fifth painted central feature is not a slit; four physical cut levels are retained.'),
'47b10d3274':(3,'S1 only resolved','000 -> 100',[],[(1,777,874,'opening','000','100')],[], 'Bottom aperture develops; the two higher segments primarily bend without resolved higher mouths.'),
'5b91fea212':(3,'S2 -> S1; later sequence truncated','000 -> 010 -> 110',[],[(2,69,96,'opening','000','010'),(1,124,165,'opening','010','110')],[], 'Only 8.70 seconds are recorded. The first visible middle opening and subsequent lower opening are retained; no later conclusion is possible.'),
'5e2cc92d07':(4,'Small initial S2 mouth narrows; {S1,S2,S3} develop together','0100 -> 0000 -> 1110',['{S1,S2,S3}, internal order unresolved'],[(2,0,293,'narrowing','0100','0000'),([1,2,3],458,464,'rapid_group_opening','0000','1110')],[2], 'Lower inner mouth is discernible initially and narrows; a rapid group redistribution develops three lower cut mouths. One acquisition cannot resolve causal order inside the group.'),
'5fe7026881':(4,'Upper pair {S3,S4} late; internal order unresolved','0000 -> 00??',[],[([3,4],1166,1749,'opening_order_unresolved','0000','00??')],[], 'Both upper cut levels show late aperture growth, with exact relative first separation unresolved; lower two mainly follow continuous curvature.'),
'6848ad4251':(3,'S3 -> S1','000 -> 001 -> 101',[],[(3,391,683,'opening','000','001'),(1,1074,1269,'opening','001','101')],[], 'Top slit develops first; bottom slit later. Mid-level carrier remains visibly curved without a resolved middle mouth. Existing compression/manual review flag retained.'),
'8ae1d99088':(4,'Aperture order unresolved; continuous bending dominates','0000 -> ????',[],[],[], 'Lips remain weakly resolved despite large final curvature. Four cut levels belong to the archival group, but a precise opening order cannot be established from the available imagery.'),
'b2ad1fd948':(3,'S2 only resolved','000 -> 010',[],[(2,194,291,'opening','000','010')],[], 'Middle mouth develops and remains dominant; bottom and top mainly rotate/bend without clear mouth development.'),
'c18f187160':(4,'{S1,S3,S4} rapid group; internal order unresolved','0000 -> 1011',['{S1,S3,S4}, internal order unresolved'],[([1,3,4],935,941,'rapid_group_opening','0000','1011')],[], 'Strong redistribution involves the upper pair and bottom slit; the remaining inner lower cut mainly curves. Order inside the brief window is unresolved.'),
'e6c22fc18a':(4,'Late S1 candidate; remaining openings unresolved','0000 -> ?000',[],[(1,1346,1635,'opening_candidate','0000','?000')],[], 'Most deformation is smooth carrier curvature. Bottom slit shows a small late mouth candidate, but resolution/stringing prevents a firm order statement.'),
'f6e5eda02c':(3,'S2 -> S1','000 -> 010 -> 110',[],[(2,200,299,'opening','000','010'),(1,299,399,'opening','010','110')],[], 'Middle mouth precedes bottom opening; top remains visually undeveloped. Subsequent growth persists to final frame.'),
}
cases=[]
for r in registry:
 cid=r['case'];video=inv[cid];n,seq,states,snaps,ev,initial,note=specs[cid]
 events=[]
 for k,(slits,lo,hi,typ,before,after) in enumerate(ev):
  rapid=typ.startswith('rapid')
  proof=BASE/(cid+('_event_bracket.png' if rapid else '_full_contact.png'))
  events.append({'event_id':f'{cid}_E{k+1}','event_type':typ,'slits':[slits] if isinstance(slits,int) else slits,'frame_lo':lo,'frame_hi':hi,'time_lo_s':round(lo/30,6),'time_hi_s':round(hi/30,6),'U_lo_mm':None,'U_hi_mm':None,'force_N':None,'classification':'resolved rapid aperture redistribution candidate' if rapid else 'visually resolved development over a finite bracket; rapid onset not established','confidence':'high' if rapid else ('low' if 'unresolved' in typ or 'candidate' in typ else 'medium'),'state_before':before,'state_after':after,'evidence_file':str(proof),'notes':'Video time only; no registered simultaneous native force and compression. Opening is lip/mouth development, not painted head transport.'})
 limitations=['No registered video-to-native force clock; no quantitative instability load or shortening assigned.','One recording per identity; no independent repeat statistics.','States are operational visible aperture states, not contact/CPRESS states.','Continuous event brackets identify visible development; subpixel first separation and brief events below image resolution remain uncertain.']
 fem={'status':'unassigned','odb':None,'exact_BVP_verified':False}
 if cid.startswith('EXP_'):
  odb=MAT/'06_Historical_two_slit/Physical_terminal_FEM'/cid/(cid+'.odb')
  fem={'status':'case-labelled physical terminal FEM archived','odb':str(odb),'odb_exists':odb.exists(),'exact_BVP_verified':False,'limitations':'Architecture and nominal boundary case correspond; specimen-specific print scale, depth and actual clamp footprint not independently established.'}
 elif cid in anchor:
  a=anchor[cid];odb=Path(a['archived_CC_FE_odb']);fem={'status':'architecture-level CC anchor, not exact specimen BVP','odb':str(odb),'odb_exists':odb.exists(),'exact_BVP_verified':False,'architecture':a['architecture_bottom_to_top'],'limitations':a['eligibility_reason']}
  limitations.append(a['eligibility_reason'])
 if r['cohort']=='June16 CC':limitations.append('s/t identity retained: no confirmed RR/RL, CAD or exact native FEM assignment. Native machine rows exist but archive pairs video by duration only; that pairing is not used here.')
 if n==4 and not cid.startswith('EXP_'):limitations.append('Four slit count is retained from the archival design group; physical initial lower/upper cut labels use visible lips. An extra painted central feature in some videos is excluded. Geometry/chirality and clamp footprint remain unregistered.')
 if cid=='5b91fea212':limitations.append('Short interrupted acquisition; final observed state is not a completed load path and later events remain unobserved.')
 evid=[str(BASE/(cid+'_full_contact.png')),str(BASE/(cid+'_temporal_screen.csv'))]
 for suffix in ['_large.png','_event_bracket.png','_peak_candidates.png']:
  p=BASE/(cid+suffix)
  if p.exists():evid.append(str(p))
 cases.append({'case_id':cid,'cohort':r['cohort'],'source_video':r['raw_video'],'sha256_registry':r['sha256'],'architecture_registered':r['architecture'],'boundary_registered':r['boundary'],'n_slits':n,'slit_numbering':'S1 initially physically bottom, Sn top; labels follow the same cut through deformation.','status':'partial recording; sequence censored at end' if cid=='5b91fea212' else ('complete video reviewed; aperture order unresolved' if cid in ['s3','8ae1d99088','e6c22fc18a','5fe7026881'] else 'complete video reviewed; qualitative sequence resolved'),'opening_sequence':seq,'snap_sequence':' ; '.join(snaps) if snaps else 'No resolved rapid aperture event established; absence is not a stability certificate.','state_sequence':states,'initial_open_slits':['S'+str(s) for s in initial],'left_censored':bool(initial),'final_state_unknown':cid=='5b91fea212' or '?' in states.split(' -> ')[-1],'opening_confidence':'low' if cid in ['s3','8ae1d99088','e6c22fc18a','5fe7026881'] else 'medium','events':events,'notes':note,'decoded_frames':screen[cid]['decoded_frames'],'expected_frames':video['frames'],'last_frame_verified':screen[cid]['decoded_frames']==video['frames'],'duration_s':video['duration_s'],'time_registration':'Integer sequential decoded movie frame / reported native 30 fps.','FEM_mapping':fem,'evidence_files':evid,'limitations':limitations})
(BASE/'CASE_RESULTS.json').write_text(json.dumps({'scope':'24 formal historical acquisitions, no manual demonstrations added','method':'Full sequential frame decode, whole-movie raw contact sheets and finite lip/mouth brackets. Silhouette temporal screen is only a candidate locator, not an aperture measurement or instability certificate.','cases':cases},indent=2,ensure_ascii=False),encoding='utf-8')
fields=['case_id','cohort','n_slits','status','opening_sequence','snap_sequence','state_sequence','left_censored','final_state_unknown','decoded_frames','expected_frames','last_frame_verified','source_video']
with (BASE/'CASE_RESULTS.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:c[k] for k in fields} for c in cases)
eventfields=['case_id','event_id','event_type','slits','frame_lo','frame_hi','time_lo_s','time_hi_s','classification','confidence','state_before','state_after','evidence_file']
with (BASE/'EVENT_LEDGER.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=eventfields);w.writeheader()
 for c in cases:
  for e in c['events']:w.writerow({k:c['case_id'] if k=='case_id' else e[k] for k in eventfields})
print('24 cases written',sum(c['decoded_frames'] for c in cases),'frames')
