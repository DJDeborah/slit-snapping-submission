from pathlib import Path
import os,sys,subprocess,json,hashlib,shutil
import pypdfium2 as pdfium
OUT=Path(__file__).resolve().parents[1]
def main():
 renderer=Path('F:/codex-home%/plugins/cache/openai-primary-runtime/documents/26.1015.12040/skills/documents/render_docx.py')
 names=['Complete_Main_20261020','Complete_Supporting_Information_20261020']
 if len(sys.argv)>1:names=[sys.argv[1]]
 for name in names:
  doc=OUT/'Manuscripts'/(name+'.docx');qa=OUT/'QA'/name;qa.mkdir(exist_ok=True);pdf=qa/(name+'.pdf')
  log=qa/'packaged_renderer.log'
  known_unavailable=log.exists() and 'LibreOffice soffice.exe was not found on PATH' in log.read_text() and shutil.which('soffice.exe') is None
  run=None
  if not known_unavailable:
   run=subprocess.run([sys.executable,str(renderer),str(doc),'--output_dir',str(qa),'--emit_pdf'],capture_output=True,text=True,encoding='utf-8',errors='replace')
   log.write_text(run.stdout+'\n'+run.stderr,encoding='utf-8')
  route='packaged'
  if known_unavailable or run.returncode:
   route='hidden owned Word COM export then bundled pdfium'
   helper=OUT.parent/'Multi_Slit_Event_Shapes_20261020/Code/export_addendum_word_pdf.ps1'
   ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
   run=subprocess.run([str(ps),'-NoProfile','-File',str(helper),'-DocumentPath',str(doc),'-PdfPath',str(pdf)],capture_output=True,text=True,encoding='utf-8',errors='replace')
   (qa/'word_export.log').write_text(run.stdout+'\n'+run.stderr,encoding='utf-8')
   if run.returncode:raise RuntimeError(run.stderr)
  document=pdfium.PdfDocument(pdf);files=[];page_text=[]
  for i in range(len(document)):
   page=document[i];bitmap=page.render(scale=1.75);dest=qa/('page-%02d.png'%(i+1));bitmap.to_pil().save(dest);bitmap.close()
   text=page.get_textpage();page_text.append(text.get_text_range());text.close();page.close();files.append(str(dest))
  document.close()
  (qa/'pages_text.json').write_text(json.dumps(page_text,indent=2,ensure_ascii=False),encoding='utf-8')
  (qa/'render_manifest.json').write_text(json.dumps(dict(docx_sha256=hashlib.sha256(doc.read_bytes()).hexdigest(),route=route,pages=files,page_count=len(files),visual_review_pending=True),indent=2),encoding='utf-8')
  print(name,len(files),'pages',flush=True)
if __name__=='__main__':main()
