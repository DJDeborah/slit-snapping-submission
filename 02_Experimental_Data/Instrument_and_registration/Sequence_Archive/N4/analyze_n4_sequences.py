from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent
ROOT=Path('D:/slide summer/video_tracking_batch_20260823')
OLD=Path('F:/codex/2026-09-14/create-an-image-of/work/experiment_final/n4_analysis')
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
manifest=pd.read_csv(ROOT/'experiment_manifest.csv',dtype={'video_id':str})
ev=pd.read_csv(OLD/'N4_raw_event_candidates.csv')
cases=[]
for _,m in manifest[(manifest.group=='4slit')&(manifest.valid==1)].iterrows():
    key='4slit_'+m.video_id; folder=OUT/key;folder.mkdir(exist_ok=True)
    d=pd.read_csv(ROOT/'batch_results/cases'/key/'tracking_x_vs_u2.csv')
    summ=json.loads((ROOT/'batch_results/cases'/key/'case_summary.json').read_text())
    cap=cv2.VideoCapture(summ['video']); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    slots=[]
    for U in np.linspace(0,float(d.u2_compression_mm.max()),21):
        slots.append(int(d.iloc[np.argmin(abs(d.u2_compression_mm-U))]['frame']))
    slots=sorted(set([0]+slots+[n-1]))
    atlas=Image.new('RGB',(7*225,4*356),'white');draw=ImageDraw.Draw(atlas)
    for j,frame in enumerate(slots):
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read()
        if not ok:continue
        im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        row=d.iloc[np.argmin(abs(d.frame-frame))]
        # Whole patch and both grips; fixed camera-space crop preserves aperture evidence.
        patch=im.crop((200,75,545,580)).resize((225,330))
        x=(j%7)*225;y=(j//7)*356
        atlas.paste(patch,(x,y+26));draw.text((x+3,y+4),f'f{frame} t={frame/30:.2f} U={row.u2_compression_mm:.2f}',fill='black',font=FONT)
    atlas.save(folder/'uniform_atlas.jpg',quality=95)
    windows=[]
    for _,e in ev[ev.key==key].sort_values('frame').iterrows():
        windows.append({'frame':int(e.frame),'U_mm':float(e.U_mm),'force_change_N':float(e.force_change_N),'metric_mm':float(e.differential_rms_mm)})
    # Force screening separately from head motion; actual frame changes must be inspected.
    f=d.load_N.to_numpy();forcejump=np.zeros(len(d));k=4
    for i in range(k,len(d)-k):forcejump[i]=np.median(f[i+1:i+k+1])-np.median(f[i-k:i])
    from scipy.signal import find_peaks
    peaks,_=find_peaks(-forcejump,height=.3,distance=15)
    for i in sorted(peaks,key=lambda i:forcejump[i])[:8]:
        fr=int(d.frame.iloc[i])
        if not any(abs(w['frame']-fr)<10 for w in windows):windows.append({'frame':fr,'U_mm':float(d.u2_compression_mm.iloc[i]),'force_change_N':float(forcejump[i]),'metric_mm':None})
    windows.sort(key=lambda w:w['frame'])
    for w in windows:
        frame=w['frame'];frames=[max(0,frame+q) for q in [-12,-6,-3,0,3,6,12]]
        panel=Image.new('RGB',(7*310,555),'white');draw=ImageDraw.Draw(panel)
        for j,fr in enumerate(frames):
            cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,bgr=cap.read()
            if not ok:continue
            im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop((200,75,510,580))
            panel.paste(im,(j*310,50));row=d.iloc[np.argmin(abs(d.frame-fr))]
            draw.text((j*310+3,4),f'f{fr} t={fr/30:.3f}',fill='black',font=FONT)
            draw.text((j*310+3,24),f'U={row.u2_compression_mm:.3f} F={row.load_N:.2f}',fill='black',font=FONT)
        p=folder/f'candidate_f{frame}.jpg';panel.save(p,quality=97);w['evidence_file']=str(p)
    cap.release()
    cases.append({'case_id':key,'orbit':m.orbit,'bc':m.bc_code,'architecture':m.architecture,'source_video':summ['video'],'fps':summ['fps'],'n_frames':n,'mm_per_pixel':summ['mm_per_pixel'],'sync_rmse_mm':summ['sync_rmse_px']*summ['mm_per_pixel'],'uniform_atlas':str(folder/'uniform_atlas.jpg'),'atlas_frames':slots,'screen_windows':windows})
(OUT/'screen_manifest.json').write_text(json.dumps(cases,indent=2),encoding='utf8')
print('Generated atlases for',len(cases),'cases')
