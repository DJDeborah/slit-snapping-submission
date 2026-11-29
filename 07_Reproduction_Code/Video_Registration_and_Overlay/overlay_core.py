from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
R=Path(r'F:\CodexOutputs\Snapback_ForceDrop_Correspondence_20261129\Video_Overlay_Revision')
B=Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22')
SEQ=Path(r'F:\CodexOutputs\RL_Sequence_Aligned_Clean_20261104\Source_Data')
T=Path(r'F:\CodexOutputs\日常小问题\CC_Bifurcation_Verification_20261104\data')
FIVE=Path(r'F:\CodexOutputs\MultiSlit_Landscape_Bold_20261030\Presentation\Data')
CC=Path(r'F:\CodexOutputs\日常小问题\CC_RR_RL_实验检索_20261104')
cv2.setNumThreads(2)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def configurations():
 cs=read(R/'Data/discovery_configs.json')
 for c in cs:
  if c['kind']=='five':
   c['crop']=[int(275*c['width']/960),int(110*c['height']/544),int(560*c['width']/960),int(494*c['height']/544)]
   c['sequence']={1:'S3',2:'S4 > S5 > S1',3:'S4 > S1',4:'S3',5:'S2 > S1 > S5'}[c['n']]
   c['title']=f"Specimen {c['n']}  |  {c['sequence']}"
  elif c['kind']=='two':
   c['frames']=[0,150,230,320,470] if c['id']=='RR' else [0,150,275,320,360,410]
   c['crop']=[540,140,885,650];c['title']=c['id']+'  |  two slits'
  else:
   c['frames']={'A':[3,264,284,304,319], 'B':[7,96,141,189,204], 'C':[4,95,185,275,319], 'D':[3,243,263,283,318], 'E':[0,180,316,361,451], 'F':[5,90,180,270,450]}[c['letter']]
   c['crop']=[175,60,545,635]
   c['title']='Class '+c['letter']+'  |  '+{'A':'upper-pair transition','B':'progressive reconfiguration','C':'multiple opening stages','D':'lower-pair transition','E':'progressive opening','F':'whole-strip bending'}[c['letter']]
 return cs
CACHE={}
def records(c):
 if c['id'] in CACHE:return CACHE[c['id']]
 if c['kind']=='five':
  tr=dict(np.load(FIVE/f"V{c['n']}_fresh_native_flow.npz"));reg=read(FIVE/f"V{c['n']}_source_registration.json");m=pd.read_csv(B/f"Data/Sample{c['n']}_Machine_PU.csv")
  CACHE[c['id']]=(tr,reg,m)
 else:
  d=pd.read_csv(T/f"{c['id']}_experiment_registered.csv") if c['kind']=='two' else pd.read_csv(SEQ/f"4slit_{c['num']}_tracking_x_vs_u2.csv")
  CACHE[c['id']]=d.set_index('frame')
 return CACHE[c['id']]
def points(c,fr,im=None):
 d=records(c)
 if c['kind']=='five':
  pts=d[0]['xy_native_px'][min(fr,len(d[0]['xy_native_px'])-1)].copy()
  # Register the slit labels to visible ink clusters in each displayed frame.
  if im is not None:
   bb,gg,rr=cv2.split(im.astype(np.int16));blue=(bb-rr>11)&(bb-gg>5)&(bb>50)&(gg>35)
   for i,p in enumerate(pts):
    x,y=np.round(p).astype(int);s=int(25*c['width']/960);l=max(0,x-s);r=min(im.shape[1],x+s);t=max(0,y-s);b=min(im.shape[0],y+s)
    q=np.uint8(blue[t:b,l:r])*255;q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(q)
    cand=[(np.linalg.norm(np.array([l,t])+cen[k]-p),k) for k in range(1,n) if 3<=st[k,4]<=220]
    if cand:
     _,k=min(cand);pts[i]=np.array([l,t])+cen[k]
  return pts
 z=d.loc[fr] if fr in d.index else d.iloc[np.argmin(abs(d.index-fr))]
 ids=[1,2] if c['kind']=='two' else [4,3,2,1]
 return np.array([[z[f'P{i}_x_px'],z[f'P{i}_y_px']] for i in ids])
def segment(c,fr,im):
 h,w=im.shape[:2];p=points(c,fr,im);mask=np.zeros((h,w),np.uint8)
 if c['kind']=='four':
  d=records(c);z=d.loc[fr] if fr in d.index else d.iloc[np.argmin(abs(d.index-fr))]
  lo=int(round(z.grip_edge_image_y_px))+2
  hi={11:599,17:596,8:574,5:598,2:600,14:598}[c['num']]
  gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);raw=np.uint8(gray<80)*255
  raw[:lo]=0;raw[hi:]=0;raw[:,:190]=0;raw[:,535:]=0
  raw=cv2.morphologyEx(raw,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
 elif c['kind']=='five':
  bb,gg,rr=cv2.split(im.astype(np.int16))
  reg=records(c)[1];s=w/960
  # Only the visible free specimen is eligible; exclude clamps and background.
  lo=int((reg['core_top_y_px']-12)+np.interp(fr/30+c['offset'],records(c)[2].machine_time_s,records(c)[2].Ujaw_mm)*reg['px_per_mm'])
  hi=int(reg['core_bottom_y_px']+20*s)
  cand=(gg-bb>=4)&(gg-rr>=2)&(gg>145)
  raw=np.uint8(cand)*255;raw[:lo]=0;raw[hi:]=0
  xmin=int(min(p[:,0].min()-60*s,410*s));xmax=int(max(p[:,0].max()+60*s,470*s));raw[:,:xmin]=0;raw[:,xmax:]=0
  raw=cv2.morphologyEx(raw,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
 else:
  d=records(c).loc[fr]
  pts=np.array([[d.top_root_x_px,d.top_root_y_px],*p,[d.bottom_root_x_px,d.bottom_root_y_px]])
  roi=np.zeros((h,w),np.uint8);cv2.polylines(roi,[pts.astype(np.int32)],False,255,78)
  for x,y in pts[[0,-1]]:cv2.rectangle(roi,(int(x)-56,int(y)-17),(int(x)+56,int(y)+16),255,-1)
  lo=int(pts[0,1])-16;hi=int(pts[-1,1])+15
  hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);raw=np.uint8((hsv[:,:,2]>110)&(hsv[:,:,1]<95)&(roi>0))*255
  raw[:lo]=0;raw[hi:]=0;raw=cv2.morphologyEx(raw,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
 cnts,_=cv2.findContours(raw,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 cnts=[q for q in cnts if cv2.contourArea(q)>70*(w/960)**2]
 cv2.drawContours(mask,cnts,-1,255,-1)
 return mask,p

def annotate(c,fr,im,mask,p):
 out=im.copy();cnts,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 # A literal black trace on the original pixels, no white cut-out or recoloring.
 cv2.drawContours(out,cnts,-1,(0,0,0),max(2,round(c['width']/400)),cv2.LINE_AA)
 x0,y0,x1,y1=c['crop'];out=out[y0:y1,x0:x1];q=p-np.array([x0,y0])
 if c['kind']=='two':out=cv2.rotate(out,cv2.ROTATE_180);q=np.array([out.shape[1]-1,out.shape[0]-1])-q
 img=Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB));dr=ImageDraw.Draw(img);fs=max(20,int(img.height*.047));fo=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',fs)
 for i,(x,y) in enumerate(q):
  # Short black leaders and small white label backing keep original specimen visible.
  side=-1 if i%2==0 else 1;tx=np.clip(x+side*36,20,img.width-28);ty=y
  box=dr.textbbox((tx,ty),f'S{i+1}',font=fo,anchor='mm');dr.line((x,y,tx-side*10,ty),fill='black',width=1)
  dr.rectangle((box[0]-2,box[1]-1,box[2]+2,box[3]+1),fill='white');dr.text((tx,ty),f'S{i+1}',font=fo,fill='black',anchor='mm')
 return img

def make_keyframes():
 cs=configurations();allrec=[]
 for c in cs:
  cap=cv2.VideoCapture(c['source']);sheet=Image.new('RGB',(240*len(c['frames']),495),'white');draw=ImageDraw.Draw(sheet);fo=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
  for j,fr in enumerate(c['frames']):
   cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,im=cap.read();assert ok
   mask,p=segment(c,fr,im);a=annotate(c,fr,im,mask,p)
   key=f'{c["id"]}_f{fr:06d}';cv2.imwrite(str(R/'Frames'/(key+'_original.png')),im);cv2.imwrite(str(R/'Contours'/(key+'_mask.png')),mask);a.save(R/'Frames'/(key+'_overlay.png'))
   ctr,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);(R/'Contours'/(key+'.json')).write_text(json.dumps([cv2.approxPolyDP(q,.5,True).reshape(-1,2).tolist() for q in ctr]))
   a.thumbnail((238,440));sheet.paste(a,(240*j+(240-a.width)//2,40));draw.text((240*j+5,8),f'{c["id"]}  {j+1} / f{fr}',font=fo,fill='black')
   allrec.append(dict(case=c['id'],frame=fr,label=j+1,points=p.tolist(),mask_area=int((mask>0).sum())))
  sheet.save(R/'_tmp'/(c['id']+'_overlay_QA.jpg'));cap.release();print('KEYFRAMES',c['id'],flush=True)
 (R/'Data/configs.json').write_text(json.dumps(cs,indent=2),encoding='utf-8');(R/'Data/keyframe_geometry.json').write_text(json.dumps(allrec,indent=2),encoding='utf-8')
if __name__=='__main__':make_keyframes()

