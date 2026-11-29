from pathlib import Path
import sys,re
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');sys.path.insert(0,str(O/'Code'))
import build_figures as b
s=(O/'Code/build_figures.py').read_text('utf-8-sig')
s=s.replace("a.set_title('Absolute directions' if j==0 else 'Subtract reference directions',fontsize=17,pad=11)","a.set_title('Absolute directions' if j==0 else 'Rotation increments',fontsize=16,pad=0)")
s=s.replace("a.text(.12,1.14,", "a.text(.52,.75,").replace("a.text(.43,.78,", "a.text(.52,.49,").replace("a.text(.38,.42,", "a.text(.52,.23,")
s=s.replace("if j:\n   a.plot", "if j:\n   for artist in list(a.texts)+list(a.patches)+list(a.lines):artist.remove()\n   a.plot")
s=s.replace("a.plot([0,0],[0,1.33],c=GRAY,ls=':',lw=1)","pass")
s=s.replace("[.405+j*.293,.048,.267,.33]", "[.405+j*.293,.035,.267,.30]")
(O/'Code/build_figures.py').write_text(s,encoding='utf-8')
exec(compile(s[:s.index('def main3():')],str(O/'Code/build_figures.py'),'exec'),b.__dict__)
b.main2()
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import ScalarFormatter
from matplotlib.patches import Patch
import numpy as np,fitz
import tonight_plates as q,standard_figures as st
caps={};q.save=lambda f,n:caps.update({str(n):f});st.save=q.save
st.three();st.four();f3=caps['3'];f4=caps['4']
f3.set_size_inches(7.14,8.05)
for j in range(4):
 for k in range(3):
  a=f3.axes[j*5+k];a.set_position([.014+k*.160,1-(.071+j*.225)-.178,.145,.178])
for j in range(4):
 a=f3.axes[j*5+3];a.set_position([.29,1-(.036+j*.225)-.033,.21,.033])
 a=f3.axes[j*5+4];a.set_position([.585,1-(.073+j*.225)-.135,.39,.135])
for t in f3.texts:
 if t.get_text() in ['0','0.11','0.30']:t.set_position((.0865+['0','0.11','0.30'].index(t.get_text())*.160,t.get_position()[1]))
 if t.get_text() in ['e','f','g','h']:t.set_position((.532,t.get_position()[1]))
 if 'crossbar' in t.get_text().lower() or 'neck' in t.get_text().lower():t.set_visible(False)
for a in f3.axes:
 if a.axison:
  a.tick_params(labelsize=8,length=2,pad=1);a.xaxis.label.set_size(8.5);a.yaxis.label.set_size(8.5);a.xaxis.labelpad=1;a.yaxis.labelpad=1
 for t in a.texts:t.set_fontsize(min(t.get_fontsize(),7))
for t in f3.texts:t.set_fontsize(min(t.get_fontsize(),9))
for lg in f3.legends:
 for t in lg.texts:t.set_fontsize(8)
b.save(f3,'Main3_left',dpi=450)
f4.set_size_inches(3.26,8.05)
for t in list(f4.texts):t.remove()
for lg in list(f4.legends):lg.remove()
positions=[[.19,.79,.30,.15],[.64,.79,.30,.15],[.045,.407,.15,.22],[.235,.407,.15,.22],[.59,.433,.36,.16],[.24,.226,.69,.104],[.24,.058,.69,.104]]
for k,(a,pos) in enumerate(zip(f4.axes,positions)):
 a.set_position(pos);a.tick_params(labelsize=6.2,pad=1,length=2)
 if a.get_legend():a.get_legend().remove()
 a.xaxis.label.set_size(6.7);a.yaxis.label.set_size(6.7);a.xaxis.labelpad=1;a.yaxis.labelpad=1
 for t in a.texts:t.set_fontsize(min(t.get_fontsize(),6.5))
 if k<2:a.set_xticks([2,6,10]);a.set_yticks([2,6,10]);a.set_xlabel(r'$w_{\mathrm{B}}$ (mm)');a.set_ylabel(r'$w_{\mathrm{T}}$ (mm)' if k==0 else '')
 if k==4:
  for l in a.lines:l.set_ydata(np.asarray(l.get_ydata())*1e-4)
  lo,hi=a.get_ylim();a.set_ylim(lo*1e-4,hi*1e-4);a.set_yticks([-2e-4,0,2e-4]);fm=ScalarFormatter(useMathText=True);fm.set_powerlimits((-4,-4));a.yaxis.set_major_formatter(fm);a.yaxis.get_offset_text().set_size(6.2);a.set_ylabel(r'$\mathrm{d}(p_2/E_*)/\mathrm{d}U$ (mm$^{-1}$)',fontsize=6.0)
 if k>=5:a.set_xlabel('$U$ (mm)');a.set_ylabel('$A_i$')
def tag(x,y,l,title):f4.text(x,y,l+'  '+title,fontsize=8,weight='bold',va='top')
tag(.04,.98,'i','RR');tag(.56,.98,'j','RL')
f4.legend([Patch(fc=c) for c in ['#bbdedb','#dbafc6','#507e9b','#dfb264']],['Lower only','Upper only','Lower → upper','Lower → both'],ncol=2,loc='upper left',bbox_to_anchor=(.035,.744),fontsize=6.1,frameon=False,columnspacing=.6,handlelength=.8)
f4.legend([Line2D([],[],marker=m,c=b.INK,ls='',mfc='white',ms=3) for m in ['o','D','*']],['FEM','Rate sample','8/8 mm'],ncol=3,loc='upper left',bbox_to_anchor=(.035,.69),fontsize=5.8,frameon=False,columnspacing=.5,handlelength=.7)
tag(.04,.649,'k','Necks');tag(.46,.649,'l','Moment rate')
f4.text(.10,.393,'RR 2/8',fontsize=6,ha='center');f4.text(.31,.393,'RL 4/8',fontsize=6,ha='center')
f4.legend([Line2D([],[],c=c,marker=m,ls='',ms=3) for c,m in [(b.GRAY,'o'),(b.TEAL,'s'),(b.WINE,'D')]],['Direct','Lower opening','Total'],loc='upper left',bbox_to_anchor=(.50,.391),fontsize=6,frameon=False,handlelength=.7,labelspacing=.15)
tag(.04,.353,'m','RR 2/8 mm');tag(.04,.184,'n','RL 4/8 mm')
f4.legend([Line2D([],[],c=b.INK,lw=1.4),Line2D([],[],c=b.TEAL,marker='o',ls='',mfc='white',ms=3),Line2D([],[],c=b.WINE,marker='s',ls='',mfc='white',ms=3)],['Model','FEM lower','FEM upper'],loc='lower center',bbox_to_anchor=(.54,.001),ncol=3,fontsize=5.7,frameon=False,handlelength=1.4,columnspacing=.65,handletextpad=.4,borderaxespad=.1)
b.save(f4,'Main3_right',dpi=450)
f=fitz.open();p=f.new_page(width=10.4*72,height=8.05*72)
for name,x,w in [('Main3_left',0,7.14),('Main3_right',7.14,3.26)]:
 d=fitz.open(O/f'Panels/{name}.pdf');p.show_pdf_page(fitz.Rect(x*72,0,(x+w)*72,8.05*72),d,0);d.close()
f.save(O/'Figures/Main/Figure_3.pdf');f.close()
for n in [2,3]:b.render(O/f'Figures/Main/Figure_{n}.pdf',O/f'Figures/Main/Figure_{n}.png')