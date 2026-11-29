from pathlib import Path
import json,hashlib
import cv2,numpy as np,pandas as pd
OUT=Path(__file__).resolve().parent
RAW=Path(r'D:\slide summer\raw vedio 3 slits')
allmeta=json.loads((OUT/'VIDEO_METADATA.json').read_text())
# Audits EVERY frame used by focused event sheets plus the overview/mouth grid.
FOCUS={1:[0,270,278,282,285,288,292,300,321,322,327,1179],2:[0,30,90,100,111,112,117,150,1050,1200,1500,1652],3:[0,90,150,210,270,274,275,280,300,450,900,1158],4:[0,30,41,42,47,60,90,150,450,900,1050,1152],5:[0,90,140,146,147,152,210,450,870,880,1142,1157],6:[0,90,99,100,105,300,360,420,450,600,890,1160],7:[0,30,90,150,180,185,210,360,450,599,600,1149],8:[0,30,68,69,74,90,300,360,450,600,900,1144]}
OUT.joinpath('sequential_frame_cache').mkdir(exist_ok=True)
audits=[]
for meta in allmeta:
 c=int(meta['case_id'].split('_')[1]);requested=sorted(set(meta['review_frames']+FOCUS[c]))
 seq={};cap=cv2.VideoCapture(str(RAW/f'{c}.mp4'));f=0
 while True:
  ok,im=cap.read()
  if not ok:break
  if f in requested:
   seq[f]=im.copy();cv2.imwrite(str(OUT/'sequential_frame_cache'/f'{c}_frame{f:04d}.png'),im)
  f+=1
 cap.release()
 cap=cv2.VideoCapture(str(RAW/f'{c}.mp4'))
 # Exactly the same seek visitation order as the event sheet creator, then grid.
 for purpose,frames in [('event_sheet',FOCUS[c]),('overview_sheet',meta['review_frames'])]:
  for fr in frames:
   setok=cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,im=cap.read()
   a=seq[fr];diff=cv2.absdiff(a,im) if ok else None
   audits.append(dict(case_id=meta['case_id'],purpose=purpose,requested_frame=fr,seek_success=setok,seek_position_after_read=cap.get(cv2.CAP_PROP_POS_FRAMES),sequential_image_sha256=hashlib.sha256(a.tobytes()).hexdigest(),seek_image_sha256=hashlib.sha256(im.tobytes()).hexdigest() if ok else None,identical=bool(ok and np.array_equal(a,im)),mean_abs_pixel_difference=float(np.mean(diff)) if ok else None,max_abs_pixel_difference=int(np.max(diff)) if ok else None))
 cap.release();print(f'case{c}: all{f} sequential frames read; {len(requested)} evidence frame cache saved',flush=True)
pd.DataFrame(audits).to_csv(OUT/'DECODE_FRAME_TIMING_AUDIT.csv',index=False)
qa={'sequential_decode_frame_counts':{m['case_id']:m['n_frames'] for m in allmeta},'evidence_comparisons':len(audits),'exact_identical_comparisons':sum(v['identical'] for v in audits),'mismatches':[v for v in audits if not v['identical']],'audit_scope':'All requested overview and event-sheet frames compared to fresh sequential decoding from raw MP4. Sequential frame cache is preferred source for future evidence sheets.'}
(OUT/'DECODE_FRAME_TIMING_QA.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in qa.items() if k!='mismatches'},indent=2))
print(f'mismatch count {len(qa["mismatches"])}')
