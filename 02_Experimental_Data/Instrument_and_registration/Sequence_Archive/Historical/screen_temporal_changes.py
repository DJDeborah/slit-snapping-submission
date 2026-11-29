import json,cv2,numpy as np,csv
from pathlib import Path
BASE=Path(__file__).resolve().parent
inv=json.loads((BASE/'VIDEO_INVENTORY.json').read_text())
out=[]
for r in inv:
 cap=cv2.VideoCapture(r['source_video']);x0,y0,x1,y1=r['crop'];prev=None;records=[];fr=0
 while True:
  ok,im=cap.read()
  if not ok:break
  cr=im[y0:y1,x0:x1];cr=cv2.resize(cr,(250,250))
  hsv=cv2.cvtColor(cr,cv2.COLOR_BGR2HSV);mask=(hsv[:,:,2]>165)&(hsv[:,:,1]<65)
  mask[:20]=False;mask[-20:]=False
  score=0 if prev is None else np.count_nonzero(mask!=prev)
  records.append([fr,fr/r['fps'],int(score)]);prev=mask;fr+=1
 cap.release()
 arr=np.asarray(records);peaks=[]
 for i in np.argsort(arr[:,2])[::-1]:
  if all(abs(int(i)-p)>45 for p in peaks):peaks.append(int(i))
  if len(peaks)>=5:break
 with (BASE/(r['case_id']+'_temporal_screen.csv')).open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(['frame','time_s','white_silhouette_difference_px_at250']);w.writerows(records)
 item={'case_id':r['case_id'],'decoded_frames':fr,'expected_frames':r['frames'],'peak_frames':peaks,'peak_scores':[int(arr[p,2]) for p in peaks],'median_score':float(np.median(arr[:,2])),'p99_score':float(np.percentile(arr[:,2],99))}
 out.append(item);(BASE/'TEMPORAL_SCREEN.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(item),flush=True)
