from pathlib import Path
import fitz,json,hashlib,shutil,re
from PIL import Image,ImageDraw,ImageFont
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',20)
report={}
for name in ['01_Updated_SI','02_Main_Synchronized']:
 p=O/f'_tmp/{name}.pdf';d=fitz.open(p);rows=[]
 for i,pg in enumerate(d):
  pix=pg.get_pixmap(matrix=fitz.Matrix(1.1,1.1),alpha=False);dst=O/f'_tmp/qa/{name}_{i+1:02d}.png';pix.save(dst);t=pg.get_text();rows.append({'page':i+1,'chars':len(t),'images':len(pg.get_images()),'start':t[:120],'end':t[-120:]})
 for start in range(0,len(d),12):
  im=Image.new('RGB',(2080,2280),'#dfe5e8');dr=ImageDraw.Draw(im)
  for j in range(start,min(start+12,len(d))):
   q=Image.open(O/f'_tmp/qa/{name}_{j+1:02d}.png');q.thumbnail((500,708));x=(j-start)%4*520;y=(j-start)//4*760;im.paste(q,(x+10,y+35));dr.text((x+12,y+6),f'{name[:2]} / {j+1}',font=font,fill='#203140')
  im.save(O/f'_tmp/qa/{name}_contact_{start+1:02d}.jpg',quality=94)
 report[name]={'pages':len(d),'page_summary':rows};shutil.copy2(p,O/f'{name}.pdf');d.close()
assert report['01_Updated_SI']['pages']<=30,report['01_Updated_SI']['pages']
for name in ['Main_Figures_1-6_with_Captions','SI_Figures_S1-S18_with_Captions']:
 d=fitz.open(O/f'{name}.pdf');report[name]={'pages':len(d),'text_characters':[len(p.get_text()) for p in d]};d.close()
# The figure 3 SVG is generated from the accepted final PDF, superseding the layout draft.
d=fitz.open(O/'Figures/Main/Figure_3.pdf');(O/'Figures/Main/Figure_3.svg').write_text(d[0].get_svg_image(),encoding='utf-8');d.close()
(O/'Evidence/render_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v['pages'] for k,v in report.items()}),flush=True)