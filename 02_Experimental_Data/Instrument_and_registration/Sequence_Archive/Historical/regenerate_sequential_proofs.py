import json,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
inv=json.loads((BASE/'VIDEO_INVENTORY.json').read_text())
screen={r['case_id']:r for r in json.loads((BASE/'TEMPORAL_SCREEN.json').read_text())}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
targets={'EXP_RR_TrBc':[299,300,301,302,303,304,305,306,307,308],'5e2cc92d07':[455,456,457,458,459,460,461,462,463,464],'c18f187160':[932,933,934,935,936,937,938,939,940,941],'47b10d3274':[822,828,832,834,836,840,846,852,858,870],'b2ad1fd948':[212,218,221,224,227,230,234,240,250,260],'5b91fea212':[72,78,81,84,87,90,96,104,116,140],'f6e5eda02c':[214,220,223,226,229,232,238,250,270,299],'6848ad4251':[1165,1170,1174,1177,1180,1183,1189,1195,1201,1210]}
larges={'0d3e1d7268':[0,781,976,1074,1464,1855],'333fc06e4e':[0,243,364,970,1334,2304],'5e2cc92d07':[0,391,440,489,977,1857],'5fe7026881':[0,777,1069,1263,1555,1846],'s3':[0,198,494,988,1384,1878]}
qa=[]
def sheet(cid,cache,frames,columns,size,path,crop):
 width,height=size;out=Image.new('RGB',(columns*width,((len(frames)+columns-1)//columns)*height),'#e8eced')
 for j,f in enumerate(frames):
  im=cache[f];x0,y0,x1,y1=crop;im=im[y0:y1,x0:x1];pi=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));pi.thumbnail((width,height-30));out.paste(pi,((j%columns)*width,(j//columns)*height+30));ImageDraw.Draw(out).text(((j%columns)*width+4,(j//columns)*height+4),f'{cid} f{f} {f/30:.3f}s',font=font,fill='black')
 out.save(path)
initial=Image.new('RGB',(6*270,4*388),'white')
for index,r in enumerate(inv):
 cid=r['case_id'];contact=r['sampled_frames'];events=targets.get(cid,[]);large=larges.get(cid,[])
 peaks=[max(0,min(r['frames']-1,p+d)) for p in screen[cid]['peak_frames'] for d in [-12,-3,3,12]]
 needed=set(contact+events+large+peaks+[0]);cache={};cap=cv2.VideoCapture(r['source_video']);fr=0
 while True:
  ok,im=cap.read()
  if not ok:break
  if fr in needed:cache[fr]=im.copy()
  fr+=1
 cap.release()
 if needed-set(cache):raise RuntimeError(f'{cid}: missing sequential frames {needed-set(cache)}')
 sheet(cid,cache,contact,5,(270,388),BASE/(cid+'_full_contact.png'),r['crop'])
 sheet(cid,cache,peaks,4,(300,435),BASE/(cid+'_peak_candidates.png'),r['crop'])
 if events:sheet(cid,cache,events,5,(300,465),BASE/(cid+'_event_bracket.png'),r['crop'])
 if large:
  im=cache[0];crop=(500,200,780,600) if cid!='s3' else (500,180,850,640)
  if im.shape[1]<1200:crop=r['crop']
  sheet(cid,cache,large,6,(300,650),BASE/(cid+'_large.png'),crop)
 x0,y0,x1,y1=r['crop'];pi=Image.fromarray(cv2.cvtColor(cache[0][y0:y1,x0:x1],cv2.COLOR_BGR2RGB));pi.thumbnail((270,360));initial.paste(pi,((index%6)*270,(index//6)*388+28));ImageDraw.Draw(initial).text(((index%6)*270+4,(index//6)*388+4),cid,font=font,fill='black')
 qa.append({'case_id':cid,'expected_frames':r['frames'],'decoded_frames':fr,'all_proof_frames_cached':True,'sampling':'Sequential decode; no random seeks','end_frame':r['frames']-1,'proof_sheets':str(BASE/(cid+'_full_contact.png'))})
 (BASE/'SEQUENTIAL_PROOF_QA.json').write_text(json.dumps(qa,indent=2),encoding='utf-8');print(cid,fr,'sequential proofs complete',flush=True)
initial.save(BASE/'initial_24.png')
