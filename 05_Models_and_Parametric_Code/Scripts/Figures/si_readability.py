"""Enlarge retained scientific plates without recomputing or retouching data."""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import json,re,shutil
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from docx import Document
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
O=R/'figures/SI_enlarged';O.mkdir(exist_ok=True)
D=Document(R/'SI_revised.docx');els=list(D.element.body)
images=[e for e in els if list(e.iter(qn('a:blip')))];assert len(images)==52
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',42)
ledger=[]
def imof(e):
 rid=next(e.iter(qn('a:blip'))).get(qn('r:embed'));return Image.open(BytesIO(D.part.related_parts[rid].blob)).convert('RGB')
def crop(im,b):return im.crop(tuple(round(v*(im.width if j%2==0 else im.height)) for j,v in enumerate(b)))
def snapline(im,axis,target,window=.045):
 # Use a genuinely empty gutter; never cut through curve or label pixels.
 probe=im.copy();probe.thumbnail((900,900))
 arr=np.asarray(probe);ink=np.any(arr[:,:,:3]<242,axis=2)
 counts=ink.sum(axis=0 if axis=='x' else 1);size=len(counts)
 lo=max(0,int((target-window)*size));hi=min(size,int((target+window)*size))
 if hi<=lo:return target
 blank=counts[lo:hi]==0;spans=[];start=None
 for j,v in enumerate(blank):
  if v and start is None:start=j
  if start is not None and (not v or j==len(blank)-1):
   end=j if not v else j+1
   if end-start>=(8 if axis=='y' else 6):spans.append((lo+start,lo+end))
   start=None
 if not spans:
  if window<.14:return snapline(im,axis,target,min(.15,window*2))
  return target
 a,b=min(spans,key=lambda ab:abs((ab[0]+ab[1])/2-target*size)-2*(ab[1]-ab[0]))
 return (a+b)/2/size
def safe_box(im,b):
 x0,y0,x1,y1=b
 if y0>0:y0=snapline(im,'y',y0,.025)
 if y1<1:y1=snapline(im,'y',y1,.025)
 if y1-y0<(b[3]-b[1])*.65:y0,y1=b[1],b[3]
 strip=crop(im,(0,y0,1,y1))
 if x0>0:x0=snapline(strip,'x',x0,.05)
 if x1<1:x1=snapline(strip,'x',x1,.05)
 if x1-x0<(b[2]-b[0])*.65:x0,x1=b[0],b[2]
 return x0,y0,x1,y1
def grid(boxx,boxy):return [(boxx[j],boxy[i],boxx[j+1],boxy[i+1]) for i in range(len(boxy)-1) for j in range(len(boxx)-1)]
def blocks_before(anchor,paths,label):
 for k,path in enumerate(paths):
  if k:
   p=OxmlElement('w:p');r=OxmlElement('w:r');br=OxmlElement('w:br');br.set(qn('w:type'),'page');r.append(br);p.append(r);anchor.addprevious(p)
  start=len(D.element.body)-1
  p=D.add_paragraph(label+f' — enlarged sheet {k+1}/{len(paths)}');p.paragraph_format.space_after=Pt(5)
  p.paragraph_format.page_break_before=True;p.paragraph_format.keep_with_next=True
  for run in p.runs:run.bold=True;run.font.size=Pt(11)
  p=D.add_paragraph();p.paragraph_format.space_after=Pt(5);p.add_run().add_picture(str(path),width=Inches(7.12))
  if k<len(paths)-1:
   p=D.add_paragraph('Original panel labels, axes and data are retained. The complete caption follows the last sheet.');p.paragraph_format.space_after=Pt(0)
   for run in p.runs:run.font.size=Pt(10)
  new=list(D.element.body)[start:-1]
  for item in new:item.getparent().remove(item);anchor.addprevious(item)
def makepages(idx,boxes,groups=None,extra=None):
 im=imof(images[idx]);manual={14,18,27,28,50,51}
 parts=[crop(im,b if idx in manual else safe_box(im,b)) for b in boxes]
 if groups is None:groups=[list(range(j,min(j+4,len(parts)))) for j in range(0,len(parts),4)]
 paths=[]
 for n,group in enumerate(groups):
  selected=[parts[j] for j in group];w=2200;gap=80;cw=w if len(group)==1 else (w-gap)//2;rows=[]
  if idx in {27,50,51}:
   decorated=[]
   for j,piece in zip(group,selected):
    pp=piece.resize((cw,round(piece.height*cw/piece.width)),Image.Resampling.LANCZOS)
    top=65 if idx in {27,51} else 0
    bottom=60 if idx==50 and n<4 and j%3 in {1,2} else 0
    item=Image.new('RGB',(cw,pp.height+top+bottom),'white');item.paste(pp,(0,top));dd=ImageDraw.Draw(item)
    label_font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',34)
    if idx==27:
     labels=['Force','Signed horizontal head motion','Image-supported change windows']
     dd.text((20,12),labels[j%3],font=label_font,fill='#243640')
    if idx==51:
     keys=['e','r2','mv','mh'];dd.text((15,12),f'Lower: {keys[j//4]}    Upper: {keys[j%4]}',font=label_font,fill='#243640')
    if bottom:
     dd.text((cw//2,pp.height+15),'Jaw travel U_jaw (mm)',anchor='mt',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',32),fill='#243640')
    decorated.append(item)
   selected=decorated
  for j in range(0,len(selected),2):
   pair=selected[j:j+2];ht=max(round(p.height*cw/p.width) for p in pair);row=Image.new('RGB',(w,ht),'white')
   for k,p in enumerate(pair):
    pp=p.resize((cw,round(p.height*cw/p.width)),Image.Resampling.LANCZOS);row.paste(pp,(k*(cw+gap),0))
   rows.append(row)
  # Shared legends are repeated without resampling data or changing their meaning.
  tail=crop(im,extra) if extra else None
  if tail is not None:tail=tail.resize((w,round(tail.height*w/tail.width)),Image.Resampling.LANCZOS)
  h=sum(p.height for p in rows)+gap*(len(rows)-1)+(tail.height+30 if tail is not None else 0)
  sheet=Image.new('RGB',(w,h),'white');y=0
  for rr in rows:sheet.paste(rr,(0,y));y+=rr.height+gap
  if tail is not None:sheet.paste(tail,(0,h-tail.height))
  if idx==27:
   labels=['A: (e, e)','B: (mh, r2)','C: (mh, mv)','D: (r2, mv)','E: (e, r2)','F: (e, mh)']
   titled=Image.new('RGB',(w,sheet.height+85),'white');titled.paste(sheet,(0,85))
   ImageDraw.Draw(titled).text((20,15),'Measured assembly '+labels[n],font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',44),fill='#243640');sheet=titled
  path=O/f'plate_{idx:02}_{n+1}.png';sheet.save(path);paths.append(path)
 return paths

# Three-column plates are reflowed to two columns. Cuts lie in the observed gutters.
plans={
 5:(grid([0,.366,.708,1],[0,.30,.62])+[(0,.62,.365,1),(.365,.62,1,1)],[[0,1,2,3],[4,5],[6,7]],None),
 8:(grid([0,.345,.676,1],[.06,.51,1]),None,(0,0,1,.06)),
 11:(grid([0,.51,1],[.06,.53,1]),[[0,1],[2,3]],(0,0,1,.06)),
 12:(grid([0,.345,.677,1],[0,.51,1]),None,None),
 14:(grid([0,.508,1],[.034,.265,.499,.732,.962]),[[0,1,2,3],[4,5,6,7]],(0,0,1,.034)),
 15:(grid([0,.335,.67,1],[0,.25,.50])+[(0,.50,.5,1),(.5,.50,1,1)],[[0,1,2,3],[4,5,6,7]],None),
 16:(grid([0,.34,.67,1],[0,.5,1]),None,None),
 18:(grid([0,.334,.668,1],[0,.245,.49])+[(0,.64,.289,.86),(.289,.64,1,1)],[[0,1,2,3],[4,5],[6],[7]],None),
 21:(grid([0,.335,.67,1],[0,1]),None,None),
 24:(grid([0,.34,.675,1],[0,.51,1]),None,None),
 28:(grid([0,.345,.666,1],[.032,.491,.957]),None,(0,.958,1,1)),
 39:(grid([0,.31,.615,1],[0,.5,.94]),None,(0,.94,1,1)),
 40:(grid([0,.335,.665,1],[.045,.36,.68,1]),None,(0,0,1,.045)),
 41:(grid([0,.335,.675,1],[0,.50,1]),None,None),
 42:(grid([0,.335,.665,1],[0,.33,.66,.965]),None,(0,.972,1,1)),
 44:(grid([0,.335,.67,1],[0,.32,.65])+[(0,.65,.50,1),(.50,.65,1,1)],None,None),
 45:(grid([0,.335,.67,1],[0,.415,.95]),None,(0,.975,1,1)),
}

# Six specimen rows: place force and motion side by side, change window beneath.
ys=[(.085,.218),(.223,.356),(.360,.493),(.498,.629),(.635,.767),(.772,.905)]
boxes=[(x0,ya,x1,yb) for ya,yb in ys for x0,x1 in [(.029,.337),(.348,.669),(.700,1)]]
plans[27]=(boxes,[list(range(3*i,3*i+3)) for i in range(6)],(0,.915,1,.957))
# Five original specimens: photo + force + marker remain together per specimen.
ys=[.08,.235,.398,.56,.725,.91]
plans[50]=([(x0,ys[i],x1,ys[i+1]) for i in range(5) for x0,x1 in [(0,.315),(.315,.68),(.68,1)]],[list(range(i*3,i*3+3)) for i in range(5)],None)
# Complete placement catalogue, four quadrants plus original definition/force row.
plans[51]=([(x0,y0,x1,y1) for y0,y1 in [(.367,.5085),(.510,.6515),(.653,.794),(.796,.938)] for x0,x1 in [(.060,.292),(.293,.526),(.527,.759),(.760,.992)]],[list(range(0,8)),list(range(8,16))],None)

# Correct the embedded S2 destination label and retain every numerical root.
im=imof(images[3]);dr=ImageDraw.Draw(im)
dr.rectangle((0,int(im.height*.954),im.width,int(im.height*.977)),fill='white')
dr.text((12,int(im.height*.955)),'Highlighted IDs refer to the continued S2 state plate.',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',27),fill='#243640')
s2=O/'S2_reference_corrected.png';im.save(s2)
rid=next(images[3].iter(qn('a:blip'))).get(qn('r:embed'));D.part.related_parts[rid]._blob=s2.read_bytes()

for idx,(boxes,groups,extra) in sorted(plans.items()):
 paths=makepages(idx,boxes,groups,extra)
 following=images[idx].getnext();cap=''
 for _ in range(4):
  if following is None:break
  ss=''.join(t.text or '' for t in following.iter(qn('w:t')))
  if ss.startswith('Figure S'):cap=ss.split('. ')[0];break
  following=following.getnext()
 if idx==50:cap='Figure S21 — five experimental specimens'
 elif idx==51:cap='Figure S22'
 elif not cap:cap=f'Supplementary plate {idx}'
 blocks_before(images[idx],paths,cap)
 if idx!=51:images[idx].getparent().remove(images[idx])
 else:
  p=OxmlElement('w:p');r=OxmlElement('w:r');br=OxmlElement('w:br');br.set(qn('w:type'),'page');r.append(br);p.append(r);images[idx].addprevious(p)
 ledger.append(dict(source_image=idx,figure=cap,files=[str(p.relative_to(R)) for p in paths],operation='Empty-gutter crops, enlarged and reflowed; no curve values modified.'))

# Preserve the original point/rotation and R1–R4/L1–L4 configuration panels.
orig=Image.open('F:/CodexOutputs/Sequential_Snapping_full_revision_2026-11-19/Revision_2026-11-22/Figures_round3/Figure2_revised.png').convert('RGB')
defs=crop(orig,(.007,.302,.428,.514));states=crop(orig,(.228,.572,.665,.850))
out=Image.new('RGB',(2200,round(2200*defs.height/defs.width)+round(2200*states.height/states.width)+100),'white')
y=0
for piece in [defs,states]:
 pp=piece.resize((2200,round(2200*piece.height/piece.width)),Image.Resampling.LANCZOS);out.paste(pp,(0,y));y+=pp.height+100
p=O/'S2_point_rotation_states.png';out.save(p)
anchor=images[4]
blocks_before(anchor,[p],'Figure S2 continued — points, rotations and equilibria')
start=len(D.element.body)-1
D.add_paragraph('Figure S2 continued. Source panels d and e define the root, carrier-attachment and mouth points and the absolute and relative rotations. Source panels h and i show R1–R4 and L1–L4 at U = 20 mm at a common physical scale. CC, OC, CO and OO denote lower/upper contact states. The gold states are selected; L2 is inadmissible because p2 < 0 despite positive curvature. These enlarged panels preserve the earlier complete main-figure evidence; their letter keys are local to this plate.',style='Caption')
D.add_page_break()
for e in list(D.element.body)[start:-1]:e.getparent().remove(e);anchor.addprevious(e)

# Begin a wider figure section after the references; keep original derivation margins.
first=images[2]
section=deepcopy(D.element.body.sectPr);typ=section.find(qn('w:type'))
if typ is not None:section.remove(typ)
p=OxmlElement('w:p');pr=OxmlElement('w:pPr');pr.append(section);p.append(pr);first.addprevious(p)
final=D.element.body.sectPr;mar=final.find(qn('w:pgMar'))
for key,val in [('left',792),('right',792),('top',720),('bottom',720)]:mar.set(qn('w:'+key),str(val))
page=final.find(qn('w:pgSz'));page.set(qn('w:w'),'11906');page.set(qn('w:h'),'16838')
for shape in D.inline_shapes:
 e=shape._inline
 anc=e
 while anc.getparent() is not D.element.body:anc=anc.getparent()
 if list(D.element.body).index(anc)<list(D.element.body).index(first):continue
 # Preserve the native aspect ratio, and reserve room for the original full caption.
 ratio=shape.height/shape.width;w=min(7.12,7.6/ratio);shape.width=Inches(w);shape.height=Inches(w*ratio)
D.save(R/'SI_revised.docx')
(R/'data/SI_readability_changes.json').write_text(json.dumps(ledger,indent=2),encoding='utf-8')
shutil.copy2(__file__,R/'code/si_readability.py')
print('Retained plates enlarged:',len(ledger),'new sheets:',sum(len(x['files']) for x in ledger))
