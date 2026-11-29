"""Resolution-limited bidirectional mouth probe, used as corroboration only."""
from pathlib import Path
import json
import cv2
import pandas as pd
import numpy as np

OUT=Path(__file__).resolve().parent
RAW=Path(r'D:\slide summer\raw vedio 3 slits')
TRACK=Path(r'D:\slide summer\video_tracking_batch_20260823\batch_results\cases')
RECOVER=Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data\N3_case2_retracked_full_video.csv')
rows=[]
for case in range(1,9):
    data=pd.read_csv(RECOVER if case==2 else TRACK/f'3slit_{case}'/'tracking_x_vs_u2.csv').set_index('frame')
    index=data.index.to_numpy()
    su=json.loads((TRACK/f'3slit_{case}'/'case_summary.json').read_text())
    cap=cv2.VideoCapture(str(RAW/f'{case}.mp4'));n=0
    while True:
        ok,im=cap.read()
        if not ok:break
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        row=data.iloc[np.abs(index-n).argmin()]
        for p in [1,2,3]:
            xc=round(row[f'P{p}_x_px_raw']);yc=round(row[f'P{p}_y_px_raw'])
            for side in ['left','right']:
                edges=[]
                for ye in [yc-10,yc+10]:
                    a,b=xc-40,xc+40
                    profile=gray[ye,a:b]
                    starts=range(len(profile)-8) if side=='left' else range(len(profile)-8,-1,-1)
                    edge=None
                    for xe in starts:
                        if np.mean(profile[xe:xe+8])>175:
                            edge=a+xe if side=='left' else a+xe+7;break
                    edges.append((xc-20 if side=='left' else xc+20) if edge is None else edge)
                xp=max(edges)+3 if side=='left' else min(edges)-3
                vals=np.median(gray[yc-16:yc+17,xp-1:xp+2],axis=1)
                for th in [70,90,110]:
                    dark=vals<th;best=0;start=None
                    for k in range(len(dark)):
                        if dark[k] and start is None:start=k
                        if start is not None and (not dark[k] or k==len(dark)-1):
                            end=k if not dark[k] else k+1
                            if start>=2 and end<len(dark)-2 and np.mean(vals[start-2:start])>130 and np.mean(vals[end:end+2])>130:
                                best=max(best,end-start)
                            start=None
                    rows.append(dict(case_id=f'3slit_{case}',case=case,slit=f'S{4-p}',side=side,frame=n,video_time_s=n/30,gray_threshold=th,gap_vertical_px=best,probe_x_px=xp,probe_y_px=yc,track_reference_frame=int(row.name)))
        n+=1
    cap.release();print(f'case {case} complete {n} frames',flush=True)
df=pd.DataFrame(rows);df.to_csv(OUT/'APERTURE_PROBE_HISTORY.csv',index=False)
events=[]
for (case,s,side,th),g in df.groupby(['case','slit','side','gray_threshold']):
    baseline=float(np.quantile(g.query('frame<18').gap_vertical_px,0.9))
    for delta in [1,2,3]:
        mask=g.gap_vertical_px.to_numpy()>=baseline+delta
        first=None
        for j in range(len(g)-6+1):
            if mask[j:j+6].all():first=int(g.iloc[j].frame);break
        events.append(dict(case_id=f'3slit_{case}',case=int(case),slit=s,side=side,gray_threshold=int(th),baseline_px=baseline,delta_threshold_px=delta,persistence_frames=6,first_frame=first,time_s=None if first is None else first/30))
ev=pd.DataFrame(events);ev.to_csv(OUT/'APERTURE_PROBE_SENSITIVITY.csv',index=False)
print(ev.query('gray_threshold==90 and delta_threshold_px==2').to_string(index=False))
