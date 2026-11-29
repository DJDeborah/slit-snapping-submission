from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
R=Path(r'F:\CodexOutputs\Snapback_ForceDrop_Correspondence_20261129\Video_Overlay_Revision')
B=Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22')
SEQ=Path(r'F:\CodexOutputs\RL_Sequence_Aligned_Clean_20261104\Source_Data')
T=Path(r'F:\CodexOutputs\日常小问题\CC_Bifurcation_Verification_20261104\data')
CC=Path(r'F:\CodexOutputs\日常小问题\CC_RR_RL_实验检索_20261104')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
obs=pd.read_csv(B/'Data/verified_marker_observations.csv');ev=pd.read_csv(r'F:\CodexOutputs\Sequential_Local_Global_Decoupling_20261030\Data\experimental_event_force_drops.csv')
configs=[]
for n in range(1,6):
 m=pd.read_csv(B/f'Data/Sample{n}_Machine_PU.csv');o=obs[obs['sample']==n];offset=float(np.median(o.machine_time_s-o.video_time_s));es=ev[ev['sample']==n]
 frames=[0];pairs=[]
 for _,e in es.iterrows():
  t0=np.interp(e.U_before_mm,m.Ujaw_mm,m.machine_time_s)-offset;t1=np.interp(e.U_after_mm,m.Ujaw_mm,m.machine_time_s)-offset
  pre=int(t0*30)-4;post=int(t1*30)+15
  pairs.append([pre,post]);frames += [pre,post]
 configs.append(dict(id=f'Sample{n}',kind='five',n=n,source=str(B/f'Raw_Videos/Figure4_FiveSpecimens/Sample{n}_raw.mp4'),frames=frames,event_pairs=pairs,offset=offset))
 print('FIVE',n,'offset',offset,'frames',frames)
for arch,sid,test in [('RR','s2',1045),('RL','s4',1047)]:
 frames=[0,150,230,275,320,360,410,470,550]
 configs.append(dict(id=arch,kind='two',sid=sid,source=str(CC/f'{arch}_{sid}_TestNo{test}_完整原始视频.mp4'),frames=frames))
for letter,num,frames in [('A',11,[3,264,284,286,304,319,451]),('B',17,[3,96,141,189,204,275,450]),('C',8,[3,95,140,185,275,319,450]),('D',5,[3,245,263,265,285,318,453]),('E',2,[3,180,270,316,361,405,451]),('F',14,[3,90,180,270,360,450])]:
 configs.append(dict(id=f'Class_{letter}',kind='four',letter=letter,num=num,source=str(B/f'Raw_Videos/Figure5_SixAssemblies/Class_{letter}_native_{num}_raw.mp4'),frames=frames))
for c in configs:
 cap=cv2.VideoCapture(c['source']);assert cap.isOpened(),c
 h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));c.update(height=h,width=w,fps=cap.get(cv2.CAP_PROP_FPS),nframes=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
 nc=len(c['frames']);sh=Image.new('RGB',(nc*240,475),'white');dr=ImageDraw.Draw(sh)
 for k,fr in enumerate(c['frames']):
  cap.set(0 if False else cv2.CAP_PROP_POS_FRAMES,fr);ok,im=cap.read();assert ok
  cv2.imwrite(str(R/'_tmp'/f'{c["id"]}_f{fr:06d}.png'),im)
  if c['kind']=='five':
   sx=w/960;cr=im[int(108*h/544):int(494*h/544),int(275*sx):int(570*sx)]
  elif c['kind']=='two':cr=cv2.rotate(im[125:660,510:900],cv2.ROTATE_180)
  else:cr=im[130:640,250:545]
  pi=Image.fromarray(cv2.cvtColor(cr,cv2.COLOR_BGR2RGB));pi.thumbnail((238,422));sh.paste(pi,(240*k+(240-pi.width)//2,45));dr.text((240*k+5,8),f'{c["id"]}  f{fr}',font=font,fill='black')
 sh.save(R/'_tmp'/f'{c["id"]}_contact.jpg');cap.release()
(R/'Data/discovery_configs.json').write_text(json.dumps(configs,indent=2),encoding='utf-8')
for fn in ['F3','F4_experiments','F5']:
 im=Image.open(Path(r'F:\CodexOutputs\Main_SI_Figures_Approved_20261129\Figures\Main')/(fn+'.png'));im.thumbnail((1600,1300));im.save(R/'_tmp'/(fn+'_reference.png'))
print('DISCOVERY DONE')
