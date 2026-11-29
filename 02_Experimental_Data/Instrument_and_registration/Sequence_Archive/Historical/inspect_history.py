import csv,json,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
REG=Path(r'F:\codex\2026-09-14\create-an-image-of\outputs\Experiment_Revision_2026-09-16\Materials\09_Cohort_audit\COHORT_REGISTRY_50.csv')
rows=list(csv.DictReader(REG.open(encoding='utf-8-sig')))[26:]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
def read(cap,f):
 cap.set(cv2.CAP_PROP_POS_FRAMES,int(f));ok,im=cap.read()
 return im if ok else None
def tile(im,label,crop=None,size=(270,360)):
 if crop: x0,y0,x1,y1=crop; im=im[y0:y1,x0:x1]
 p=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));p.thumbnail(size)
 t=Image.new('RGB',(size[0],size[1]+28),'#e8eced');t.paste(p,((size[0]-p.width)//2,28));ImageDraw.Draw(t).text((5,4),label,fill='#111',font=font);return t
def crop_for(im):
 h,w=im.shape[:2]
 if w>=1200:return (350,160,850,min(h,640))
 return (int(w*.28),int(h*.15),int(w*.74),int(h*.9))
inventory=[]; initial=Image.new('RGB',(6*270,4*388),'white')
for j,r in enumerate(rows):
 cap=cv2.VideoCapture(r['raw_video']);n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=cap.get(cv2.CAP_PROP_FPS);im=read(cap,0)
 if im is None: print('MISSING',r['case']);continue
 crop=crop_for(im);init=tile(im,r['case'],crop)
 initial.paste(init,((j%6)*270,(j//6)*388))
 frames=np.unique(np.rint(np.linspace(0,n-1,20)).astype(int));sheet=Image.new('RGB',(5*270,4*388),'white')
 for i,f in enumerate(frames):
  im=read(cap,int(f));sheet.paste(tile(im,f'f {f} / {f/fps:.2f}s',crop),((i%5)*270,(i//5)*388))
 fp=BASE/(r['case']+'_full_contact.png');sheet.save(fp)
 inventory.append(dict(case_id=r['case'],source_video=r['raw_video'],cohort=r['cohort'],frames=n,fps=fps,duration_s=(n-1)/fps,crop=crop,sampled_frames=frames.tolist(),evidence=str(fp)))
 cap.release()
 print(r['case'],n,fps)
initial.save(BASE/'initial_24.png')
(BASE/'VIDEO_INVENTORY.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
