from pathlib import Path
import json,sys,re,io,html,zipfile,hashlib,shutil
import fitz
from PIL import Image,ImageDraw,ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
sys.stdout.reconfigure(encoding='utf-8')
for name,fn in [('Arial','arial.ttf'),('Arial-Bold','arialbd.ttf'),('Arial-Italic','ariali.ttf'),('Arial-BoldItalic','arialbi.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+fn))
pdfmetrics.registerFontFamily('Arial',normal='Arial',bold='Arial-Bold',italic='Arial-Italic',boldItalic='Arial-BoldItalic')
M=json.loads((O/'Data/final_main_captions.json').read_text('utf-8'));S=json.loads((O/'Data/final_si_captions.json').read_text('utf-8'))
def sc(n):return f'<b>Figure S{n}. {S[str(n)]["title"]}.</b> '+S[str(n)].get('caption_markup',S[str(n)]['caption'])
main=[(f'Figure {n}',O/f'Figures/Main/Figure_{n}.pdf',M[str(n)]) for n in range(1,7)]
si=[]
for n in range(1,19):
 if n==15:
  si.append(('Figure S15',O/'Figures/SI/Figure_S15_part1.pdf',sc(15)))
  si.append(('Figure S15 continued',O/'Figures/SI/Figure_S15_part2.pdf','<b>Figure S15 continued.</b> Panels j–r show classes D–F. Observer definitions, colors and full-record force normalization are the same as in panels a–i. The complete sixteen-placement matrix is retained in Main Figure 6d.'))
 else:si.append((f'Figure S{n}',O/f'Figures/SI/Figure_S{n:02d}.pdf',sc(n)))
def book(rows,name,size):
 out=fitz.open();W,H=size;margin=35;w=W-2*margin
 style=ParagraphStyle('Caption',fontName='Arial',fontSize=10.0 if W>700 else 9.0,leading=13 if W>700 else 11.5,textColor='#182936')
 for k,(title,path,caption) in enumerate(rows):
  para=Paragraph(caption,style);_,ph=para.wrap(w,H);avail=H-2*margin-31-ph-18
  src=fitz.open(path);r=src[0].rect;fac=min(w/r.width,avail/r.height);iw,ih=r.width*fac,r.height*fac
  pg=out.new_page(width=W,height=H);pg.show_pdf_page(fitz.Rect((W-iw)/2,margin+23,(W+iw)/2,margin+23+ih),src,0);src.close()
  bio=io.BytesIO();c=canvas.Canvas(bio,pagesize=(W,H));c.setFont('Arial-Bold',11);c.setFillColorRGB(.13,.19,.24);c.drawString(margin,H-margin+2,title);c.setFont('Arial',8);c.setFillColorRGB(.4,.46,.5);c.drawRightString(W-margin,H-margin+2,'Final coordinated figures | 29 November 2026')
  para.drawOn(c,margin,H-(margin+23+ih+17)-ph);c.setFont('Arial',8);c.drawRightString(W-margin,16,str(k+1));c.save()
  overlay=fitz.open(stream=bio.getvalue(),filetype='pdf');pg.show_pdf_page(pg.rect,overlay,0);overlay.close()
 out.save(O/name,deflate=True,garbage=4);out.close()
book(main,'Main_Figures_1-6_with_Captions.pdf',(841.89,1190.55))
book(si,'SI_Figures_S1-S18_with_Captions.pdf',(595.28,841.89))
a=fitz.open()
for name in ['Main_Figures_1-6_with_Captions.pdf','SI_Figures_S1-S18_with_Captions.pdf']:
 d=fitz.open(O/name);a.insert_pdf(d);d.close()
a.save(O/'Main_and_SI_Figures_with_Captions.pdf',deflate=True);a.close()
def contact(rows,dest,cols=2,cw=800,ch=900):
 nr=(len(rows)+cols-1)//cols;im=Image.new('RGB',(cols*cw,nr*ch),'#e4e8eb');dr=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24)
 for i,(title,path,_) in enumerate(rows):
  p=path.with_name(path.stem+'_preview.png');q=Image.open(p).convert('RGB');q.thumbnail((cw-26,ch-60));x=i%cols*cw;y=i//cols*ch;im.paste(q,(x+(cw-q.width)//2,y+42));dr.text((x+15,y+9),title,font=font,fill='#203140')
 im.save(dest,quality=94)
contact(main,O/'All_Main_Figures_Overview.jpg',3,750,900)
for start in range(0,len(si),6):contact(si[start:start+6],O/f'_tmp/qa/SI_Figures_{start+1:02d}.jpg',2,900,850)
# Preserved and removed evidence remains traceable without recreating deleted SI panels.
mp={2:1,3:2,4:3,5:4,6:5,7:6,8:7,9:8,10:9,11:10,12:11,13:12,14:13,16:14,18:15,21:16,22:17,23:18}
notes='''# Final Main/SI figure allocation\n\nSix Main figures and eighteen SI figure numbers (S15 has two plates).\n\nMain 1 remains unchanged. Main 2 stacks and expands b/c. Main 3 combines the end-exchange comparison (a–h) and the former width-study Figure 4 (i–n), retaining photographs, end profiles, curves and neck sections. Main 4 is former Figure 5a–i. Main 5 is former Figure 5j–x, relabeled a–o. Main 6 contains only the accepted former part 1, panels a–d. The other two Main 6 plates appear as Figure S15 in Section S11.\n\nOld SI artwork S1 is removed; its dimensions, definitions and equation are retained. Old S15 duplicates force and sparse-marker records now in Main 5 and is removed; frame registration and Table S3 remain. Old S17 duplicates Main 6d and is removed. Old S19 and S20 are removed as requested; their original files are preserved. The C0 comparison paragraph citing old S20 is also removed from Main. New S14 retains the geometric placement catalog, distinct from the measured/transported histories in Main 6d.\n\nOld S13 remains as new S12: it is a separate RR/RL experimental cohort. Old S14 becomes new S13: photographs and force–marker projections only; the full force–travel records are Main 5j,k. The former Main 6 continuation uses one complete-record peak denominator per class, throughout new S15.\n\nThe former S11 position map becomes S10. All 237 displayed histories are classified. Its prior “Unresolved history” legend belonged to the unshown width scan; the two unbracketed width records are identified in the SI text and audit. No unsuccessful classification has been renamed as a successful result.\n\nP is compression-positive reaction; E* is an energy scale. P/E* and d(p2/E*)/dU have units mm^-1; Pi/E* is dimensionless. Multipliers are placed beside their axes. U, Ujaw and Uimg remain distinct, as do model mean-mouth displacement xi, tracked head hi and ink marker xMi. Model endpoint jumps and finite video brackets are not interchangeable. Specimen colors, class colors and site colors have separate local legends. Slit guides remain short black lines.\n\n## Old to final SI numbers\n\n'''
notes+='\n'.join(f'- Old S{k} → S{v}' for k,v in mp.items())+'\n\nOriginal source packages and local source recordings remain unchanged. The output folder contains reproducible scripts and copies of registered tabular data.\n'
(O/'Main_SI_Allocation_and_Audit.md').write_text(notes,encoding='utf-8')
style='<style>body{font:16px/1.6 Arial;color:#203140;max-width:1450px;margin:35px auto}img{max-width:100%;background:white}figure{margin:30px 0;border-top:1px solid #ccd6dc;padding-top:20px}figcaption{max-width:1150px}a{color:#087984}</style>'
s='<!doctype html><meta charset="utf-8">'+style+'<h1>Final Main and SI figures</h1><p>6 Main figures; 18 SI figures. The two symmetry continuation plates are Figure S15.</p><p><a href="Main_and_SI_Figures_with_Captions.pdf">Combined figure PDF</a> · <a href="01_Updated_SI.docx">Updated SI Word</a> · <a href="02_Main_Synchronized.docx">Synchronized Main Word</a> · <a href="Main_SI_Allocation_and_Audit.md">Allocation and audit</a></p>'
for title,p,c in main+si:
 rel=p.relative_to(O).as_posix();s+=f'<figure><h2>{title}</h2><a href="{rel}"><img src="{rel[:-4]}_preview.png"></a><p><a href="{rel}">PDF</a> · <a href="{rel[:-4]}.png">Full-resolution PNG</a></p><figcaption>{c}</figcaption></figure>'
(O/'index.html').write_text(s,encoding='utf-8')
# Evidence ledger and reproducibility inventory.
evidence=[]
for p in sorted((O/'Data').glob('*')):
 if p.is_file():evidence.append({'file':p.relative_to(O).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(O/'Evidence/data_manifest.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
(O/'writing-audit.md').write_text('Main/SI scope checked against the accepted panel decisions. All six Main figures and eighteen SI captions are present. Native Main equations are byte-equivalent to the synchronized source; SI retains 43 equation groups and five numbered tables. Experimental brackets, numerical branches, transported histories and conceptual analogies are distinguished. Global completeness, exact dynamic landing, absolute calibration of archived assembly forces, and replicated uncertainty are not claimed. Final visual and page-count audit is recorded separately.\n',encoding='utf-8')
print('FIGURE BOOKS, OVERVIEWS, CAPTIONS AND INDEX READY',flush=True)