"""Direct PDF deliverables and explicit rendering status, without claiming Word pagination QA."""
from pathlib import Path
import io,json,subprocess,sys,hashlib
from html import escape
from docx import Document
from PIL import Image,ImageDraw,ImageFont
from pypdf import PdfReader,PdfWriter,Transformation
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3,A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,KeepTogether
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[1];TMP=ROOT/'_tmp'
RUNTIME=Path('C:/Users/Dell/.cache/codex-runtimes/codex-primary-runtime/dependencies')
SKILL=Path('F:/codex-home%/plugins/cache/openai-primary-runtime/pdf/26.1112.11217/skills/pdf')
marker=TMP/'pdf_artifact_started.json'
if not marker.exists():
 subprocess.run([str(RUNTIME/'node/bin/node.exe'),str(SKILL/'container_tools/mark_artifact_operation_started.mjs'),'--operation-kind','create','--expected-output-count','3','--output-format','pdf'],cwd=ROOT,check=True)
 marker.write_text('{"count":3,"format":"pdf"}',encoding='utf-8')
pdfmetrics.registerFont(TTFont('ArialTask','C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('ArialTaskBold','C:/Windows/Fonts/arialbd.ttf'))
pdfmetrics.registerFont(TTFont('ChineseTask','C:/Windows/Fonts/simsun.ttc',subfontIndex=0))
caps=json.loads((ROOT/'Data/revised_captions.json').read_text(encoding='utf-8'))
writer=PdfWriter()
for name,cap in caps.items():
 w,h=A3;buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=A3)
 p=Paragraph(escape(cap),ParagraphStyle('caption',fontName='ArialTask',fontSize=10,leading=13,textColor='#243640'))
 pw,ph=p.wrap(w-96,h)
 p.drawOn(c,48,42);c.showPage();c.save();buf.seek(0)
 page=PdfReader(buf).pages[0]
 src=PdfReader(ROOT/'Figures'/(name+'.pdf')).pages[0]
 sw,sh=float(src.mediabox.width),float(src.mediabox.height)
 avail_h=h-42-ph-30-38;scale=min((w-86)/sw,avail_h/sh)
 x=(w-sw*scale)/2;y=h-38-sh*scale
 assert y>42+ph+15
 page.merge_transformed_page(src,Transformation().scale(scale).translate(x,y))
 writer.add_page(page)
writer.write(ROOT/'Figures3_4_redrawn_with_captions.pdf')

def doc_text_pdf(stem,chinese=False):
 d=Document(ROOT/(stem+'.docx'));font='ChineseTask' if chinese else 'ArialTask';bold=font if chinese else 'ArialTaskBold'
 styles={'Normal':ParagraphStyle('Normal',fontName=font,fontSize=10.5,leading=15.8,spaceAfter=7,wordWrap='CJK' if chinese else None),
 'Title':ParagraphStyle('Title',fontName=bold,fontSize=20,leading=27,spaceAfter=14),
 'Heading 1':ParagraphStyle('Heading',fontName=bold,fontSize=14,leading=20,spaceBefore=11,spaceAfter=7,keepWithNext=True)}
 story=[]
 def rich_text(text):
  if not chinese:return escape(text)
  text=text.replace('₂','2')
  runs=[];last=None;buf=''
  for ch in text:
   k='ChineseTask' if 0x2e80<=ord(ch)<=0x9fff or 0xff00<=ord(ch)<=0xffef else 'ArialTask'
   if k!=last and buf:runs.append('<font name="'+last+'">'+escape(buf)+'</font>');buf=''
   last=k;buf+=ch
  if buf:runs.append('<font name="'+last+'">'+escape(buf)+'</font>')
  return ''.join(runs)
 for p in d.paragraphs:
  if not p.text.strip():continue
  if p.paragraph_format.page_break_before:story.append(PageBreak())
  story.append(Paragraph(rich_text(p.text),styles.get(p.style.name,styles['Normal'])))
 def footer(c,d):
  c.setFont(font,8);c.setFillColorRGB(.35,.4,.43);c.drawRightString(A4[0]-48,28,str(d.page))
 SimpleDocTemplate(str(ROOT/(stem+'.pdf')),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=43,bottomMargin=42,title=stem).build(story,onFirstPage=footer,onLaterPages=footer)
doc_text_pdf('Reviewer_response_verified')
doc_text_pdf('Figure3_4_reading_guide_ZH',True)

index={}
for stem in ['Figures3_4_redrawn_with_captions','Reviewer_response_verified','Figure3_4_reading_guide_ZH']:
 pdf=pdfium.PdfDocument(ROOT/(stem+'.pdf'));folder=TMP/('direct_'+stem);folder.mkdir(exist_ok=True)
 page_data=[]
 for i,pg in enumerate(pdf):
  tp=pg.get_textpage();txt=tp.get_text_range();im=pg.render(scale=110/72).to_pil().convert('RGB');im.save(folder/f'page-{i+1}.png')
  page_data.append({'page':i+1,'text':txt,'image':str(folder/f'page-{i+1}.png'),'sha256':hashlib.sha256(im.tobytes()).hexdigest()});tp.close();pg.close()
 index[stem]={'pages':len(pdf),'page_data':page_data};pdf.close();print(stem,len(page_data),'pages',flush=True)
(TMP/'direct_pdf_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
status={'figures3_4':'redrawn from archived numerical data; five specimens included','math_preservation':json.loads((TMP/'structural_checks.json').read_text()),'Word_rendering':'blocked: installed LibreOffice unavailable; native Word ExportAsFixedFormat and SaveAs2 timed out. No native Word pagination verification is claimed.','direct_PDFs':'independently composed PDFs; their page images are retained for visual inspection; these are not evidence of native Word pagination.','inherited_artwork':['Figure1','Figure2','Figure5','Figure6','SI figures'],'open_submission_items':['Figure1 joint-readout strip','Figure2 high-resolution artwork','global inherited-art consistency','Movies S1/S2/S4','native Word main/SI pagination QA']}
(ROOT/'delivery_status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf-8')
# Close only the read-only copies opened by this task; never quit the user's Word.
cleanup="""$ErrorActionPreference='Stop'
$w=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
$w.DisplayAlerts=-1
$prefix=__ROOT__
foreach($d in @($w.Documents)) {if($d.FullName.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase) -and $d.ReadOnly){$name=$d.Name;$d.Close(0);Write-Output ('Closed task read-only copy '+$name)}}
[Runtime.InteropServices.Marshal]::FinalReleaseComObject($w)|Out-Null
""".replace('__ROOT__',"'"+str(ROOT).replace("'","''")+"\\'")
with (TMP/'word_cleanup.log').open('w',encoding='utf-8') as out:
 p=subprocess.Popen(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command',cleanup],stdout=out,stderr=out,creationflags=0x08000000)
 try:p.wait(timeout=15)
 except subprocess.TimeoutExpired:p.kill()
print('Direct PDF deliverables and status saved',flush=True)
