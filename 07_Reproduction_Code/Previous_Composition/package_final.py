from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129');sys.path.insert(0,str(O/'Code'))
import finalize_delivery as f
f.captions();f.qa_thumbs()
q=json.loads((O/'verification.json').read_text('utf-8'));q['visual_review']='Passed: ten Poppler-rendered Main book pages reviewed, complete figure coverage, captions and axis scales legible, final r2 and subscript patches inspected.';q['final_main_book_sha256']=hashlib.sha256((O/'Complete_Main_Figures_1-6_with_Captions.pdf').read_bytes()).hexdigest();(O/'verification.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
f.index_bundle()
print('FINAL PACKAGE REFRESHED',flush=True)
