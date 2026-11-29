from pathlib import Path
import json,sys
import pypdfium2 as pdfium
from pypdf import PdfReader
from PIL import Image,ImageOps,ImageDraw
r=Path(__file__).resolve().parents[1]; dest=r/'_tmp/final_rendered';dest.mkdir(exist_ok=True)
p=r/'_tmp/Word_Render.pdf'; doc=pdfium.PdfDocument(str(p));texts=PdfReader(p)
meta=[];thumbs=[]
for k,page in enumerate(doc):
    im=page.render(scale=1.65).to_pil().convert('RGB');out=dest/f'page-{k+1}.png';im.save(out)
    txt=texts.pages[k].extract_text();meta.append(dict(page=k+1,width=im.width,height=im.height,chars=len(txt),text=txt))
    th=im.copy();th.thumbnail((280,400));can=Image.new('RGB',(300,425),'#e6e6e6');can.paste(th,((300-th.width)//2,20));ImageDraw.Draw(can).text((10,405),str(k+1),fill='black');thumbs.append(can)
cols=4;rows=(len(thumbs)+cols-1)//cols;mont=Image.new('RGB',(300*cols,425*rows),'white')
for k,im in enumerate(thumbs):mont.paste(im,((k%cols)*300,(k//cols)*425))
mont.save(dest/'montage.png');(r/'QA/Rendered_Page_Text.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
print('Rendered',len(doc),'pages',flush=True)
