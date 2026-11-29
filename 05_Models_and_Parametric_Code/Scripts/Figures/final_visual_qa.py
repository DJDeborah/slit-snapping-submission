from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
O=R/'_tmp/final_qa';O.mkdir(exist_ok=True)
files=[R/f for e in json.loads((R/'data/SI_readability_changes.json').read_text()) for f in e['files']]
files+=[R/'figures/SI_enlarged/S2_point_rotation_states.png']
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24)
for j in range(0,len(files),6):
 batch=files[j:j+6];w=900;h=1080
 sheet=Image.new('RGB',(3*w,2*h),'#d7dde0');draw=ImageDraw.Draw(sheet)
 for k,p in enumerate(batch):
  im=Image.open(p).convert('RGB');im.thumbnail((w-24,h-64))
  x=(k%3)*w+12;y=(k//3)*h+50
  sheet.paste(im,(x,y));draw.text((x,y-37),p.stem,font=font,fill='black')
 sheet.save(O/f'crop-sheet-{j//6+1:02}.png')
print('Contact sheets',len(list(O.glob('crop-sheet-*'))))
