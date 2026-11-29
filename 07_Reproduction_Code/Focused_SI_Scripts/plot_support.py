from pathlib import Path
import os,sys,json,pickle,re,warnings,hashlib,math,io
sys.stdout.reconfigure(encoding='utf-8');sys.dont_write_bytecode=True
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129');P=O/'_tmp/panels';P.mkdir(exist_ok=True)
os.environ['MPLCONFIGDIR']=str(O/'_tmp/mpl')
sys.path.insert(0,r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\python_packages')
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.text import Text
from matplotlib.lines import Line2D
from matplotlib.collections import PathCollection,LineCollection
from matplotlib.colors import to_hex,to_rgba
from PIL import Image,ImageOps,ImageDraw,ImageFont
from pypdf import PdfReader,PdfWriter,Transformation
C=Path(r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\si_captured')
OLD=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Complete_20261129');J=Path(r'F:\CodexOutputs\Main_Figures_Ju_Revision_20261128');B=Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22\Data');H=Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence')
INK='#203140';TEAL='#087984';WINE='#9b3f70';GOLD='#b56b18';GRAY='#6e7e88'
plt.rcParams.update({'font.family':'Arial','font.size':9.5,'axes.labelsize':10,'axes.titlesize':10,'axes.linewidth':.9,'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':8.5,'legend.frameon':False,'lines.linewidth':1.6,'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'dejavusans','figure.max_open_warning':0})
SOURCE={};PANELS={};FIGS=[]
def src(p):
 p=Path(p);SOURCE[str(p)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size};return p

def load(n):
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');f=pickle.loads(src(C/(n+'.pickle')).read_bytes())
 return f

def remap(c):
 mp={'#007d88':TEAL,'#087f86':TEAL,'#087f8c':TEAL,'#0072b2':TEAL,'#1f77b4':TEAL,'#a52d58':WINE,'#a54070':WINE,'#b4476b':WINE,'#263541':INK,'#b88225':GOLD}
 try:
  rgba=to_rgba(c);return (*to_rgba(mp[to_hex(rgba)])[:3],rgba[3]) if to_hex(rgba) in mp else c
 except:return c

def polish(a,small=False):
 fs=10.5
 a.tick_params(labelsize=fs,width=.8,length=3,pad=2)
 for sp in a.spines.values():sp.set_linewidth(.8)
 for axis in [a.xaxis,a.yaxis]:
  axis.label.set_fontsize(11.5);axis.label.set_fontweight("bold");axis.label.set_fontfamily('Arial');axis.labelpad=3;axis.get_offset_text().set_fontsize(8)
 for t in a.get_xticklabels()+a.get_yticklabels():t.set_fontfamily('Arial')
 for l in a.lines:
  if l.get_linewidth()>0:l.set_linewidth(1.4 if l.get_linestyle()!=':' else 1)
  l.set_color(remap(l.get_color()))
  if l.get_marker() not in ['None','none','',None]:l.set_markersize(min(max(l.get_markersize(),3.5),5));l.set_markeredgewidth(.85)
 for t in list(a.texts):
  txt=t.get_text().strip()
  if re.fullmatch(r'\(?[a-z]\)?',txt):t.set_visible(False)
  elif len(txt)>75:t.set_visible(False)
  else:t.set_fontsize(10);t.set_fontfamily('Arial')
 a.grid(False)

def empty(key,w=82,h=69):
 f=plt.figure(figsize=(w/25.4,h/25.4));a=f.add_axes([14/w,12/h,(w-19)/w,(h-20)/h]);polish(a);return f,a

def export(f,key,w,h,record=None):
 f.set_size_inches(w/25.4,h/25.4)
 for tx in f.findobj(Text):
  tx.set_fontfamily(['Arial','DejaVu Sans'])
  if tx.get_visible():tx.set_fontsize(max(10,tx.get_fontsize()));tx.set_fontweight('bold')
 for ax in f.axes:
  if ax.get_visible() and ax.axison:
   for axis in [ax.xaxis,ax.yaxis]:axis.label.set_fontsize(11.5);axis.label.set_fontweight('bold')
   for lab in ax.get_xticklabels()+ax.get_yticklabels():lab.set_fontsize(10.5);lab.set_fontweight('bold')
   ax.tick_params(width=1.1,length=3.5,pad=3)
   for sp in ax.spines.values():sp.set_linewidth(1.1)
   for li in ax.lines:
    if li.get_linewidth()>0:li.set_linewidth(max(li.get_linewidth(),1.6))
 # Reserve a separate legend band before checking the outer text bounds.
 for lg in list(f.legends)+[a.get_legend() for a in f.axes if a.get_visible() and a.get_legend()]:
  for t in lg.get_texts():t.set_fontsize(10);t.set_fontweight('normal')
 for attempt_legend in range(3):
  f.canvas.draw();rr=f.canvas.get_renderer();fw,fh=f.bbox.width,f.bbox.height
  for lg in list(f.legends):
   bb=lg.get_window_extent(rr)
   if bb.width>fw-8 and lg._ncols>1:
    lg.set_ncols(lg._ncols-1)
    # Matplotlib rebuilds the legend layout only on recreation.
    handles=lg.legend_handles;labels=[t.get_text() for t in lg.get_texts()];nc=lg._ncols;title=lg.get_title().get_text();lg.remove()
    lg=f.legend(handles,labels,loc='lower center',ncol=nc,fontsize=10,title=title,handlelength=1.7,columnspacing=.8,labelspacing=.25)
    for t in lg.get_texts():t.set_fontweight('normal')
    f.canvas.draw();rr=f.canvas.get_renderer();bb=lg.get_window_extent(rr)
   if bb.y0>fh*.3:continue
   for ax in f.axes:
    if not ax.get_visible() or not ax.axison:continue
    ab=ax.get_tightbbox(rr)
    if ab is None:continue
    delta=max(0,bb.y1+7-ab.y0)/fh
    q=ax.get_position()
    if delta>0 and q.height-delta>.22:ax.set_position([q.x0,q.y0+delta,q.width,q.height-delta])
 for attempt in range(3):
  f.canvas.draw();rr=f.canvas.get_renderer();fw,fh=f.bbox.width,f.bbox.height
  for ax in f.axes:
   if not ax.get_visible() or not ax.axison:continue
   bb=ax.get_tightbbox(rr)
   if bb is None:continue
   left=max(0,3-bb.x0)/fw;right=max(0,bb.x1-fw+3)/fw;bottom=max(0,3-bb.y0)/fh;top=max(0,bb.y1-fh+3)/fh
   if max(left,right,bottom,top)>.0005:
    q=ax.get_position();nw=q.width-left-right;nh=q.height-bottom-top
    if nw>q.width*.45 and nh>q.height*.4:ax.set_position([q.x0+left,q.y0+bottom,nw,nh])
 f.canvas.draw()
 for ext in ['png','pdf']:f.savefig(P/f'{key}.{ext}',dpi=400,facecolor='white')
 PANELS[key]={'w':w,'h':h,**(record or {})};plt.close(f);return key

def native(n,ids,key,w=82,h=69,geometry=False,legend=True,labels=None,title=None,fix=None):
 f=load(n);orig=list(f.axes);f.set_layout_engine(None)
 rec=[]
 for i in ids:
  for l in orig[i].lines:rec.append(hashlib.sha256(np.asarray(l.get_xydata()).tobytes()).hexdigest())
 handles=[];texts=[]
 lgs=[orig[i].get_legend() for i in ids if orig[i].get_legend()]
 if legend=='global':lgs+=list(f.legends)
 for lg in lgs:
  for ha,t in zip(lg.legend_handles,lg.get_texts()):
   if t.get_text() not in texts:handles.append(ha);texts.append(t.get_text())
 if isinstance(legend,list):
  lg=f.legends[0];handles=[lg.legend_handles[i] for i in legend];texts=[lg.get_texts()[i].get_text() for i in legend]
 if not legend:handles=[];texts=[]
 if labels:texts=labels
 for t in list(f.texts):t.remove()
 for lg in list(f.legends):lg.remove()
 for z in list(f.artists)+list(f.patches):z.remove()
 for i,a in enumerate(orig):
  a.set_visible(i in ids)
  if a.get_legend():a.get_legend().remove()
  a.set_title('');a.set_title('',loc='left');a.set_title('',loc='right')
  if i in ids:polish(a)
 f.set_size_inches(w/25.4,h/25.4)
 cb=[i for i in ids if hasattr(orig[i],'_colorbar') or orig[i].get_label()=='<colorbar>'];pri=[i for i in ids if i not in cb]
 nc=3 if len(texts)>=7 else 1 if len(texts)<=3 and sum(map(len,texts))>65 else 2 if len(texts)>2 else max(1,len(texts));legrows=math.ceil(len(texts)/nc)
 legH=(5.4*legrows+2) if texts else 0
 for k,i in enumerate(pri):
  a=orig[i];a.set_axes_locator(None)
  if geometry:
   a.set_position([(3+k*(w-6)/len(pri))/w,(3+legH)/h,((w-6)/len(pri)-2)/w,(h-9-legH)/h])
  else:
   cell=w/len(pri);a.set_position([(17+k*cell)/w,(15+legH)/h,(cell-23-(9 if cb else 0))/w,(h-24-legH)/h])
 for k,i in enumerate(cb):
  a=orig[i];a.set_axes_locator(None)
  if geometry:a.set_position([.23,.06,.54,.025])
  else:a.set_position([(w-12)/w,(15+legH)/h,2/w,(h-24-legH)/h])
  a.tick_params(labelsize=8)
 if texts:
  f.legend(handles,texts,loc='lower center',bbox_to_anchor=(.53,.003),ncol=nc,fontsize=10,handlelength=1.8,columnspacing=.7,labelspacing=.18,handletextpad=.4)
 if title:f.text(.2,.99,title,ha='center' if geometry else 'left',va='top',fontsize=9.5,color=INK)
 if n=='SI_01':
  for ax in [orig[i] for i in ids]:
   if ids==[6]:ax.set_ylabel(r'$10^5\mu_{min}$ (mm$^{-2}$)')
   for t in ax.texts:
    if t.get_text().strip() in ['RR','RL']:t.set_position((t.get_position()[0],-.14))
 if n=='SI_S7_continued_carrier_control' and ids==[3]:orig[3].set_yticklabels(['RL E2','RL F','RL E3','RR E1','RR upper'])
 if n=='Figure_S02':orig[ids[0]].set_ylabel(r'$10^4 K_{12}^{rel}$')
 if n=='Figure_01_Geometry_Normalized' and geometry:
  for i in pri:
   orig[i].set_position([.03+(pri.index(i))*.48,.16,.44,.78])
   for t in orig[i].texts:
    if 'U/H' in t.get_text():t.set_visible(False)
  for i in cb:orig[i].set_position([.23,.11,.54,.025]);orig[i].set_xlabel('');f.text(.50,.005,r'$u_x/H$',ha='center',va='bottom',fontsize=9)
 if n=='S5_fields':
  orig[1].set_xlabel(r'$d\psi/dU$ (mN mm$^{-3}$)',fontsize=8)
 if n=='SI_32_revised' and geometry:
  for j,i in enumerate(pri):f.text((j+.5)/len(pri),.99,['0.03 mm','0.06 mm','0.12 mm','0.24 mm'][j],ha='center',va='top',fontsize=8)
 if fix:fix(f,[orig[i] for i in ids])
 return export(f,key,w,h,{'native':n,'axes':ids,'curve_hashes':rec})

def tight(im,pad=8):
 im=im.convert('RGB');ar=np.asarray(im);ys,xs=np.where(np.any(ar<241,axis=2))
 return im if len(xs)==0 else im.crop((max(0,xs.min()-pad),max(0,ys.min()-pad),min(im.width,xs.max()+pad+1),min(im.height,ys.max()+pad+1)))

def raster(path,key,w=166,h=None,crop=None):
 im=Image.open(src(path)).convert('RGB')
 if crop:im=im.crop(tuple(round(v*(im.width if i%2==0 else im.height)) for i,v in enumerate(crop)))
 im=tight(im)
 if h is None:h=w*im.height/im.width
 f=plt.figure(figsize=(w/25.4,h/25.4));a=f.add_axes([0,0,1,1]);a.imshow(im);a.axis('off')
 return export(f,key,w,h,{'source_image':str(path),'crop':crop})

def combine(key,title,panels,layout=None,old=None,exception=None,letters=True):
 if layout is None:
  layout=[];y=0
  for j in range(0,len(panels),2):
   for k,p in enumerate(panels[j:j+2]):layout.append((k*84,y,PANELS[p]['w'],PANELS[p]['h']))
   y+=max(PANELS[p]['h'] for p in panels[j:j+2])+3
 W=max(x+w for x,y,w,h in layout);Hh=max(y+h for x,y,w,h in layout)
 # Compose each native PDF at its physical size, preserving vectors.
 pdf=PdfWriter();page=pdf.add_blank_page(W*72/25.4,Hh*72/25.4)
 im=Image.new('RGB',(round(W/25.4*400),round(Hh/25.4*400)),'white')
 for k,(p,(x,y,w,h)) in enumerate(zip(panels,layout)):
  pg=PdfReader(P/f'{p}.pdf').pages[0];pg.add_transformation(Transformation().scale(w*72/25.4/float(pg.mediabox.width),h*72/25.4/float(pg.mediabox.height)).translate(x*72/25.4,(Hh-y-h)*72/25.4));page.merge_page(pg)
  pi=Image.open(P/f'{p}.png').convert('RGB').resize((round(w/25.4*400),round(h/25.4*400)),Image.Resampling.LANCZOS);im.paste(pi,(round(x/25.4*400),round(y/25.4*400)))
 if letters:
  # Only the conventional outer panel letters are added.
  from reportlab.pdfgen import canvas
  bio=io.BytesIO();cv=canvas.Canvas(bio,pagesize=(W*72/25.4,Hh*72/25.4));cv.setFont('Helvetica-Bold',11)
  dr=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',round(11/72*400))
  for k,(x,y,w,h) in enumerate(layout):
   lab='' if panels[k].startswith('legend_') else chr(97+k);cv.drawString((x+.5)*72/25.4,(Hh-y)*72/25.4-10,lab);dr.text((round((x+.5)/25.4*400),round((y+.3)/25.4*400)),lab,font=font,fill='black')
  cv.save();page.merge_page(PdfReader(io.BytesIO(bio.getvalue())).pages[0])
 pdf.write(O/'Figures'/f'{key}.pdf');im.save(O/'Figures'/f'{key}.png',optimize=True)
 FIGS.append({'key':key,'title':title,'panels':panels,'size_mm':[W,Hh],'old32':old or [],'exception':exception,'file':str(O/'Figures'/f'{key}.png')})
 print(key,title,flush=True)

def csv(p):
 import pandas as pd
 return pd.read_csv(src(p))


