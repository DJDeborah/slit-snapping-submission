from pathlib import Path
import sys,os,json,shutil,hashlib,inspect,re,io
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
PRE=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129')
SI=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_30pp_20261129')
os.environ['MPLCONFIGDIR']=str(O/'_tmp/mpl')
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import ScalarFormatter
from PIL import Image,ImageDraw,ImageFont
import fitz
INK='#203140';TEAL='#087984';WINE='#9b3f70';GOLD='#b56b18';GRAY='#6e7e88'

def save(f,name,folder='Panels',dpi=400):
 for ext in ['pdf','png','svg']:f.savefig(O/folder/(name+'.'+ext),dpi=dpi,facecolor='white')
 plt.close(f);return O/folder/(name+'.pdf')
def render(p,dest,w=4400):
 d=fitz.open(p);pg=d[0];pix=pg.get_pixmap(matrix=fitz.Matrix(w/pg.rect.width,w/pg.rect.width),alpha=False);pix.save(dest);d.close();im=Image.open(dest);im.thumbnail((1500,2200));im.save(Path(dest).with_name(Path(dest).stem+'_preview.png'))
def combine(paths,dest,width=1296,gap=14):
 src=[fitz.open(p) for p in paths];hs=[d[0].rect.height*width/d[0].rect.width for d in src];out=fitz.open();pg=out.new_page(width=width,height=sum(hs)+gap*(len(hs)-1));y=0
 for d,h in zip(src,hs):pg.show_pdf_page(fitz.Rect(0,y,width,y+h),d,0);y+=h+gap;d.close()
 out.save(dest,deflate=True,garbage=4);out.close();return dest

def setup():
 for p in (PRE/'Data').glob('*'):
  if p.is_file() and p.suffix in ['.csv','.json']:shutil.copy2(p,O/'Data'/p.name)
 for n in ['tonight_plates.py','standard_figures.py','earlier_geometry_source.png']:
  p=PRE/'Code'/n
  if p.suffix=='.py':(O/'Code'/n).write_text(p.read_text('utf-8-sig').replace(str(PRE),str(O)).replace(str(PRE).replace(chr(92),chr(92)*2),str(O).replace(chr(92),chr(92)*2)),encoding='utf-8')
  else:shutil.copy2(p,O/'Code'/n)
 (O/'Evidence/preservation_plan.json').write_text(json.dumps({'Main':{'1':'unchanged','2':'stacked enriched b/c; original branches and sections preserved','3':'old Main 3 a-h + old Main 4 a-f as i-n','4':'old Main 5 a-i','5':'old Main 5 j-x as a-o','6':'old Main 6 a-d only'},'SI_removed_old':[1,15,17,19,20],'SI15':'old Main 6 continued 2,3; old SI18 replaced','source_SI':str(SI),'source_Main':str(PRE)},indent=2),encoding='utf-8')

def main2():
 plt.rcParams.update({'font.family':'Arial','mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'path','text.color':INK})
 f=plt.figure(figsize=(18,6.45));f.text(.377,.967,'b  Slit roots, attachments and mouths',fontsize=25,weight='bold',va='top')
 for j,sg in enumerate([1,-1]):
  a=f.add_axes([.405+j*.293,.54,.267,.32]);a.axis('off');a.set(xlim=(-.65,3.05),ylim=(-1.10,1.12),aspect='equal')
  for k,z in enumerate([1,-1]):
   xx=lambda x:x if sg==1 else 2.3-x
   S=np.array([xx(0),z*.12]);R=np.array([xx(2.3),z*.70]);C=np.array([xx(1.5),z*.5]);col=TEAL if z==1 else WINE
   a.plot([S[0],R[0]],[S[1],R[1]],c=col,lw=2.3);a.plot([C[0],C[0]],[C[1],C[1]+z*.22],c=GRAY,lw=2)
   for point,lab in [(S,'S'),(C,'C'),(R,'R')]:
    a.plot(*point,'o',c=col if lab=='R' else INK,ms=5)
    a.text(point[0]+(.16*sg if lab=='R' else -.2*sg if lab=='S' else 0),point[1]+z*(.24 if lab!='C' else .37),'$'+lab+'_i^{'+('+' if z==1 else '-')+'}$',ha='center',va='center',fontsize=17,color=col if lab=='R' else INK)
  xdim=2.83 if sg==1 else -.48;a.annotate('',xy=(xdim,.7),xytext=(xdim,-.7),arrowprops=dict(arrowstyle='<->',lw=1.4,color=GRAY));a.text(xdim+(.07 if sg==1 else -.15),0,'$a_i$',va='center',fontsize=17)
  a.text(.5,1.08,r'R: $\sigma_i=+1$' if sg==1 else r'L: $\sigma_i=-1$',ha='center',transform=a.transAxes,fontsize=19,weight='bold')
 f.text(.377,.462,'c  Absolute orientations and rotation increments',fontsize=25,weight='bold',va='top')
 for j in [0,1]:
  a=f.add_axes([.405+j*.293,.035,.267,.30]);a.set(xlim=(-.38,1.53),ylim=(-.24,1.48),aspect='equal');a.axis('off')
  for ang,col,txt in [(107,WINE,r'$\widehat{\psi}_e$'),(78,TEAL,r'$\widehat{\phi}_C$'),(18,GOLD,r'$\widehat{\chi}_i^+$')]:
   rad=np.deg2rad(ang);a.annotate('',xy=(1.24*np.cos(rad),1.24*np.sin(rad)),xytext=(0,0),arrowprops=dict(arrowstyle='->',lw=1.6,color=col))
   if j==0:
    t=np.linspace(0,rad,50);rr={107:.31,78:.48,18:.72}[ang];a.plot(rr*np.cos(t),rr*np.sin(t),c=col,lw=1.3);a.text(1.36*np.cos(rad),1.36*np.sin(rad),txt,color=col,fontsize=17,ha='center')
  a.annotate('',xy=(1.46,0),xytext=(0,0),arrowprops=dict(arrowstyle='->',color=GRAY,lw=1));a.text(1.44,-.14,'$+x$',fontsize=14,color=GRAY);a.text(-.12,-.13,'C',fontsize=15)
  if j:
   for artist in list(a.texts)+list(a.patches)+list(a.lines):artist.remove()
   pass
   a.text(.52,.75,r'$\chi_i^+=\widehat{\chi}_i^+-\chi_i^{+,0}$',fontsize=15,color=GOLD,transform=a.transAxes,ha='center')
   a.text(.52,.49,r'$\phi_C=\widehat{\phi}_C-\phi_C^0$',fontsize=15,color=TEAL,transform=a.transAxes,ha='center')
   a.text(.52,.23,r'$\alpha_i^+=\chi_i^+-\phi_C$',fontsize=15,color=WINE,transform=a.transAxes,ha='center')
  a.set_title('Absolute directions' if j==0 else 'Rotation increments',fontsize=16,pad=0)
 temp=save(f,'Main2_top')
 src=fitz.open(PRE/'Figures/Figure_2.pdf');top=fitz.open(temp);pg=top[0];r=src[0].rect
 pg.show_pdf_page(fitz.Rect(0,0,18*.355*72,6.45*72),src,0,clip=fitz.Rect(0,0,r.width*.364,r.height*.324))
 a=O/'Panels/Main2_top_complete.pdf';top.save(a,deflate=True);top.close()
 bottom=fitz.open();p=bottom.new_page(width=r.width,height=r.height*.671);p.show_pdf_page(p.rect,src,0,clip=fitz.Rect(0,r.height*.329,r.width,r.height));bottom.save(O/'Panels/Main2_branches.pdf');bottom.close();src.close()
 combine([a,O/'Panels/Main2_branches.pdf'],O/'Figures/Main/Figure_2.pdf',gap=5)

def main3():
 sys.path.insert(0,str(O/'Code'));import tonight_plates as q;import standard_figures as st
 caps={};q.save=lambda f,n:caps.update({str(n):f});st.save=q.save
 st.three();st.four();f3=caps['3'];f4=caps['4'];f=plt.figure(figsize=(7.14,8.55))
 def move(a,bounds,small=False):
  a.remove();a.set_figure(f);f.add_axes(a);a.set_position(bounds)
  if a.axison:
   a.tick_params(labelsize=6.6,length=2,pad=1)
   a.xaxis.label.set_size(7);a.yaxis.label.set_size(7);a.xaxis.labelpad=1;a.yaxis.labelpad=1
  for t in a.texts:t.set_fontsize(min(t.get_fontsize(),7.1))
 for a in list(f3.axes):
  r=a.get_position();move(a,[r.x0*.61,r.y0,r.width*.61,r.height])
 for t in f3.texts:
  s=t.get_text().replace('Bottom crossbar','Crossbar').replace('Top crossbar','Crossbar').replace('Bottom neck','Neck').replace('Top neck','Neck')
  x,y=t.get_position();f.text(x*.61,y,s,ha=t.get_ha(),va=t.get_va(),fontsize=min(8.4,t.get_fontsize()),weight=t.get_weight(),color=t.get_color())
 f.legend([Line2D([],[],c=TEAL),Line2D([],[],c=WINE),Line2D([],[],c=INK,ls='',marker='o',mfc='white'),Line2D([],[],c=INK),Line2D([],[],c=INK,ls='--')],['Lower','Upper','Experiment','Model','FEM'],ncol=3,loc='lower left',bbox_to_anchor=(.026,.000),fontsize=6.7,frameon=False,columnspacing=.6,handlelength=1.3)
 # Source Figure 4 axes: maps, two geometry sections, rate, two aperture curves.
 positions=[[.695,.791,.120,.15],[.861,.791,.120,.15],[.633,.383,.057,.227],[.696,.383,.057,.227],[.814,.438,.166,.151],[.708,.239,.272,.1],[.708,.069,.272,.1]]
 for k,(a,pos) in enumerate(zip(list(f4.axes),positions)):
  move(a,pos)
  if k<2:a.set_xticks([2,6,10]);a.set_yticks([2,6,10]);a.set_xlabel(r'$w_{\mathrm{B}}$ (mm)');a.set_ylabel(r'$w_{\mathrm{T}}$ (mm)' if k==0 else '')
  if k==4:
   for line in a.lines:line.set_ydata(np.asarray(line.get_ydata())*1e-4)
   lo,hi=a.get_ylim();a.set_ylim(lo*1e-4,hi*1e-4);a.set_yticks([-2e-4,0,2e-4]);fm=ScalarFormatter(useMathText=True);fm.set_powerlimits((-4,-4));a.yaxis.set_major_formatter(fm);a.yaxis.get_offset_text().set_size(6.5);a.set_ylabel(r'$\mathrm{d}(p_2/E_*)/\mathrm{d}U$ (mm$^{-1}$)',fontsize=6.3,labelpad=0)
  if k>=5:a.set_xlabel('$U$ (mm)',fontsize=7);a.set_ylabel('$A_i$',fontsize=7)
 def tag(x,y,l,title=''):
  f.text(x,y,l,fontsize=9.1,weight='bold',va='top');f.text(x+.029,y-.002,title,fontsize=7.4,weight='bold',va='top')
 tag(.635,.976,'i','RR');tag(.821,.976,'j','RL')
 cols=['#bbdedb','#dbafc6','#507e9b','#dfb264'];from matplotlib.patches import Patch
 f.legend([Patch(fc=c) for c in cols],['Lower only','Upper only','Lower → upper','Lower → both'],ncol=2,loc='upper left',bbox_to_anchor=(.631,.754),fontsize=6.6,frameon=False,handlelength=.9,columnspacing=.8)
 f.text(.642,.673,'○ FEM   ◇ Rate sample   ★ 8/8 mm',fontsize=6.3)
 tag(.633,.629,'k','Necks');tag(.770,.629,'l','Moment rate')
 f.text(.650,.365,'RR 2/8',fontsize=6.2,ha='center');f.text(.721,.365,'RL 4/8',fontsize=6.2,ha='center')
 f.legend([Line2D([],[],c=c,marker=mk,ls='',ms=3.5) for c,mk in [(GRAY,'o'),(TEAL,'s'),(WINE,'D')]],['Direct','Lower opening','Total'],ncol=1,loc='upper left',bbox_to_anchor=(.778,.391),fontsize=6.4,frameon=False,handlelength=.7,labelspacing=.2)
 tag(.633,.290,'m','RR 2/8 mm');tag(.633,.119,'n','RL 4/8 mm')
 plt.close(f3);plt.close(f4);save(f,'Figure_3','Figures/Main',550)

def experimental():
 sys.path.insert(0,str(PRE/'Code'));import build_complete as b
 b.O=O;b.A=b.load_atlas();b.C={c['id']:c for c in b.A.CS}
 plt.rcParams.update({'font.family':'Arial','font.size':14,'axes.labelsize':15,'axes.labelweight':'normal','xtick.labelsize':12,'ytick.labelsize':12,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GRAY,'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'pdf.fonttype':42,'svg.fonttype':'path'})
 ps=[]
 for cid,lab in [('Sample2',['a','b','c']),('Sample3',['d','e','f']),('Sample5',['g','h','i'])]:ps.append(b.correspondence(cid,lab))
 ss=inspect.getsource(b.controls_page).replace("figsize=(18,9.5)","figsize=(18,7.7)").replace("'st'[j]","'jk'[j]").replace("'u  All five","'l  All five").replace("'v  Registered","'m  Registered").replace("'wx'[j]","'no'[j]").replace('Bars in v','Bars in m')
 exec(ss,b.__dict__);ps.append(b.controls_page());combine(ps,O/'Figures/Main/Figure_5.pdf',gap=14)
 # The former Main Figure 6 continuations become one SI figure with two pages.
 for k,cls in enumerate(['ABC','DEF']):
  ps=[]
  for cl in cls:
   i=ord(cl)-65;ps.append(b.correspondence('Class_'+cl,[chr(97+3*i+j) for j in range(3)]))
  combine(ps,O/f'Figures/SI/Figure_S15_part{k+1}.pdf',gap=14)
 # Controls retain the images and P-marker projection; their complete P-U curves are in Main 5j,k.
 saved=b.savefig
 for k,cid in enumerate(['Sample1','Sample4']):
  b.savefig=lambda f,name:f;f=b.correspondence(cid,['ac'[k],'','bd'[k]])
  f.axes[-2].remove()
  for j,a in enumerate(f.axes[:-1]):a.set_position([.015+j*.22,.20,.205,.63])
  f.axes[-1].set_position([.765,.225,.22,.59]);f.texts[1].set_visible(False);f.texts[2].set_position((.755,.945));f.texts[2].set_text('bd'[k]+'  Force and marker motion')
  b.savefig=saved;saved(f,'control_'+cid)
 combine([O/'Panels/control_Sample1.pdf',O/'Panels/control_Sample4.pdf'],O/'Figures/SI/Figure_S13.pdf')
 # Complete RR/RL early sequences, with the original duration-only pairing declared in the caption.
 ps=[]
 for row,cid in enumerate(['RR','RL']):
  c=b.C[cid];q,d=b.A.pdat(c);f=plt.figure(figsize=(18,4.4));co=[TEAL,WINE][row];labs=['abc','def'][row]
  f.text(.012,.94,labs[0]+'  '+cid,fontsize=18,weight='bold',color=co)
  nf=len(c['frames']);pw=.51/nf
  for j,fr in enumerate(c['frames']):
   a=f.add_axes([.012+j*pw,.18,pw-.005,.65]);a.imshow(Image.open(b.V/'B_Slit_Only/Frames'/f'{cid}_f{fr:06d}_overlay.png') if hasattr(b,'V') else Image.open(Path(r'F:\CodexOutputs\Snapback_ForceDrop_Correspondence_20261129\Video_Overlay_Revision\B_Slit_Only\Frames')/f'{cid}_f{fr:06d}_overlay.png'));a.axis('off');a.set_title(str(j+1),fontsize=12,pad=4,color=co);a.text(.5,-.04,f'{q.iloc[j].U_image_mm:.2f}',ha='center',transform=a.transAxes,fontsize=11)
  aa=f.add_axes([.598,.23,.168,.60]);bb=f.add_axes([.817,.23,.17,.60]);aa.plot(d['U'],d['F'],c=co);aa.set(xlabel=r'$U_{\mathrm{jaw}}$ (mm)',ylabel=r'$P/P_{\max}$');f.text(.598,.94,labs[1]+'  Force and travel',fontsize=16,weight='bold');f.text(.817,.94,labs[2]+'  Force and heads',fontsize=16,weight='bold')
  for j,col in enumerate([TEAL,WINE]):bb.plot(d['xs'][:,j],d['F'],c=col,lw=1.4,label='S'+str(j+1))
  bb.set(xlabel='$h_i$ (mm)',ylabel=r'$P/P_{\max}$');bb.legend(fontsize=10,ncol=2,frameon=False);b.numbered(aa,q,'U_mm',cid,co);b.numbered(bb,q,'x',cid,WINE)
  f.text(.012,.04,r'Photos: $U_{\mathrm{img}}$ (mm). Force-video registration uses duration-only pairing.',fontsize=12,color=GRAY);ps.append(save(f,'two_'+cid))
 combine(ps,O/'Figures/SI/Figure_S12.pdf')

def build():
 setup();main2();main3();experimental()
 shutil.copy2(PRE/'Figures/Figure_1.pdf',O/'Figures/Main/Figure_1.pdf');shutil.copy2(PRE/'Panels/Figure_5_part1.pdf',O/'Figures/Main/Figure_4.pdf');shutil.copy2(PRE/'Panels/Figure_6_part1.pdf',O/'Figures/Main/Figure_6.pdf')
 for n in range(1,7):render(O/f'Figures/Main/Figure_{n}.pdf',O/f'Figures/Main/Figure_{n}.png',6000 if n==5 else 4400)
 for n in ['12','13','15_part1','15_part2']:render(O/f'Figures/SI/Figure_S{n}.pdf',O/f'Figures/SI/Figure_S{n}.png')
 print('MAIN AND EXPERIMENTAL SI FIGURES BUILT',flush=True)
if __name__=='__main__':build()
