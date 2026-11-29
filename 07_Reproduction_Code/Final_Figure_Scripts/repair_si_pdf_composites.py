from pathlib import Path
import json, hashlib
import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
FO=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
P=O/'_tmp/panels';Q=FO/'_tmp/panels';MM=72/25.4
manifest={r['number']:r for r in json.loads((FO/'Evidence/final_manifest.json').read_text('utf-8'))}
panels=json.loads((FO/'Evidence/panel_manifest.json').read_text('utf-8'))
layouts={
9:[(0,0,82,79),(84,0,82,79),(0,82,82,79),(84,82,82,79),(0,162,166,17)],
10:[(0,0,82,69),(84,0,82,69),(0,72,82,80),(84,72,82,80),(0,153,166,18)],
11:[(0,0,166,58),(0,61,82,79),(84,61,82,79)],
14:[(0,0,82,73),(84,0,82,73),(0,76,82,73),(84,76,82,73),(0,150,166,17)],
15:[(0,0,82,76),(84,0,82,76),(0,79,82,76),(84,79,82,76),(0,156,166,17)]}
def grid(keys):
 out=[];y=0
 for j in range(0,len(keys),2):
  row=keys[j:j+2]
  out.extend((k*84,y,panels[p]['w'],panels[p]['h']) for k,p in enumerate(row))
  y+=max(panels[p]['h'] for p in row)+3
 return out
specs={}
for new,old in {1:2,4:5,5:7,6:8,7:9,8:10,9:11,14:6,16:14,17:15,18:16}.items():
 keys=manifest[old]['panels'];specs[new]=(Q,keys,layouts.get(old) or grid(keys),old not in [2,6])
specs[2]=(P,['root_curv_final','root_energy_final'],[(0,0,82,79),(84,0,82,79)],True)
specs[3]=(P,['interaction_final_0','interaction_final_1','carrier0','carrier1'],[(0,0,82,79),(84,0,82,79),(0,82,82,79),(84,82,82,79)],True)
specs[10]=(P,['pos_final2','pos_final3','legend_position_final'],[(0,0,82,87),(84,0,82,87),(0,89,166,42)],True)
specs[11]=(P,['lower_all','lower_onsets','upper_final'],[(0,0,82,78),(84,0,82,78),(0,81,166,71)],True)
records=[]
for n,(folder,keys,layout,letters) in sorted(specs.items()):
 W=max(x+w for x,y,w,h in layout);H=max(y+h for x,y,w,h in layout)
 doc=fitz.open();page=doc.new_page(width=W*MM,height=H*MM);sources=[]
 for i,(key,(x,y,w,h)) in enumerate(zip(keys,layout)):
  source=folder/f'{key}.pdf';native=fitz.open(source)
  assert len(native)==1
  page.show_pdf_page(fitz.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),native,0)
  if letters and not key.startswith('legend_'):page.insert_text(((x+.5)*MM,y*MM+10),chr(97+i),fontname='hebo',fontsize=11)
  sources.append({'panel':key,'path':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'placement_mm':[x,y,w,h]});native.close()
 target=O/f'Figures/SI/Figure_S{n:02d}.pdf';doc.save(target,deflate=True,garbage=4);doc.close()
 # Independently render the PDF and compare ink coverage in every panel with the complete PNG.
 doc=fitz.open(target);page=doc[0];pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
 rendered=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
 reference=Image.open(target.with_suffix('.png')).convert('RGB').resize(rendered.size,Image.Resampling.LANCZOS)
 a=np.asarray(rendered);b=np.asarray(reference);measure=[]
 for key,(x,y,w,h) in zip(keys,layout):
  box=[round(x/W*pix.width),round(y/H*pix.height),round((x+w)/W*pix.width),round((y+h)/H*pix.height)]
  x0,y0,x1,y1=box;pdf_ink=float(np.mean(np.any(a[y0:y1,x0:x1]<225,axis=2)));png_ink=float(np.mean(np.any(b[y0:y1,x0:x1]<225,axis=2)));ratio=pdf_ink/png_ink
  assert .7<ratio<1.3,(n,key,pdf_ink,png_ink,ratio)
  measure.append({'panel':key,'PDF_to_PNG_ink_ratio':round(ratio,4)})
 records.append({'figure':n,'composition':'original native panel PDFs, transformed clipping via PyMuPDF','sources':sources,'panel_completeness':measure});doc.close()
 print(f'S{n}: {len(keys)} complete panels; vector composition verified',flush=True)
(O/'Evidence/si_pdf_repair_audit.json').write_text(json.dumps({'repaired':records,'method':'Native-panel PDF recomposition; every panel independently compared against the complete 400 dpi PNG. Existing SI12, SI13 and SI15 plates are preserved.'},ensure_ascii=False,indent=2),encoding='utf-8')
print('All retained SI PDF composites repaired',flush=True)
