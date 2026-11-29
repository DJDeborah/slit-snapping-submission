from pathlib import Path
import sys,json,hashlib,io,math
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129');sys.path.insert(0,str(O/'Code'))
import build_complete as b
import fitz
from PIL import Image,ImageDraw,ImageFont
import numpy as np,pandas as pd
b.patch1();b.thumb(O/'Figures/Figure_1.png',O/'Figures/Figure_1_preview.png')
# Replace only the raster labels R2 in the retained unit-operation schematic.
p=O/'Panels/Figure_6_part1.pdf';d=fitz.open(p);pg=d[0]
for x,y in [(131,88.0),(151,93.4)]:
 pg.draw_rect(fitz.Rect(x-(6.8 if x==151 else 4.3),y-4.6,x+4.2,y+3.1),color=None,fill=(1,1,1),overlay=True)
 pg.insert_text((x-3.1,y+1.7),'r',fontname='tiit',fontsize=7.5,overlay=True)
 pg.insert_text((x+.6,y+2.9),'2',fontname='tiro',fontsize=4.4,overlay=True)
t=O/'_tmp/Figure_6_core_corrected.pdf';d.save(t,deflate=True,garbage=4);d.close();p.write_bytes(t.read_bytes())
b.combine([p,O/'Panels/Figure_6_part2.pdf',O/'Panels/Figure_6_part3.pdf'],O/'Figures/Figure_6.pdf',gap=24)
b.render(O/'Figures/Figure_6.pdf',O/'Figures/Figure_6.png')
m=json.loads((O/'Data/build_manifest.json').read_text('utf-8'))
for n in [1,6]:
 fp=O/f'Figures/Figure_{n}.png';m['figures'][str(n)]['sha256_png']=b.sha(fp);m['figures'][str(n)]['size']=list(Image.open(fp).size)
(O/'Data/build_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
print('FINAL NOTATION PATCHES APPLIED',flush=True)


