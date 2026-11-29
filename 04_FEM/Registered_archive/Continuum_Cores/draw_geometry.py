from regular_continuum import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from copy import deepcopy
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'Figures';OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
def draw(ax,p,label,clamp=False):
    X,C,lips,mouth,bot,top,fixed=geometry(p);ax.add_collection(PolyCollection(X[C],facecolor='#bec9ce',edgecolor='none',rasterized=True))
    if clamp:
        for cy in [p['clamp_bottom']*p['H'],p['H']*(1-p['clamp_top'])]:ax.axhline(cy,color='#232f3e',lw=1.4)
        ax.axhspan(0,max(p['clamp_bottom']*p['H'],.6),color='#243f53',alpha=.5);ax.axhspan(min(p['H']*(1-p['clamp_top']),p['H']-.6),p['H'],color='#243f53',alpha=.5)
    for i,z in enumerate(p['positions']):ax.text(5.,z*p['H'],f'S{i+1}',fontsize=8,va='center')
    ax.set(xlim=(-5,9),ylim=(-3,85),aspect='equal',title=label);ax.set_xticks([]);ax.set_yticks([])
fig,axes=plt.subplots(1,6,figsize=(10,5.2),gridspec_kw={'width_ratios':[1,1,1,.3,1.3,1.3]})
for ax,n in zip(axes[:3],[2,3,4]):draw(ax,defaults(n),f'{n} slits',True)
axes[3].axis('off')
p=defaults();p['gaps'][1]=.48;draw(axes[4],p,'Gap only\n$g_2/W=0.06$')
p=defaults();p['positions'][1]=.4;draw(axes[5],p,'Position only\n$y_2/H=0.40$')
fig.suptitle('Constant outer width and identical round heads',fontsize=14,y=.97)
fig.text(.05,.035,'Fixed: $H/W=10$, $D/W=0.8$, $r/W=0.075$. No local outer widening or terminal necks.',fontsize=10)
fig.subplots_adjust(left=.03,right=.98,bottom=.1,top=.85,wspace=.3)
for ext in ['png','pdf','svg']:fig.savefig(OUT/('Figure_U1_Regular_Geometry.'+ext),dpi=220)
plt.close(fig)
fig,axes=plt.subplots(2,4,figsize=(10,9))
for ax,word in zip(axes[0],['RRR','RRL','RLR','RLL']):p=defaults();p['sides']=word;draw(ax,p,word,True)
for ax,(cb,ct) in zip(axes[1],[(0,.05),(.025,.025),(.05,0),(0,0)]):p=defaults();p['clamp_bottom']=cb;p['clamp_top']=ct;draw(ax,p,f'$c_B/H={cb:g}$, $c_T/H={ct:g}$',True)
fig.subplots_adjust(left=.03,right=.98,bottom=.05,top=.93,hspace=.35,wspace=.25)
for ext in ['png','pdf','svg']:fig.savefig(OUT/('Figure_US1_Orientation_Boundary.'+ext),dpi=200)
plt.close(fig)
