from pathlib import Path
import cv2,json,hashlib,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
cases=json.loads((OUT/'CASE_RESULTS.json').read_text());screen={c['case_id']:c for c in json.loads((OUT/'screen_manifest.json').read_text())};audit=[]
for c in cases:
    wanted=set(screen[c['case_id']]['atlas_frames'])
    for e in c['events']:wanted.update([e['frame_lo'],e['frame_hi']])
    for w in screen[c['case_id']]['screen_windows']:wanted.update([w['frame']+q for q in [-12,-6,-3,0,3,6,12]])
    for e in c['events']:
        if e['event_type']=='rapid_snap_candidate':wanted.update(range(e['frame_lo']-4,e['frame_hi']+5))
    cap=cv2.VideoCapture(c['source_video']);j=0;native={}
    while True:
        ok,im=cap.read()
        if not ok:break
        if j in wanted:native[j]=im.copy()
        j+=1
    cap.release()
    # Exact decoded-pixel audit of random-seek rendering vs a zero-to-end sequential decode.
    seek=cv2.VideoCapture(c['source_video']); mismatches=[]
    for fr in sorted(native):
        seek.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,im=seek.read()
        if not ok or not np.array_equal(im,native[fr]):mismatches.append(fr)
    seek.release()
    audit.append(dict(case_id=c['case_id'],sequential_frames_read=j,compared_indices=len(native),mismatched_random_seek_indices=mismatches,method='cv2.VideoCapture sequential read from frame0; integer counter; exact decoded-pixel equality check against direct random seek',status='PASS' if not mismatches else 'RENDER_REPAIR_REQUIRED'))
    d=pd.read_csv(c['native_force_tracking_csv'])
    for e in c['events']:
        if e['event_type']!='rapid_snap_candidate':continue
        fs=list(range(e['frame_lo']-2,e['frame_hi']+3));panel=Image.new('RGB',(len(fs)*180,540),'white');dr=ImageDraw.Draw(panel)
        for col,fr in enumerate(fs):
            im=Image.fromarray(cv2.cvtColor(native[fr],cv2.COLOR_BGR2RGB));r=d.iloc[np.argmin(abs(d.frame-fr))]
            panel.paste(im.crop((200,75,545,580)).resize((180,264)),(col*180,38));dr.text((col*180+2,1),f'f{fr} t={fr/30:.3f}',font=FONT,fill='black');dr.text((col*180+2,20),f'U={r.u2_compression_mm:.3f}',font=FONT,fill='black')
            for p in range(1,5):
                x=float(r[f'P{p}_x_px_raw']);y=float(r[f'P{p}_y_px_raw']);roi=im.crop((int(x)-45,int(y)-25,int(x)+45,int(y)+25)).resize((120,67));panel.paste(roi,(col*180+35,302+(p-1)*58));dr.text((col*180,315+(p-1)*58),f'S{5-p}',font=FONT,fill='black')
        path=OUT/c['case_id']/f'sequential_snap_f{e["frame_lo"]}_{e["frame_hi"]}.jpg';panel.save(path,quality=97)
        e['evidence_file']=str(path);e['decoder_method']='Sequential native decode from zero, frame counter; every transition frame included.';c['evidence_files'].append(str(path))
(OUT/'SEQUENTIAL_DECODE_AUDIT.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
(OUT/'CASE_RESULTS.json').write_text(json.dumps(cases,indent=2),encoding='utf8')
print(json.dumps(audit,indent=2))
