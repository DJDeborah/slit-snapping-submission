from pathlib import Path
import os,json,sys,hashlib,io
O=Path(r'F:\CodexOutputs\Figure3_A4_Restored_20261129');PRE=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
os.environ['MPLCONFIGDIR']=str(O/'_tmp/mpl')
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
INK='#203140';TEAL='#087984';WINE='#9b3f70';GOLD='#b56b18';GRAY='#6e7e88'
plt.rcParams.update({'font.family':'Arial','mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'path','font.size':7,'axes.labelsize':7,'axes.labelweight':'normal','axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#79848d','axes.linewidth':.65,'xtick.labelsize':6.4,'ytick.labelsize':6.4,'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'legend.frameon':False})
W,H=180,222
f=plt.figure(figsize=(W/25.4,H/25.4),facecolor='white')
def ax(x,y,w,h):
 a=f.add_axes([x/W,1-(y+h)/H,w/W,h/H]);a.tick_params(length=2.0,pad=1.3);a.xaxis.labelpad=1.6;a.yaxis.labelpad=1.7;return a
def txt(x,y,s,fs=7,**kw):f.text(x/W,1-y/H,s,fontsize=fs,ha=kw.pop('ha','left'),va=kw.pop('va','top'),**kw)
def label(x,y,letter,title=''):
 txt(x,y,letter,8.2,weight='bold')
 if title:txt(x+5.0,y+.1,title,7.3,weight='bold')
base=Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22\Data')
head=pd.read_csv(PRE/'Data/Figure3_head_curves_plotted.csv')
photo_sources=[]
for j,case in enumerate(['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']):
 top=1+j*42.8
 label(1,top,chr(97+j),case.replace('_','-'))
 label(118,top,chr(101+j),['Transfer to upper slit','Lower-only opening','Lower-only opening','Opening accumulation'][j])
 source=base/f'M3_{chr(97+j)}_photos_{case}.png';im=Image.open(source).convert('RGB');photo_sources.append(str(source))
 ranges=[(10,266),(279,536),(550,806)] if j%2==0 else [(19,274),(289,545),(559,815)]
 for k,(lo,hi) in enumerate(ranges):
  photo=im.crop((lo,176 if j<2 else 179,hi,555 if j<2 else 557))
  h=35.4;w=h*photo.width/photo.height;x=4.4+k*34.5+(27-w)/2
  a=ax(x,top+6.4,w,h);a.imshow(photo,interpolation='lanczos');a.axis('off')
  txt(x+w/2,top+4.1,r'$U/D_0='+['0.00','0.11','0.30'][k]+'$',5.9,ha='center',color=GRAY)
 a=ax(121,top+7.1,56.0,30.0)
 for i,c in [(1,TEAL),(2,WINE)]:
  for method in ['AN','FEM','EXP']:
   v=head[(head['case']=='EXP_'+case)&(head.method==method)&(head.observer==f'h{i}/D0')]
   a.plot(v.abscissa,v.value,c=c,ls='' if method=='EXP' else '--' if method=='FEM' else '-',lw=.8,marker='o' if method=='EXP' else None,ms=2.25,mew=.6,mfc='white',markevery=max(1,len(v)//17))
 if j==0:
  a.axvspan(.114,.118,color=GOLD,alpha=.48);a.axvline(.192,c=GRAY,ls=':',lw=.8)
  a.annotate('Exp.',xy=(.116,.64),xytext=(.036,.92),fontsize=5.6,color=GOLD,arrowprops=dict(arrowstyle='-',lw=.5,color=GOLD))
  a.annotate('Model',xy=(.192,.69),xytext=(.232,.92),fontsize=5.6,color=GRAY,arrowprops=dict(arrowstyle='-',lw=.5,color=GRAY))
 a.set(xlim=(0,.64),ylim=(-.06,1.0),xticks=[0,.3,.6],yticks=[0,.4,.8],ylabel='$h_i/D_0$',xlabel='$U/D_0$')
f.legend([Line2D([],[],c=TEAL,lw=1.1),Line2D([],[],c=WINE,lw=1.1),Line2D([],[],c=INK,marker='o',ls='',ms=2.5,mfc='white'),Line2D([],[],c=INK,lw=1.1),Line2D([],[],c=INK,ls='--',lw=1.1)],['Lower head','Upper head','Experiment','Beam model','Explicit FEM'],ncol=5,loc='center',bbox_to_anchor=(.50,1-175.9/H),fontsize=6.1,handlelength=1.8,columnspacing=1.25,handletextpad=.5)
wd=pd.read_csv(base/'state_words_578.csv');colors=['#bbdedb','#dbafc6','#507e9b','#dfb264'];words=['00>10','00>01','00>10>01','00>10>11']
for j,ar in enumerate(['RR','RL']):
 x=11+j*57;label(x-10,180,'ij'[j],ar)
 a=ax(x,184.5,39,27.0)
 s=wd[wd.architecture==ar].copy();s['code']=s.word_0p05.map(dict(zip(words,range(4))));z=s.pivot(index='wT_mm',columns='wB_mm',values='code').sort_index().sort_index(axis=1)
 assert z.size==289 and z.notna().all().all()
 a.pcolormesh(np.arange(1.75,10.26,.5),np.arange(1.75,10.26,.5),z,cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,4.5),4),rasterized=True,antialiased=False)
 a.axvline(8,c=INK,ls='--',lw=.7);a.scatter(8,8,s=32,c=GOLD,edgecolors=INK,linewidths=.6,marker='*',zorder=4)
 a.set(xlabel=r'$w_{\mathrm{B}}$ (mm)',ylabel=r'$w_{\mathrm{T}}$ (mm)',xticks=[2,6,10],yticks=[2,6,10]);a.tick_params(labelsize=5.9)
f.legend([Patch(fc=c) for c in colors],['Lower only','Upper only','Lower → upper','Lower → both'],ncol=4,loc='upper left',bbox_to_anchor=(.046,1-219/H),fontsize=5.05,handlelength=.8,columnspacing=.55,handletextpad=.25,borderaxespad=0)
label(117,180,'k','Final-interval slope')
a=ax(129,184.5,48,27.0);sl=json.loads((O/'Data/original_final_interval_slopes.json').read_text('utf-8'));x=np.array(sl['width_ratio']);y=np.array(sl['fitted_slope']);a.axhline(0,c='#b3bdc2',lw=.7);a.plot(x,y,c='#9caab1',lw=.8)
for xx,yy in zip(x,y):a.plot(xx,yy,marker='o',ms=2.7,c=GOLD if np.isclose(xx,.5) else TEAL if np.isclose(xx,.8) else WINE if np.isclose(xx,1) else GRAY)
a.set(xlim=(.16,1.04),ylim=(-1.1,.50),xticks=[.2,.4,.6,.8,1.0],yticks=[-1,-.5,0,.5],xlabel=r'Lower-neck ratio $w_{\mathrm{B}}/W$',ylabel=r'$\mathrm{d}\hat{\sigma}/\mathrm{d}(U/H)$');a.tick_params(labelsize=5.9);a.xaxis.label.set_fontsize(6.0);a.yaxis.label.set_fontsize(6.2)
a.text(.01,.96,r'$U/H\in[0.100,0.202]$',transform=a.transAxes,fontsize=5.0,va='top')
a.annotate('Nearly constant',xy=(.5,y[3]),xytext=(.57,.30),fontsize=5.2,arrowprops=dict(arrowstyle='-',lw=.55,color=GRAY))
for ext in ['pdf','png','svg']:f.savefig(O/f'Figure_3.{ext}',dpi=600,facecolor='white')
plt.close(f)
cap='''<b>Figure 3. End connections, opening sequences and final force trends.</b> (a-d) RR-TrBc, RR-TcBr, RL-TrBc and RL-TcBr specimens at the indicated <i>U</i>/<i>D</i><sub>0</sub>, where <i>D</i><sub>0</sub> is the initial separation of the two slit roots. TrBc has a 3-mm rectangular top neck and a 36-mm bottom crossbar; TcBr exchanges the ends. (e-h) Corresponding signed transverse slit-head displacements. Teal and magenta denote lower and upper heads; circles, solid lines and dashed lines denote experiment, beam model and explicit FEM. Oscillations are retained. RR-TrBc transfers opening upward at <i>U</i>/<i>D</i><sub>0</sub> = 0.114-0.118 experimentally and approximately 0.192 in the model. RR-TcBr and RL-TrBc retain lower-only opening; RL-TcBr accumulates opening at both slits. (i,j) Detectable-opening sequences for 289 rectangular-neck designs per separately calibrated RR/RL family, followed to <i>U</i> = 24.2 mm. The widths <i>w</i><sub>T</sub> and <i>w</i><sub>B</sub> range from 2 to 10 mm. Detection requires excess aperture <i>A</i><sub>i</sub> = (<i>a</i><sub>i</sub> - <i>a</i><sub>i</sub><super>0</super>)/<i>d</i><sub>i</sub><super>0</super> ≥ 0.05; stars mark 8/8-mm necks. (k) Fitted final-interval slope of normalized nominal lower-neck stress for a separate RL series with <i>w</i><sub>T</sub> = <i>W</i> = 10 mm and <i>H</i> = 120 mm. Here σ̂ = (<i>P</i>/<i>P</i><sub>0</sub>)(<i>W</i>/<i>w</i><sub>B</sub>), as in Figure 4h,i, and the fit spans <i>U</i> = 12-24.2 mm. The 5-mm design varies by 0.835% of its interval mean; gold, teal and magenta highlight the 5-, 8- and 10-mm designs. These fitted trends are distinct from instantaneous tangents and finite force drops. The rectangular-neck models and photographed end-exchange specimens have different geometries.'''
(O/'Data/caption_markup.json').write_text(json.dumps({'3':cap},ensure_ascii=False,indent=2),encoding='utf-8')
for name,fn in [('Arial','arial.ttf'),('Arial-Bold','arialbd.ttf'),('Arial-Italic','ariali.ttf'),('Arial-BoldItalic','arialbi.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+fn))
pdfmetrics.registerFontFamily('Arial',normal='Arial',bold='Arial-Bold',italic='Arial-Italic',boldItalic='Arial-BoldItalic')
MM=72/25.4;PW,PH=210*MM,297*MM;margin=15*MM;start=10*MM;style=ParagraphStyle('cap',fontName='Arial',fontSize=8.7,leading=10.6,textColor=INK)
para=Paragraph(cap,style);cw,ch=para.wrap(180*MM,80*MM);figH=H*MM;capTop=start+figH+4*MM
assert capTop+ch<PH-10*MM,(capTop/MM,ch/MM)
d=fitz.open();pg=d.new_page(width=PW,height=PH);src=fitz.open(O/'Figure_3.pdf');pg.show_pdf_page(fitz.Rect(margin,start,PW-margin,start+figH),src,0);src.close()
buf=io.BytesIO();cv=canvas.Canvas(buf,pagesize=(PW,PH));para.drawOn(cv,margin,PH-capTop-ch);cv.save();overlay=fitz.open(stream=buf.getvalue(),filetype='pdf');pg.show_pdf_page(pg.rect,overlay,0);overlay.close();d.save(O/'Figure_3_A4_with_Caption.pdf',deflate=True,garbage=4)
pix=pg.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);pix.save(O/'Figure_3_A4_preview.png');d.close()
im=Image.open(O/'Figure_3.png');im.thumbnail((1600,2100));im.save(O/'Figure_3_preview.png')
old=fitz.open(PRE/'Main_Figures_1-6_with_Captions.pdf');one=fitz.open(O/'Figure_3_A4_with_Caption.pdf');book=fitz.open()
book.insert_pdf(old,from_page=0,to_page=1);book.insert_pdf(one);book.insert_pdf(old,from_page=3,to_page=5);book.save(O/'Main_Figures_1-6_with_Captions_Updated.pdf',deflate=True,garbage=4);book.close();old.close();one.close()
(O/'Data/layout_audit.json').write_text(json.dumps({'A4_mm':[210,297],'figure_mm':[W,H],'caption_points':8.7,'caption_height_mm':ch/MM,'bottom_mm':(capTop+ch)/MM,'rows':'a-d photographs and e-h curves; i-j maps and k original slope below','curve_source':str(PRE/'Data/Figure3_head_curves_plotted.csv'),'photo_sources':photo_sources,'new_fits':False,'SI_modified':False},indent=2),encoding='utf-8')
print('Figure 3 restored, A4 pages = 1, caption bottom =',round((capTop+ch)/MM,2),'mm',flush=True)
