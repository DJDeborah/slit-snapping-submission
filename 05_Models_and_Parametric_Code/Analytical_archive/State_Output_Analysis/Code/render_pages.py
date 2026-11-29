from pathlib import Path
import sys,json,hashlib
import pypdfium2 as pdfium
from PIL import Image,ImageOps,ImageDraw
OUT=Path(__file__).resolve().parents[1]
name=sys.argv[1];qa=OUT/'QA'/name
pdf=pdfium.PdfDocument(qa/(name+'.pdf'));pages=[];texts=[]
for i in range(len(pdf)):
    page=pdf[i];bitmap=page.render(scale=1.7)
    fn=qa/('page-%02d.png'%(i+1));bitmap.to_pil().save(fn);bitmap.close()
    tp=page.get_textpage();texts.append(tp.get_text_range());tp.close();page.close();pages.append(str(fn))
pdf.close()
for stale in qa.glob('page-*.png'):
    if stale.stem[5:].isdigit() and int(stale.stem[5:])>len(pages):
        assert stale.resolve().parent==qa.resolve()
        stale.unlink()
for start in range(0,len(pages),4):
    sheet=Image.new('RGB',(1080,1540),'#dddddd');draw=ImageDraw.Draw(sheet)
    for j,fn in enumerate(pages[start:start+4]):
        im=Image.open(fn);im.thumbnail((524,735))
        x=(j%2)*540+(540-im.width)//2;y=(j//2)*770+25
        sheet.paste(im,(x,y));draw.text(((j%2)*540+12,(j//2)*770+8),f'Page {start+j+1}',fill='black')
    sheet.save(qa/('review-%02d.png'%(start//4+1)))
(qa/'pages_text.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2),encoding='utf-8')
docpath=OUT/'Manuscripts'/(name+'.docx')
if not docpath.exists(): docpath=Path(json.loads((qa/'word_render.json').read_text(encoding='utf-8-sig'))['source'])
(qa/'render_manifest.json').write_text(json.dumps({'docx_sha256':hashlib.sha256(docpath.read_bytes()).hexdigest(),'pages':pages,'page_count':len(pages),'visual_review_pending':True},indent=2),encoding='utf-8')
print(name,len(pages),'pages')
