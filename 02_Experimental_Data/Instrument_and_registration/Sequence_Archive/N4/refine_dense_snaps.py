from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent;FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
cases=json.loads((OUT/'CASE_RESULTS.json').read_text(encoding='utf8'))
for c in cases:
    if c['case_id'] not in ['4slit_5','4slit_11']:continue
    pre,blur,post=(263,264,265) if c['case_id']=='4slit_5' else (284,285,286)
    d=pd.read_csv(c['native_force_tracking_csv']);fs=range(pre-3,post+6);panel=Image.new('RGB',(len(fs)*200,690),'white');dr=ImageDraw.Draw(panel)
    for col,fr in enumerate(fs):
        bgr=cv2.imread(str(OUT/c['case_id']/'native_sequential_frames'/f'f{fr:06d}.png'))
        if bgr is None:raise RuntimeError(f'Missing dense native frame {fr}')
        im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));r=d.iloc[np.argmin(abs(d.frame-fr))]
        panel.paste(im.crop((200,75,545,580)).resize((200,293)),(col*200,55));dr.text((col*200+2,1),f'f{fr} t={fr/30:.3f}',font=FONT,fill='black');dr.text((col*200+2,20),f'U={r.u2_compression_mm:.3f}',font=FONT,fill='black');dr.text((col*200+2,38),f'F={r.load_N:.2f}N'+(' BLUR' if fr==blur else ''),font=FONT,fill='black')
        for p in range(1,5):
            x=float(r[f'P{p}_x_px_raw']);y=float(r[f'P{p}_y_px_raw']);roi=im.crop((int(x)-48,int(y)-28,int(x)+48,int(y)+28)).resize((145,85));panel.paste(roi,(col*200+42,348+(p-1)*85));dr.text((col*200+2,380+(p-1)*85),f'S{5-p}',font=FONT,fill='black')
    path=OUT/c['case_id']/f'sequential_snap_f{pre}_{post}.jpg';panel.save(path,quality=97);c['evidence_files'].append(str(path))
    for e in c['events']:
        if e['event_type']!='rapid_snap_candidate':continue
        e['dense_jump_pre_frame']=pre;e['dense_jump_motion_blur_frame']=blur;e['dense_jump_post_frame']=post;e['dense_jump_dt_s']=(post-pre)/30;e['dense_jump_U_lo_mm']=float(d.loc[d.frame==pre,'u2_compression_mm'].iloc[0]);e['dense_jump_U_hi_mm']=float(d.loc[d.frame==post,'u2_compression_mm'].iloc[0]);e['evidence_file']=str(path);e['within_pair_order']='unresolved: both slit mouths reconfigure across the same motion-blurred native frame';e['notes']+=f' Sequential decode resolves pre/motion-blur/post at f{pre}/{blur}/{post}; stored coarse bracket retained for force comparison.'
(OUT/'CASE_RESULTS.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False),encoding='utf8')
rows=[]
for c in cases:
    for e in c['events']:rows.append({'case_id':c['case_id'],'orbit':c['archive_orbit'],'bc':c['archive_bc'],**e,'slits':'+'.join(e['slits'])})
pd.DataFrame(rows).to_csv(OUT/'N4_EVENTS.csv',index=False,encoding='utf-8-sig')
print('Dense jump indices refined')
