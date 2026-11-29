from pathlib import Path
import json,re,hashlib,zipfile
from lxml import etree as ET
from PIL import Image,ImageDraw,ImageFont
import pypdfium2 as pdfium
ROOT=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
report={}
for stem in ['Main_revised','Main_figures_and_captions','SI_revised']:
 folder=ROOT/'_tmp'/stem;folder.mkdir(exist_ok=True)
 doc=pdfium.PdfDocument(ROOT/'_tmp'/(stem+'.pdf'));texts=[];pages=[]
 for i in range(len(doc)):
  pg=doc[i];tp=pg.get_textpage();text=tp.get_text_range();texts.append(text);im=pg.render(scale=110/72).to_pil().convert('RGB');im.save(folder/f'page-{i+1:03}.png');pages.append({'page':i+1,'chars':len(text.strip()),'text':text,'size':im.size});tp.close();pg.close()
 doc.close();alltext='\n'.join(texts);(folder/'extracted.txt').write_text(alltext,encoding='utf-8')
 for j in range(0,len(pages),4):
  ims=[Image.open(folder/f'page-{k+1:03}.png') for k in range(j,min(j+4,len(pages)))];w,h=ims[0].size;sheet=Image.new('RGB',(w*2+30,h*2+75),'#d8d8d8');dr=ImageDraw.Draw(sheet)
  for k,im in enumerate(ims):
   x=10+(k%2)*(w+10);y=30+(k//2)*(h+30);sheet.paste(im,(x,y));dr.text((x,y-22),f'{stem}  {j+k+1}',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17),fill='black')
  sheet.save(folder/f'sheet-{j//4+1:02}.png')
 with zipfile.ZipFile(ROOT/(stem+'.docx')) as z:
  root=ET.fromstring(z.read('word/document.xml'));eqs=[]
  for t in root.findall('.//w:tbl',NS):
   cells=t.findall('./w:tr/w:tc',NS)
   for c in cells:
    s=''.join(c.xpath('.//w:t/text()',namespaces=NS)).strip()
    if re.fullmatch(r'\((S)?\d+[a-z]?\)',s):eqs.append(s)
  comments=ET.fromstring(z.read('word/comments.xml')) if 'word/comments.xml' in z.namelist() else None
  report[stem]={'pages':len(pages),'near_empty_pages':[p['page'] for p in pages if p['chars']<100],'equation_numbers':eqs,'equation_duplicates':sorted(set(x for x in eqs if eqs.count(x)>1)),'comments':len(comments) if comments is not None else 0,'broken_reference_text':bool(re.search('Error!|Reference source not found|Bookmark not defined',alltext)),'page_index':pages}
 print(stem,'pages',len(pages),'near-empty',report[stem]['near_empty_pages'],'duplicate eqs',report[stem]['equation_duplicates'],flush=True)
(ROOT/'_tmp/document_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
