from pathlib import Path
import json
import cv2
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path(__file__).resolve().parent
RAW=Path(r'D:\slide summer\raw vedio 3 slits')
TRACK=Path(r'D:\slide summer\video_tracking_batch_20260823\batch_results\cases')
RECOVER=Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data\N3_case2_retracked_full_video.csv')
(OUT/'evidence').mkdir(exist_ok=True)
metas=[]
for c in range(1,9):
    su=json.loads((TRACK/f'3slit_{c}'/'case_summary.json').read_text())
    data=pd.read_csv(RECOVER if c==2 else TRACK/f'3slit_{c}'/'tracking_x_vs_u2.csv').set_index('frame')
    cap=cv2.VideoCapture(str(RAW/f'{c}.mp4'))
    fps=cap.get(cv2.CAP_PROP_FPS); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames=sorted(set([0,30,90,150,210,270,300,360,450,600,750,900,1050,n-1]+([1200,1350,1500] if n>1200 else [])))
    frames=[f for f in frames if f<n]
    fig,ax=plt.subplots(3,6,figsize=(16,11))
    for a,f in zip(ax.flat,frames):
        im=cv2.imread(str(OUT/'sequential_frame_cache'/f'{c}_frame{f:04d}.png'));assert im is not None
        a.imshow(cv2.cvtColor(im[190:610,170:445],cv2.COLOR_BGR2RGB));a.axis('off');a.set_title(f'f{f} / {f/fps:.2f}s')
    for a in list(ax.flat)[len(frames):]:a.axis('off')
    fig.suptitle(f'Video {c}: {su["architecture"]} {su["bc_code"]}; complete raw movie overview; S1 bottom, S3 top')
    fig.tight_layout();fig.savefig(OUT/'evidence'/f'3slit_{c}_full_overview.png',dpi=130);plt.close(fig)
    fig,ax=plt.subplots(3,len(frames),figsize=(len(frames)*1.6,4.8))
    for k,f in enumerate(frames):
        im=cv2.imread(str(OUT/'sequential_frame_cache'/f'{c}_frame{f:04d}.png'));assert im is not None
        ri=data.iloc[np.abs(data.index.to_numpy()-f).argmin()]
        for p in [1,2,3]:
            x=round(ri[f'P{p}_x_px_raw']);y=round(ri[f'P{p}_y_px_raw'])
            crop=im[y-25:y+26,x-45:x+46]
            ax[p-1,k].imshow(cv2.cvtColor(crop,cv2.COLOR_BGR2RGB),interpolation='nearest');ax[p-1,k].axis('off')
            ax[p-1,k].set_title(f'S{4-p} f{f}\n{f/fps:.2f}s',fontsize=8)
    fig.suptitle(f'3slit_{c}: raw mouths anchored by tracked P markers; both left/right mouth included')
    fig.tight_layout();fig.savefig(OUT/'evidence'/f'3slit_{c}_mouth_review.png',dpi=160);plt.close(fig)
    metas.append(dict(case_id=f'3slit_{c}',n_frames=n,fps=fps,duration_s=n/fps,review_frames=frames,source_video=str(RAW/f'{c}.mp4'),historical_architecture=su['architecture'],physical_bc=su['bc_code']))
    cap.release()
(OUT/'VIDEO_METADATA.json').write_text(json.dumps(metas,indent=2),encoding='utf-8')
print(json.dumps(metas,indent=2))
