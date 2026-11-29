from pathlib import Path
import cv2,pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(__file__).resolve().parent
TRACK=Path(r'D:\slide summer\video_tracking_batch_20260823\batch_results\cases')
RAW=Path(r'D:\slide summer\raw vedio 3 slits')
RECOVER=Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\n3_analysis\data\N3_case2_retracked_full_video.csv')
F={1:[0,270,278,282,285,288,292,300,321,322,327,1179],2:[0,30,90,100,111,112,117,150,1050,1200,1500,1652],3:[0,90,150,210,270,274,275,280,300,450,900,1158],4:[0,30,41,42,47,60,90,150,450,900,1050,1152],5:[0,90,140,146,147,152,210,450,870,880,1142,1157],6:[0,90,99,100,105,300,360,420,450,600,890,1160],7:[0,30,90,150,180,185,210,360,450,599,600,1149],8:[0,30,68,69,74,90,300,360,450,600,900,1144]}
for c,frames in F.items():
 d=pd.read_csv(RECOVER if c==2 else TRACK/f'3slit_{c}'/'tracking_x_vs_u2.csv').set_index('frame')
 cap=cv2.VideoCapture(str(RAW/f'{c}.mp4'))
 fig,aa=plt.subplots(3,len(frames),figsize=(len(frames)*2,6))
 for j,f in enumerate(frames):
  im=cv2.imread(str(OUT/'sequential_frame_cache'/f'{c}_frame{f:04d}.png'));assert im is not None
  r=d.iloc[np.abs(d.index.to_numpy()-f).argmin()]
  for p in [1,2,3]:
   x=round(r[f'P{p}_x_px_raw']);y=round(r[f'P{p}_y_px_raw']);crop=im[y-18:y+19,x-38:x+39]
   aa[p-1,j].imshow(cv2.cvtColor(crop,cv2.COLOR_BGR2RGB),interpolation='nearest');aa[p-1,j].axis('off');aa[p-1,j].set_title(f'S{4-p} f{f}\n{f/30:.3f}s',fontsize=8)
 fig.suptitle(f'Video {c}: onset/secondary aperture crop evidence; both sides; nearest-neighbour display of native pixels')
 fig.tight_layout();fig.savefig(OUT/'evidence'/f'3slit_{c}_event_mouths.png',dpi=170);plt.close(fig);cap.release()
print('all focused evidence written')
