from pathlib import Path
from PIL import Image
from docx import Document
from docx.shared import Inches
from docx.oxml.ns import qn
import shutil,sys
P=Path(__file__).with_name('si_readability.py')
s=P.read_text(encoding='utf-8').split('# Correct the embedded S2')[0]
s=s.replace("D=Document(R/'SI_revised.docx');els=list(D.element.body)\nimages=[e for e in els if list(e.iter(qn('a:blip')))];assert len(images)==52",'D=None;images=list(range(52))')
g={};exec(s,g)
R=g['R'];g['imof']=lambda idx:Image.open(R/'_tmp/si_assets'/f'image-{idx:02}.png').convert('RGB')
for idx,vals in sorted(g['plans'].items()):
 if '--finish' in sys.argv and idx!=51:continue
 if '--correct-crops' in sys.argv and idx not in {14,18,27,28,50,51}:continue
 g['makepages'](idx,*vals)
 print('Enlarged',idx,flush=True)
orig=Image.open('F:/CodexOutputs/Sequential_Snapping_full_revision_2026-11-19/Revision_2026-11-22/Figures_round3/Figure2_revised.png').convert('RGB')
defs=g['crop'](orig,(.007,.302,.428,.514));states=g['crop'](orig,(.228,.572,.665,.850))
out=Image.new('RGB',(2200,round(2200*defs.height/defs.width)+round(2200*states.height/states.width)+100),'white');y=0
for piece in [defs,states]:
 pp=piece.resize((2200,round(2200*piece.height/piece.width)),Image.Resampling.LANCZOS);out.paste(pp,(0,y));y+=pp.height+100
out.save(g['O']/'S2_point_rotation_states.png')
# The DOCX already has the complete checked structure. Replace only its picture data.
d=Document(R/'SI_revised.docx');n=0
for shape in d.inline_shapes:
 name=shape._inline.xpath('.//pic:cNvPr')[0].get('name');p=g['O']/name
 if not p.exists() or name=='image.png':continue
 blip=shape._inline.xpath('.//a:blip')[0];rid=blip.get(qn('r:embed'));d.part.related_parts[rid]._blob=p.read_bytes()
 im=Image.open(p);ratio=im.height/im.width;w=min(7.12,7.6/ratio);shape.width=Inches(w);shape.height=Inches(w*ratio);n+=1
for p in d.paragraphs:
 if '— enlarged sheet ' in p.text:
  p.paragraph_format.page_break_before=True;p.paragraph_format.keep_with_next=True
for t in d.tables:
 if len(t.columns)==2 and t.cell(0,1).text in ['(S58)','(S59)','(S60)']:
  t.cell(0,0).width=Inches(5.48);t.cell(0,1).width=Inches(.7)
d.save(R/'SI_revised.docx');print('Updated embedded images',n,flush=True)
for script in ['si_readability.py','refresh_enlarged.py','quality_fixes.py']:
 shutil.copy2(P.with_name(script),R/'code'/script)
