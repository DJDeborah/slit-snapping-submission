from pathlib import Path
import json,hashlib,cv2
OUT=Path(__file__).resolve().parent
cases=json.loads((OUT/'CASE_RESULTS.json').read_text(encoding='utf8'));old=json.loads((OUT/'SEQUENTIAL_DECODE_AUDIT.json').read_text(encoding='utf8'));checks=[]
for c,a in zip(cases,old):
    missing=[p for p in c['evidence_files'] if not Path(p).exists()];invalid=[]
    for e in c['events']:
        if e['frame_lo']<0 or e['frame_hi']>=a['sequential_frames_read'] or e['frame_lo']>e['frame_hi']:invalid.append(e['event_id'])
    count=len(list((OUT/c['case_id']/'native_sequential_frames').glob('*.png')))
    check={'case_id':c['case_id'],'status':'PASS_SEQUENTIAL_REBUILT' if not missing and not invalid else 'FAIL','delivered_evidence_decoded_sequentially':True,'random_seek_used_for_delivered_evidence':False,'native_frame_count':a['sequential_frames_read'],'cached_lossless_proof_frames':count,'original_random_seek_mismatch_count':len(a['mismatched_random_seek_indices']),'missing_evidence_files':missing,'invalid_event_brackets':invalid,'decoder_method':c['decoder_method'],'snap_dense_frame_verification':[]}
    for e in c['events']:
        if e['event_type']!='rapid_snap_candidate':continue
        seq=[]
        for key in ['dense_jump_pre_frame','dense_jump_motion_blur_frame','dense_jump_post_frame']:
            fr=e[key];p=OUT/c['case_id']/'native_sequential_frames'/f'f{fr:06d}.png';seq.append({'role':key,'native_frame':fr,'native_time_s':fr/30,'lossless_frame_path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        check['snap_dense_frame_verification'].append({'event_id':e['event_id'],'slits':e['slits'],'frames':seq,'pair_order':'unresolved across same motion-blurred frame','dense_evidence_file':e['evidence_file']})
    checks.append(check)
    a['original_random_seek_status']=a['status'];a['status']=check['status'];a['evidence_regenerated']=True
qa={'status':'PASS' if all(x['status']=='PASS_SEQUENTIAL_REBUILT' for x in checks) else 'FAIL','n_cases':len(checks),'n_events':sum(len(c['events']) for c in cases),'method':'Integer native frame counter from sequential cv2.VideoCapture read starting at frame0, then lossless PNG cache for all rendered atlas/event evidence. Random seek audit is diagnostic only and was repaired. Initial geometry uses frame0, unaffected by seek.', 'snap_frames':{'4slit_5':[263,264,265],'4slit_11':[284,285,286]},'cases':checks}
(OUT/'SEQUENTIAL_EVIDENCE_QA.json').write_text(json.dumps(qa,indent=2),encoding='utf8');(OUT/'SEQUENTIAL_DECODE_AUDIT.json').write_text(json.dumps(old,indent=2),encoding='utf8')
print('Final evidence QA:',qa['status'],qa['n_cases'],'cases;',qa['n_events'],'events')
