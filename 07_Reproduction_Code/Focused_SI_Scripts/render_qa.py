from pathlib import Path
import sys,json,re,hashlib
sys.stdout.reconfigure(encoding='utf-8')
from PIL import Image,ImageDraw,ImageFont
import pypdfium2 as pdfium
from pypdf import PdfReader
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
report={}
for src in sorted((O/'_tmp').glob('0*.pdf')):
 out=O/'_tmp/qa'/src.stem;out.mkdir(exist_ok=True,parents=True)
 pdf=pdfium.PdfDocument(str(src));reader=PdfReader(src);texts=[];pages=[];caps={}
 for i in range(len(pdf)):
  im=pdf[i].render(scale=1.5).to_pil().convert('RGB');im.save(out/f'page-{i+1:03d}.png');pages.append(im)
  t=reader.pages[i].extract_text() or '';texts.append(t)
  for n in re.findall(r'(?m)^Figure S(\d+)\.',t):caps[n]=i+1
 for start in range(0,len(pages),9):
  sheet=Image.new('RGB',(1530,2130),'#e9e9e9');dr=ImageDraw.Draw(sheet)
  for j,im in enumerate(pages[start:start+9]):
   q=im.copy();q.thumbnail((490,680));x=j%3*510;y=j//3*710;sheet.paste(q,(x+(510-q.width)//2,y+25));dr.text((x+10,y+4),str(start+j+1),font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17),fill='black')
  sheet.save(out/f'sheet-{start//9+1:02d}.jpg',quality=92)
 report[src.stem]={'pages':len(pdf),'figure_caption_pages':caps,'thin_pages':[(i+1,len(t)) for i,t in enumerate(texts) if len(t.strip())<120], 'figure_page_words':{n:len(texts[p-1].split()) for n,p in caps.items()}}
 (out/'text.txt').write_text('\n\n'.join(f'PAGE {i+1}\n{t}' for i,t in enumerate(texts)),encoding='utf-8')
(O/'Evidence/render_qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
