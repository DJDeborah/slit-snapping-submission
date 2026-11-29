from pathlib import Path
import hashlib, json, cv2
from PIL import Image, ImageDraw
ROOT=Path('F:/codex/2026-09-14/create-an-image-of');OUT=ROOT/'outputs/Shape_Led_Manuscript_2026-10-06'
BASE=ROOT/'outputs/Section_Experiment_2026-09-15/Materials'
records=[]
N2BASE=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/asymmetric bc experiment')
for case,name in [('EXP_RR_TcBr','a7540c41aad1dea1cd1375ea6adcbdeb.mp4'),('EXP_RR_TrBc','a374b0fb9611fadfa7d13ec597425f24.mp4'),('EXP_RL_TcBr','0b472c69ecfa0ac340942f75306b3785.mp4'),('EXP_RL_TrBc','f17b03ccc60fe11eaaf897a65e3ac8e7.mp4')]:
 p=N2BASE/name;cap=cv2.VideoCapture(str(p));fps=cap.get(cv2.CAP_PROP_FPS);n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));cap.release()
 records.append({'case':case,'cohort':'N2','path':str(p),'kind':'raw experiment acquisition','analytical_animation':False,'fps':fps,'frames':n,'duration_s':n/fps if fps else None,'dimensions':[w,h],'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for cohort,sub,count in [('N3','02_N3_boundary_and_transfer',8),('N4','03_N4_boundary_and_modes',18)]:
 for i in range(1,count+1):
  case=f'{3 if cohort=="N3" else 4}slit_{"15-2" if cohort=="N4" and i==15 else i}'
  for name,kind in [('raw.mp4','raw experiment acquisition'),('tracking_overlay.mp4','generated overlay of actual experimental frames')]:
   p=BASE/sub/case/'video'/name
   if not p.exists():continue
   cap=cv2.VideoCapture(str(p));fps=cap.get(cv2.CAP_PROP_FPS);n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT));cap.release()
   records.append({'case':case,'cohort':cohort,'path':str(p),'kind':kind,'analytical_animation':False,'fps':fps,'frames':n,'duration_s':n/fps if fps else None,'dimensions':[w,h],'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for case,inds in [('3slit_4',[0,200,500,900]),('4slit_5',[0,261,265,269]),('4slit_14',[0,300,600,900])]:
 v=next(x for x in records if x['case']==case and x['kind']=='raw experiment acquisition');cap=cv2.VideoCapture(v['path']);tiles=[]
 cache={}
 for k in range(min(max(inds),v['frames']-1)+1):
  ok,im=cap.read()
  if not ok:raise RuntimeError(f'Sequential decode failed {case} frame{k}')
  if k in inds:cache[k]=im.copy()
 for k in inds:
  if k>=v['frames']:continue
  im=cache[k]
  f=OUT/'Data/Experiment_Frames'/f'{case}_frame_{k:04d}.png';cv2.imwrite(str(f),im)
  pic=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));pic.thumbnail((250,300));tile=Image.new('RGB',(260,325),'white');tile.paste(pic,((260-pic.width)//2,22));ImageDraw.Draw(tile).text((4,4),f'{case} k={k}, t={k/v["fps"]:.3f}s',fill='black');tiles.append(tile)
 cap.release();sheet=Image.new('RGB',(260*len(tiles),325),'white')
 for j,pic in enumerate(tiles):sheet.paste(pic,(j*260,0))
 sheet.save(OUT/'QA'/f'{case}_raw_video_inspection.png')
(OUT/'Data/EXPERIMENT_MOVIE_INVENTORY.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print(json.dumps({'movies':len(records),'raw_movies':sum(r['kind']=='raw experiment acquisition' for r in records),'overlays':sum(r['kind'].startswith('generated')for r in records)}))
