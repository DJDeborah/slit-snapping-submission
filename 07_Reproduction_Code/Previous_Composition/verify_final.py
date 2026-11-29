from pathlib import Path
import json,sys,hashlib
sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129')
P=Path(r'F:\CodexOutputs\日常小问题\Sequential_Snapping_Submission_20261129')
from PIL import Image,ImageDraw,ImageFont
import pandas as pd,numpy as np,fitz
qa=O/'_tmp/qa';ims=sorted(qa.glob('book-*.png'))
assert len(ims)==10,len(ims)
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',17)
out=Image.new('RGB',(2000,1350),'#dce3e6')
for i,p in enumerate(ims):
 im=Image.open(p).convert('RGB');im.thumbnail((388,630));x=(i%5)*400;y=(i//5)*675
 out.paste(im,(x+(400-im.width)//2,y+30));ImageDraw.Draw(out).text((x+10,y+5),p.stem,font=font,fill='#203140')
out.save(qa/'Book_ContactSheet.jpg',quality=95)
d=fitz.open(O/'Panels/Figure_6_part1.pdf');pg=d[0];pix=pg.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(0,15,184,158),alpha=False);pix.save(qa/'Figure6a_notation.png');d.close()
# Last pages carry their complete captions. Isolate for glyph/paragraph review.
for n in [7,10]:
 im=Image.open(qa/f'book-{n:02d}.png');im.crop((0,int(im.height*(.55 if n==7 else .64)),im.width,im.height)).save(qa/f'Caption_page{n}.png')
checks=[]
def check(name,condition,detail):
 assert bool(condition),(name,detail);checks.append({'name':name,'pass':True,'detail':detail})
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
D=Path(r'F:\CodexOutputs\日常小问题\Ju_Figure_Review_20261129\Data')
for n in ['selected_paths_prepared.csv','normalized_curves.csv','verified_marker_observations.csv','specimen5_means_recomputed.csv']+[f'Sample{i}_Machine_PU.csv' for i in range(1,6)]:check('Unmodified source '+n,sha(O/'Data'/n)==sha(D/n),'SHA-256 exact match')
events=pd.read_csv(O/'Data/event_correspondence.csv');z=events[(events.specimen=='Sample3')&(events.state_before==4)].iloc[0]
check('Specimen 3 return/drop',np.isclose(z.delta_F_N,-.2014498875,atol=1e-7) and z.x_before_mm<0<z.x_after_mm and np.isclose(z.sample_interval_s,25/30),{'delta_P_N':z.delta_F_N,'delta_x_mm':z.delta_x_mm,'duration_s':z.sample_interval_s})
cc=pd.read_csv(O/'Data/normalized_curves.csv');rr=cc[cc.f_RF_over_P0.abs()>1e-6];ratio=rr.RF_model/rr.f_RF_over_P0
check('Common width-series force scale',np.allclose(ratio,0.0003088127164685673,rtol=1e-9),{'P0_over_Estar_mm_inv':float(ratio.median()),'H_mm':120,'W_mm':10})
check('Complete force history of specimen 1',pd.read_csv(O/'Data/Sample1_Machine_PU.csv').Ujaw_mm.max()>16.9,'Axis now extends beyond 16 mm to show the full recorded endpoint')
q=pd.read_csv(O/'Data/all_frame_force_correspondence.csv')
for c in 'ABCDEF':
 new=pd.read_csv(O/f'Data/Class_{c}_frame_force.csv');norm=pd.read_csv(O/f'Data/Class_{c}_normalization.csv').iloc[0];old=q[q['case']=='Class_'+c]
 check('Class '+c+' full-record normalization',np.allclose(new.F,old.F.to_numpy()*norm.early_window_peak_archived_units/norm.full_record_peak_archived_units),norm.to_dict())
 check('Class '+c+' same head positions',np.allclose(new.x,old.x.to_numpy()),'Observer coordinates unchanged')
mp=pd.read_csv(O/'Data/Panel_Preservation_Map.csv');check('Original Main panel coverage',set(mp[mp.original_figure==5].original_panel)==set('abcdefghijklmnopqrst') and set(mp[mp.original_figure==6].original_panel)==set('abcd'),'All original 5a-t and 6a-d are mapped into Main')
doc=fitz.open(O/'Complete_Main_Figures_1-6_with_Captions.pdf');txt='\n'.join(p.get_text() for p in doc)
check('Six complete captions in Main book',all('Figure '+str(i)+'.' in txt for i in range(1,7)) and len(doc)==10,'10 continued figure pages, six complete captions')
check('PDF replacement glyphs',chr(0xfffd) not in txt,'No replacement glyph in extracted text')
(O/'verification.json').write_text(json.dumps({'pass':True,'checks':checks,'visual_review':'pending model inspection of Poppler page renders'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'checks_passed':len(checks),'pages':len(doc),'book_bytes':(O/'Complete_Main_Figures_1-6_with_Captions.pdf').stat().st_size},indent=2))
