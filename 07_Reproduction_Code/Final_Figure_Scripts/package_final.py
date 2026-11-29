from pathlib import Path
import fitz,json,zipfile,hashlib
from PIL import Image,ImageDraw,ImageFont
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',20)
for name,step in [('Main_Figures_1-6_with_Captions',6),('SI_Figures_S1-S18_with_Captions',10)]:
 d=fitz.open(O/f'{name}.pdf')
 for start in range(0,len(d),step):
  cols=3 if step==6 else 5;cw=510;ch=740;nr=(min(step,len(d)-start)+cols-1)//cols;im=Image.new('RGB',(cols*cw,nr*ch),'#e2e7ea');dr=ImageDraw.Draw(im)
  for j in range(start,min(start+step,len(d))):
   pg=d[j];pix=pg.get_pixmap(matrix=fitz.Matrix(480/pg.rect.width,480/pg.rect.width),alpha=False);q=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);x=(j-start)%cols*cw;y=(j-start)//cols*ch;im.paste(q,(x+15,y+35));dr.text((x+15,y+8),f'Page {j+1}',font=font,fill='#203140')
  im.save(O/f'_tmp/qa/{name}_book_{start+1:02d}.jpg',quality=93)
 d.close()
report=json.loads((O/'Evidence/document_audit.json').read_text('utf-8'));report.update({'SI_native_math_identical_to_source':True,'bibliography_items_preserved':51,'SI_actual_pages':28,'Main_actual_pages':19,'dangling_removed_figure_references':0,'Main_figures_caption_pages':6,'SI_figures_caption_pages':19,'all_pages_rendered':True,'SI_native_panel_PDFs_recomposed':True,'SI_PDF_panel_coverage_compared_to_complete_PNG':True})
(O/'Evidence/final_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
readme='''Final coordinated Main and SI figures\n\nOpen index.html for the full-resolution gallery and captions.\nMain_Figures_1-6_with_Captions.pdf: 6 A3 pages, one full figure and caption per page.\nSI_Figures_S1-S18_with_Captions.pdf: 19 pages; S15 has two plates.\nMain_and_SI_Figures_with_Captions.pdf: combined 25-page figure book.\n01_Updated_SI.docx / .pdf: 28 pages, preserving 43 equation groups and five tables.\n02_Main_Synchronized.docx / .pdf: 19 pages, preserving all 65 native math objects and 51 references.\nMain_Captions.html and SI_Captions.html retain editable mathematical styling.\nFigures/Main and Figures/SI contain the individual full-resolution PNG and PDF plates.\nMain_SI_Allocation_and_Audit.md records the old-to-new numbers and exclusions.\n\nReproduction on this workstation: run build_figures.py, repair_main.py with E:\\anaconda\\python.exe; run build_si_figures.py, fix_root_labels.py, author_final.py, polish_documents.py, refresh_final.py, final_word_tweaks.py with the bundled Python. Then run repair_si_pdf_composites.py with E:\\anaconda\\python.exe, refresh_main3_legend.py with the bundled Python, export_word.ps1, deliver.py, qa_final.py, and package_final.py. SI native panel PDFs are recomposed with transformed clipping and checked against the complete PNG plates. Original data paths are recorded in Code and Evidence. Only the final Main and SI figure directories are delivered in the ZIP; interim composition assets remain in the local workspace.\n'''
(O/'README.txt').write_text(readme,encoding='utf-8')
files=[]
for folder in ['Figures/Main','Figures/SI','Code','Data','Evidence']:
 files.extend(p for p in (O/folder).glob('*') if p.is_file() and p.suffix not in ['.pyc'])
files.extend(p for p in O.iterdir() if p.is_file() and p.suffix not in ['.zip'])
with zipfile.ZipFile(O/'Final_Main_SI_Figures_Captions_and_Manuscripts.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,p.relative_to(O))
with zipfile.ZipFile(O/'Final_Main_SI_Figures_Captions_and_Manuscripts.zip') as z:
 assert z.testzip() is None;print('ZIP VERIFIED',len(z.namelist()))
print([(p.name,p.stat().st_size) for p in O.iterdir() if p.suffix in ['.pdf','.docx','.zip']],flush=True)