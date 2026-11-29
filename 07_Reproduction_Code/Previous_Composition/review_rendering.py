from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import fitz
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129');Q=O/'_tmp/qa'
imgs=sorted(Q.glob('captions-*.png'));out=Image.new('RGB',(440*len(imgs),640),'#dce3e6')
for i,p in enumerate(imgs):
 im=Image.open(p);im.thumbnail((425,605));out.paste(im,(i*440+7,26));ImageDraw.Draw(out).text((i*440+10,6),p.stem,fill='#203140')
out.save(Q/'Captions_ContactSheet.jpg',quality=95)
d=fitz.open(O/'Panels/Figure_6_part1.pdf');pix=d[0].get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(120,78,160,101),alpha=False);pix.save(Q/'r2_final.png');d.close()
im=Image.open(Q/'book-07.png');im.crop((0,round(im.height*.55),im.width,im.height)).save(Q/'Caption5_final.png')
