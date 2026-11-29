import json,cv2
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
inv={r['case_id']:r for r in json.loads((BASE/'VIDEO_INVENTORY.json').read_text())}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
targets={'EXP_RR_TrBc':[299,300,301,302,303,304,305,306,307,308],'5e2cc92d07':[455,456,457,458,459,460,461,462,463,464],'c18f187160':[932,933,934,935,936,937,938,939,940,941],'47b10d3274':[822,828,832,834,836,840,846,852,858,870],'b2ad1fd948':[212,218,221,224,227,230,234,240,250,260],'5b91fea212':[72,78,81,84,87,90,96,104,116,140],'f6e5eda02c':[214,220,223,226,229,232,238,250,270,299],'6848ad4251':[1165,1170,1174,1177,1180,1183,1189,1195,1201,1210]}
for cid,frames in targets.items():
 r=inv[cid];cap=cv2.VideoCapture(r['source_video']);sheet=Image.new('RGB',(5*300,2*465),'#eee')
 for j,f in enumerate(frames):
  cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,im=cap.read()
  if not ok:continue
  x0,y0,x1,y1=r['crop'];pi=Image.fromarray(cv2.cvtColor(im[y0:y1,x0:x1],cv2.COLOR_BGR2RGB));pi.thumbnail((300,430));sheet.paste(pi,((j%5)*300,(j//5)*465+30));ImageDraw.Draw(sheet).text(((j%5)*300+4,(j//5)*465+4),f'{cid} f{f} {f/30:.3f}s',font=font,fill='black')
 sheet.save(BASE/(cid+'_event_bracket.png'));cap.release()
