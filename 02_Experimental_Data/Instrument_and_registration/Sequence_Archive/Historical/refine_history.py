import json,cv2,sys,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
inv={r['case_id']:r for r in json.loads((BASE/'VIDEO_INVENTORY.json').read_text())}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
specs={
'0d3e1d7268':[0,781,976,1074,1464,1855],
'333fc06e4e':[0,243,364,970,1334,2304],
'5e2cc92d07':[0,391,440,489,977,1857],
'5fe7026881':[0,777,1069,1263,1555,1846],
's3':[0,198,494,988,1384,1878],
}
for cid,frames in specs.items():
 r=inv[cid];cap=cv2.VideoCapture(r['source_video']);sheet=Image.new('RGB',(6*300,650),'#eee')
 for j,f in enumerate(frames):
  cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,im=cap.read()
  if im.shape[1]>=1200:crop=(500,200,780,600) if cid!='s3' else (500,180,850,640)
  else:crop=r['crop']
  x0,y0,x1,y1=crop;p=Image.fromarray(cv2.cvtColor(im[y0:y1,x0:x1],cv2.COLOR_BGR2RGB));p.thumbnail((300,620));sheet.paste(p,(j*300,30));ImageDraw.Draw(sheet).text((j*300+4,4),f'{cid} f{f}',font=font,fill='black')
 sheet.save(BASE/(cid+'_large.png'));cap.release()
