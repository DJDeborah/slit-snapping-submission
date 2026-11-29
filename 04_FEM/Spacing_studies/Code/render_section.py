from pathlib import Path
import os,sys,subprocess,json
import pypdfium2 as pdfium
ROOT=Path(__file__).resolve().parents[1];QA=ROOT/'QA/Word';QA.mkdir(parents=True,exist_ok=True)
DOCX=ROOT/'Manuscripts/Controlled_Multislit_Main_and_SI_Section.docx';PDF=QA/(DOCX.stem+'.pdf')
renderer=Path('F:/codex-home%/plugins/cache/openai-primary-runtime/documents/26.1015.12040/skills/documents/render_docx.py');env=dict(os.environ);env['PATH']=''
r=subprocess.run([sys.executable,str(renderer),str(DOCX),'--output_dir',str(QA),'--emit_pdf'],env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
(QA/'packaged_renderer.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf-8')
route='packaged_renderer'
if r.returncode:
 route='hidden_Word_COM_and_bundled_pdfium';ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
 helper=ROOT.parent/'Multi_Slit_Event_Shapes_20261020/Code/export_addendum_word_pdf.ps1'
 w=subprocess.run([str(ps),'-NoProfile','-File',str(helper),'-DocumentPath',str(DOCX),'-PdfPath',str(PDF)],capture_output=True,text=True,encoding='utf-8',errors='replace')
 (QA/'word_export.log').write_text(w.stdout+'\n'+w.stderr,encoding='utf-8')
 if w.returncode:raise RuntimeError(w.stderr)
pdf=pdfium.PdfDocument(PDF);files=[]
for i in range(len(pdf)):
 page=pdf[i];bitmap=page.render(scale=1.75);p=QA/('page-%02d.png'%(i+1));bitmap.to_pil().save(p);bitmap.close();page.close();files.append(str(p))
pdf.close();result=dict(route=route,pages=files,page_count=len(files),pdf=str(PDF),visual_review_pending=True)
(QA/'render_manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
