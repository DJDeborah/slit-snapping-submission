from pathlib import Path
import json, hashlib
import cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'Manual_Appendix'; OUT.mkdir(exist_ok=True)
source=Path('F:/codex/2026-09-14/create-an-image-of/outputs/Experiment_Revision_2026-09-16/Materials/09_Cohort_audit/COHORT_AUDIT_SUMMARY.json')
items=json.loads(source.read_text(encoding='utf-8-sig'))['other_registered_items']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
records=[]
for idx,r in enumerate([x for x in items if x.get('video')],1):
    p=Path(r['video']); cap=cv2.VideoCapture(str(p)); fps=cap.get(cv2.CAP_PROP_FPS); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    targets=[round((n-1)*j/7) for j in range(8)]; wanted=set(targets); decoded={}; k=0
    while True:
        ok,frame=cap.read()
        if not ok: break
        if k in wanted: decoded[k]=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
        k+=1
    cap.release(); sheet=Image.new('RGB',(2080,1280),'white'); draw=ImageDraw.Draw(sheet)
    draw.text((15,12),f'Manual {idx}: {p.stem} | {n} frames, {fps:g} fps | source identity unregistered',fill='black',font=font)
    for j,f in enumerate(targets):
        im=decoded[f];im.thumbnail((500,560)); x=10+(j%4)*520; y=65+(j//4)*600
        draw.text((x,y),f'frame {f}; t={f/fps:.3f}s',font=font,fill='black');sheet.paste(im,(x+(500-im.width)//2,y+35))
    name=f'manual_{idx:02d}_full_movie_atlas.png'; sheet.save(OUT/name)
    records.append(dict(case_id=r['case_id'],cohort=r['cohort'],source_video=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),frames=n,fps=fps,decoded=k,atlas=name,sample_frames=targets,in_formal_50=False,status='awaiting qualitative review',n_slits=None))
(OUT/'MEDIA_REGISTRY.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
(ROOT/'Sources/OUTSIDE_FORMAL_50_ITEMS.json').write_text(json.dumps(items,indent=2),encoding='utf-8')
print(json.dumps([dict(case_id=x['case_id'],frames=x['frames'],atlas=x['atlas']) for x in records]))
