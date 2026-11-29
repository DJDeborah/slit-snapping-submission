import json,cv2,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
inv={r['case_id']:r for r in json.loads((BASE/'VIDEO_INVENTORY.json').read_text())}
screen=json.loads((BASE/'TEMPORAL_SCREEN.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for s in screen:
 cid=s['case_id'];r=inv[cid];cap=cv2.VideoCapture(r['source_video']);sheet=Image.new('RGB',(4*300,5*435),'#eee')
 needed=set(max(0,min(r['frames']-1,p+d)) for p in s['peak_frames'] for d in [-12,-3,3,12]);cache={};fr=0
 while True:
  ok,im=cap.read()
  if not ok:break
  if fr in needed:cache[fr]=im.copy()
  fr+=1
 cap.release()
 for i,p in enumerate(s['peak_frames']):
  for j,d in enumerate([-12,-3,3,12]):
   f=max(0,min(r['frames']-1,p+d));im=cache.get(f)
   if im is None:continue
   x0,y0,x1,y1=r['crop'];im=im[y0:y1,x0:x1];pi=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));pi.thumbnail((300,400));sheet.paste(pi,(j*300,i*435+30));ImageDraw.Draw(sheet).text((j*300+4,i*435+4),f'{cid} f{f}',font=font,fill='black')
 sheet.save(BASE/(cid+'_peak_candidates.png'))
