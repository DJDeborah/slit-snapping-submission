"""Visualize sampled and root-solved boundaries; no interpolated classes."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize
from matplotlib.lines import Line2D
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
out=Path(__file__).resolve().parent
def read(f): return pd.read_csv(out/f)
base=read('baseline_grid.csv'); graz=read('lower_contact_grazing.csv')
law=read('geometry_law_transition.csv'); cuts=read('law_slices.csv')
roots=read('physical_width_transitions_s080.csv'); prof=read('fixed_U_profiles.csv')
burg='#913951'; teal='#087E83'; navy='#244B73'; gray='#B6BDC3';gold='#A66C27'
plt.rcParams.update({'font.family':'Times New Roman','mathtext.fontset':'stix','axes.titleweight':'bold','axes.labelweight':'normal',
    'font.size':10,'axes.linewidth':.8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
fig,axs=plt.subplots(2,3,figsize=(12.1,7.05))
fig.subplots_adjust(left=.073,right=.987,bottom=.09,top=.905,hspace=.59,wspace=.34)
def panel(i,title,sub):
    a=axs.flat[i]
    a.text(-.18,1.13,'abcdef'[i],transform=a.transAxes,weight='bold',fontsize=16,va='center')
    a.set_title(title,loc='left',fontsize=12.4,pad=19)
    a.text(0,1.017,sub,transform=a.transAxes,color='#525860',fontsize=9,va='bottom')
    a.tick_params(direction='out',length=3)
    return a
def geometry_axes(a,ylim):
    a.set(xlabel='Top neck width, $w_T$ (mm)',ylabel='Bottom neck width, $w_B$ (mm)',xlim=(1.45,10.55),ylim=ylim,xticks=[2,4,6,8,10])
a=panel(0,'Does the lower slit make contact?','Registered RR opening law, $s=1$')
contact=base.archived_word.str.contains('contact_1')
for mask,c,m,label in [(~contact,gray,'o','Remains free'),(contact,teal,'s','Contact then release')]:
    d=base[mask];a.scatter(d.wT_mm,d.wB_mm,s=22,color=c,marker=m,linewidths=.2,label=label)
a.plot(graz.wT_mm,graz.wB_graze_mm,c=burg,lw=1.5,label='Grazing condition')
geometry_axes(a,(.27,10.55));a.set_yticks([2,4,6,8,10])
a.legend(frameon=False,ncol=2,fontsize=7.6,loc='lower left',handletextpad=.18,labelspacing=.1,borderpad=.0,columnspacing=.8)
a=panel(1,'When does release lose stability?','Critical lower angular stiffness ratio, $s_*$')
d=law.query("status=='verified'")
palette=LinearSegmentedColormap.from_list('threshold',['#DFE9E9','#9CC8C6','#448C93','#234D70','#30394D'])
im=a.scatter(d.wT_mm,d.wB_mm,c=d.s,s=112,marker='s',cmap=palette,norm=Normalize(.28,.9),lw=0)
a.scatter([2],[10],marker='x',color=burg,s=34,lw=1.4)
geometry_axes(a,(6.08,10.53));a.set_yticks([7,8,9,10])
cbax=a.inset_axes([.56,.045,.39,.036]);cbar=fig.colorbar(im,cax=cbax,orientation='horizontal',ticks=[.3,.6,.9]);cbax.tick_params(labelsize=7.5,length=2,pad=0)
cbax.xaxis.set_ticks_position('top')
a.text(.01,.035,'×  other contact unloads',transform=a.transAxes,fontsize=8.0,color=burg)
a=panel(2,'Geometry selects the release mode','One fixed comparison law, $s=0.80$')
for status,c,m,lab in [('continuous',teal,'o','Stable release'),('unstable',burg,'^','Opening unstable'),('unverified',gray,'x','Outside chart')]:
    d=cuts.query('s==.8 and status==@status')
    a.scatter(d.wT_mm,d.wB_mm,s=30,c=c,marker=m,lw=.9,label=lab,zorder=3)
rr=roots.sort_values('wT_mm')
a.plot(rr.wT_mm,rr.wB_mm,c='#222529',lw=1,label='Solved zero curvature')
a.plot(rr.wT_mm,rr.wB_mm,'o',ms=3,mfc='white',mec='#222529',mew=.65)
geometry_axes(a,(6.08,10.53));a.set_yticks([7,8,9,10]);a.legend(loc='lower left',bbox_to_anchor=(-.02,.01),ncol=2,fontsize=7.5,frameon=False,columnspacing=.6,handletextpad=.25,borderpad=.15,labelspacing=.2)
a=panel(3,'Released curvature crosses zero','Lower release at $w_T=8$ mm')
for s,c,mark,lab in [(1,navy,'s','Registered $s=1$'),(.8,teal,'o','Controlled $s=0.80$')]:
    d=cuts.query('s==@s and wT_mm==8')
    a.plot(d.wB_mm,1e6*d.mu_OC,marker=mark,c=c,ms=5,lw=1.6,label=lab)
x=roots.query('wT_mm==8').iloc[0].wB_mm
a.axhline(0,c='#626A71',lw=.8);a.plot(x,0,'o',c=burg,ms=5)
a.annotate('9.168 mm',xy=(x,0),xytext=(8.56,-1.3),color=burg,arrowprops=dict(arrowstyle='-',color=burg,lw=.7),fontsize=8.8)
a.set(xlabel='Bottom neck width, $w_B$ (mm)',ylabel=r'Released $\mu$ ($10^{-6}$ mm$^{-2}$)',xticks=[7,8,9,10],xlim=(6.85,10.15),ylim=(-1.9,8.9))
a.legend(frameon=False,fontsize=8.5,loc='upper right')
a=panel(4,'A finite opening lowers the energy','Same-input energy sections, $s=0.80$, $w_T=8$ mm')
for b,c in [(8,navy),(9,teal),(10,burg)]:
    d=prof.query('wB_mm==@b and clearance_rad<=.031')
    a.plot(d.clearance_rad,1e8*d.Delta_Ehat,c=c,lw=1.7,label=f'$w_B={b}$ mm')
v=prof.query('wB_mm==10').sort_values('Delta_Ehat').iloc[0]
a.plot(v.clearance_rad,1e8*v.Delta_Ehat,'o',c=burg,ms=5)
a.annotate('1.43% reaction drop',xy=(v.clearance_rad,1e8*v.Delta_Ehat),xytext=(.012,-1.05),arrowprops=dict(arrowstyle='-',color=burg,lw=.7),color=burg,fontsize=8.4)
a.axhline(0,c='#626A71',lw=.7)
a.set_yscale('symlog',linthresh=.6,linscale=.8)
a.set(xlabel='Lower angular clearance (rad)',ylabel=r'Energy change, $10^8\,\Delta\hat E$',xlim=(-.001,.032),ylim=(-1.45,10.5),xticks=[0,.01,.02,.03],yticks=[-1,0,1,5,10],yticklabels=['−1','0','1','5','10'])
a.legend(frameon=False,fontsize=8.4,loc='upper left',labelspacing=.15)
a=panel(5,'Which neck shifts the stability margin?','Local sensitivity on the $s=0.80$ transition')
for side,c,marker in [('B',burg,'o'),('T',navy,'s')]:
    x=rr.wT_mm
    v=abs(rr['w'+side+'_mm']*rr['dkappa_dw'+side])
    a.plot(x,1e5*v,marker=marker,c=c,ms=4.5,lw=1.6,label=('Bottom' if side=='B' else 'Top')+' neck')
a.axvline(8,c='#8D9093',ls=':',lw=.8);a.text(8.05,48,'7.06× at 8 mm',fontsize=8.8)
a.set(xlabel='Top neck width at transition (mm)',ylabel=r'$10^5 |w_i\,\partial\kappa/\partial w_i|$',xlim=(5.65,10.27),xticks=[6,7,8,9,10])
a.legend(frameon=False,loc='center right',fontsize=8.5,bbox_to_anchor=(1.02,.38))
for ext in ['svg','pdf','png']:fig.savefig(out/f'RR_first_release_map.{ext}',dpi=270,pad_inches=.06)
