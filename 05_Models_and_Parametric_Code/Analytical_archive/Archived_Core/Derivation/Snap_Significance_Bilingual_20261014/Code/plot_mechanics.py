"""Figures from archived equilibria and explicit zero-load output postprocessing."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parents[1]
FIG=ROOT/'Figures';FIG.mkdir(exist_ok=True)
D=json.loads((ROOT/'Research/mechanics_events.json').read_text(encoding='utf-8'))
O=json.loads((ROOT/'Research/output_design.json').read_text(encoding='utf-8'))
H=D['histories']['N2'];U=np.array(H['strain'])*100;F=np.array(H['F']);X=np.array(H['x']);A=np.array(H['a'])
EV=[e for e in D['sampled_events'] if e['n']==2]
FIX=[e for e in D['fixed_U_channels'] if e['name'].startswith('N2')]
SEG=[slice(0,23),slice(23,59),slice(59,61)]
BLUE='#28689b';ORANGE='#cf651b';GREEN='#2b9478';PURPLE='#835499';INK='#233442';RED='#b02c44'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.labelsize':9,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'xtick.labelsize':8,'ytick.labelsize':8,'xtick.major.width':.6,'ytick.major.width':.6,'lines.linewidth':1.35,'legend.fontsize':7.7,'legend.frameon':False,'pdf.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white','mathtext.fontset':'dejavusans'})
def save(fig,name,notes):
    fig.savefig(FIG/f'{name}.png',dpi=300)
    fig.savefig(FIG/f'{name}.svg')
    fig.savefig(FIG/f'{name}.pdf')
    plt.close(fig)
    return {'name':name,'width_inches':7,'formats':['png','svg','pdf'],'png_dpi':300,'notes':notes,'source_data':str(ROOT/'Research/mechanics_events.json')}
def label(ax,letter,title):
    ax.set_title(title,loc='left',pad=9)
    ax.text(-.15,1.045,letter,transform=ax.transAxes,weight='bold',fontsize=11)
def branch(ax,x,y,color,label=None):
    for j,s in enumerate(SEG):ax.plot(x[s],y[s],'-',color=color,label=label if j==0 else None,zorder=3)
def arrow(ax,a,b,color=INK,linewidth=1.1):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',mutation_scale=8,color=color,lw=linewidth,linestyle=(0,(3,2)),shrinkA=2,shrinkB=2),zorder=5)
def endpoint(ax,a,b,color):
    ax.plot(*a,'o',ms=3.3,mfc='white',mec=color,mew=.85,zorder=6)
    ax.plot(*b,'o',ms=3.3,color=color,zorder=6)
def loading_markers(ax,ys):
    for j,e in enumerate(EV):
        i=e['post_frame'];aa=(U[i-1],ys[i-1]);bb=(U[i],ys[i]);arrow(ax,aa,bb,[ORANGE,PURPLE][j]);endpoint(ax,aa,bb,[ORANGE,PURPLE][j])
def fig02():
    fig,axs=plt.subplots(2,2,figsize=(7,5.9));fig.subplots_adjust(left=.105,right=.98,bottom=.15,top=.935,hspace=.47,wspace=.36)
    ax=axs[0,0];branch(ax,U,F,BLUE);loading_markers(ax,F)
    ax.set(xlabel='Compression $U/H$ (%)',ylabel='Compressive reaction $F$ (N)',xlim=(0,12.4),ylim=(-.005,.177))
    label(ax,'a','Two force drops during compression')
    ax.annotate('1',(4.5,.145),xytext=(6,.163),arrowprops=dict(arrowstyle='-',color=ORANGE,lw=.7),color=ORANGE,weight='bold')
    ax.annotate('2',(11.7,.11),xytext=(9.7,.079),arrowprops=dict(arrowstyle='-',color=PURPLE,lw=.7),color=PURPLE,weight='bold')
    ax=axs[0,1]
    for j,c in enumerate([BLUE,GREEN]):branch(ax,U,X[:,j],c,f'S{j+1}');loading_markers(ax,X[:,j])
    ax.axhline(0,color='.8',lw=.5,zorder=0);ax.set(xlabel='Compression $U/H$ (%)',ylabel='Lateral mouth motion $x_i$ (mm)',xlim=(0,12.4),ylim=(-8.6,22.5));ax.legend(loc='upper left',ncol=2)
    label(ax,'b','Same S1 moves right, then left')
    ax.annotate('1',(4.5,7.8),xytext=(3.2,11),color=ORANGE,weight='bold',arrowprops=dict(arrowstyle='-',color=ORANGE,lw=.7))
    ax.annotate('2',(11.7,18.5),xytext=(9.5,21.4),color=PURPLE,weight='bold',arrowprops=dict(arrowstyle='-',color=PURPLE,lw=.7))
    ax=axs[1,0]
    for j,c in enumerate([BLUE,GREEN]):branch(ax,U,A[:,j],c,f'S{j+1}');loading_markers(ax,A[:,j])
    ax.set(xlabel='Compression $U/H$ (%)',ylabel='Normal aperture $a_i$ (mm)',xlim=(0,12.4),ylim=(-.5,14.2));ax.legend(loc='upper left',ncol=2)
    label(ax,'c','Both apertures increase at stage 2')
    ax=axs[1,1];branch(ax,X[:,0],F,BLUE)
    for j,e in enumerate(EV):
        i=e['post_frame'];aa=(X[i-1,0],F[i-1]);bb=(X[i,0],F[i]);arrow(ax,aa,bb,[ORANGE,PURPLE][j]);endpoint(ax,aa,bb,[ORANGE,PURPLE][j])
        mid=((aa[0]+bb[0])/2,(aa[1]+bb[1])/2);ax.annotate(str(j+1),mid,xytext=((-4,9) if j==0 else (-15,-2)),textcoords='offset points',color=[ORANGE,PURPLE][j],weight='bold')
    ax.set(xlabel='S1 lateral motion $x_1$ (mm)',ylabel='Compressive reaction $F$ (N)',xlim=(-1,22),ylim=(-.005,.177))
    label(ax,'d','Reaction versus lateral output')
    ax.text(.04,.07,'$F$ and $x_1$ are not conjugate.',transform=ax.transAxes,color='.32',fontsize=7.4)
    fig.text(.105,.043,'Lines: computed equilibrium branches. Dashed arrows: adjacent-state changes.',fontsize=8,color='.25')
    fig.text(.105,.017,'Arrows do not represent dynamic trajectories; force and mouth coordinates use fixed signs.',fontsize=7.5,color='.4')
    return save(fig,'02_rl_response','RL original registered geometry. Branches broken at event frames 23 and 59. All connecting arrows are sampled finite-load changes, not trajectories. F-x1 area/slope has no conjugate work/stiffness interpretation.')
def fig03():
    fig,axs=plt.subplots(1,2,figsize=(7,3.65));fig.subplots_adjust(left=.105,right=.98,bottom=.23,top=.77,wspace=.39)
    for ax in axs:
        ax.axhline(0,color='.6',lw=.65,zorder=0);ax.axvline(0,color='.6',lw=.65,zorder=0)
        ax.set_xlim(-3.5,3.5);ax.set_xticks([-3,0,3])
    ax=axs[0];ax.set_ylim(-3,3);ax.set_yticks([-3,0,3]);ax.set(xlabel='First S1 increment $\Delta x_1^{(1)}$ (mm)',ylabel='Second S1 increment $\Delta x_1^{(2)}$ (mm)');label(ax,'a','Direction of two successive events')
    for xx,yy,t in [(.05,.91,'Opposite'),(.68,.91,'Same'),(.05,.25,'Same'),(.68,.25,'Opposite')]:ax.text(xx,yy,t,transform=ax.transAxes,fontsize=7.8,color='.57',zorder=0)
    ax.scatter(EV[0]['deltaX'][0],EV[1]['deltaX'][0],s=40,color=BLUE,zorder=5)
    ax.scatter(FIX[0]['deltaX'][0],FIX[1]['deltaX'][0],s=40,facecolor='white',edgecolor=BLUE,linewidth=1.35,zorder=5)
    ax.text(.06,.40,'RL, output S1',transform=ax.transAxes,color=BLUE,fontsize=8)
    ax=axs[1];ax.set_ylim(-40,21);ax.set_yticks([-40,-20,0,20]);ax.set(xlabel='S1 lateral increment $\Delta x_1$ (mm)',ylabel='Reaction change $\Delta F$ (mN)');label(ax,'b','Direction and reaction at each event')
    for xx,yy,t in [(.03,.91,'Left / force rise'),(.54,.91,'Right / force rise'),(.03,.57,'Left / force drop'),(.54,.57,'Right / force drop')]:ax.text(xx,yy,t,transform=ax.transAxes,fontsize=7.0,color='.57',zorder=0)
    for j,(e,f) in enumerate(zip(EV,FIX)):
        c=[ORANGE,PURPLE][j]
        ax.scatter(e['deltaX'][0],e['deltaF']*1000,s=38,color=c,zorder=5)
        ax.scatter(f['deltaX'][0],f['deltaF']*1000,s=38,facecolor='white',edgecolor=c,linewidth=1.3,zorder=5)
        ax.annotate(f'Stage {j+1}',(e['deltaX'][0],e['deltaF']*1000),xytext=((-39,-13) if j==0 else (9,-1)),textcoords='offset points',fontsize=8,color=c)
    handles=[Line2D([],[],marker='o',ms=5,ls='none',color=INK,label='Adjacent loading states'),Line2D([],[],marker='o',ms=5,ls='none',mfc='white',mec=INK,label='Same-$U$ A/B states')]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.54,.975),ncol=2,columnspacing=1.5,handletextpad=.5)
    fig.text(.105,.055,'All reaction changes are decreases; the reaction force itself remains positive.',fontsize=7.5,color='.35')
    return save(fig,'03_signed_maps','RL only, same physical lateral output S1. Panel a compares two successive increments; panel b maps each event separately. Filled means finite-step change, open means endpoint difference at the same U; neither implies a verified dynamic landing.')
def evaluate_affine(c,w):return c[0]+c[1]*w
def window(z,w):
    v={k:evaluate_affine(c,w) for k,c in z['endpoint_coefficients_mm'].items()};return np.maximum(v['pre1'],v['post2']),np.minimum(v['post1'],v['pre2'])
def fig04():
    fig,axs=plt.subplots(1,2,figsize=(7,3.95));fig.subplots_adjust(left=.105,right=.98,bottom=.22,top=.78,wspace=.36)
    mean=np.array(O['full_sampled_history_w05_xc625']['x_out_mm']);ax=axs[0];branch(ax,U,mean,BLUE);loading_markers(ax,mean)
    ax.axhline(6.25,color=RED,lw=.95,ls=(0,(4,2)));ax.text(.45,6.65,'$x_c=6.25$ mm',color=RED,fontsize=8)
    ax.set(xlabel='Compression $U/H$ (%)',ylabel='Mean output $(x_1+x_2)/2$ (mm)',xlim=(0,12.4),ylim=(-.35,15.8));label(ax,'a','A virtual threshold switches on, then off')
    ins=ax.inset_axes([.13,.72,.56,.2]);ins.set_facecolor('#ffffff')
    for s,level in zip(SEG,[0,1,0]):ins.plot(U[s],[level]*len(U[s]),lw=1.5,color=BLUE)
    ins.set(xlim=(0,12.3),ylim=(-.15,1.15),xticks=[0,6,12],yticks=[0,1]);ins.tick_params(labelsize=6,length=2,pad=1);ins.set_ylabel('State',fontsize=6.5,labelpad=2);ins.set_title('$x_{out}>x_c$',fontsize=7,pad=2)
    for e in EV:
        a,b=e['pre_frame'],e['post_frame'];ins.axvspan(U[a],U[b],color='#d9dce0',alpha=.7,zorder=0)
    ax.text(.04,.1,'Zero-load readout',transform=ax.transAxes,fontsize=7.7,color='.4')
    ax=axs[1];w=np.linspace(0,1,2001);la,ua=window(O['adjacent_loading'],w);lb,ub=window(O['fixed_U_channels'],w);lj=np.maximum(la,lb);uj=np.minimum(ua,ub)
    ax.fill_between(w,la,ua,where=ua>la,facecolor='#dce7ee',edgecolor='none',label='Adjacent-state window',zorder=1)
    ax.fill_between(w,lb,ub,where=ub>lb,facecolor='#a8d8c8',alpha=.63,edgecolor='none',label='Same-$U$ window',zorder=2)
    ax.fill_between(w,lj,uj,where=uj>lj,facecolor='none',edgecolor=GREEN,hatch='////',lw=0,label='Shared window',zorder=3)
    ax.plot(w,np.where(ua>la,ua,np.nan),color=BLUE,lw=.8);ax.plot(w,np.where(ua>la,la,np.nan),color=BLUE,lw=.8)
    ax.plot(w,np.where(ub>lb,ub,np.nan),color=GREEN,lw=.8,ls='--');ax.plot(w,np.where(ub>lb,lb,np.nan),color=GREEN,lw=.8,ls='--')
    ax.scatter([.5],[6.25],marker='*',s=75,color=RED,edgecolor='white',linewidth=.5,zorder=7)
    ax.annotate('$(0.5,\ 6.25\ \mathrm{mm})$',(.5,6.25),xytext=(.18,7.52),textcoords='data',color=RED,fontsize=8,arrowprops=dict(arrowstyle='-',lw=.75,color=RED))
    ax.set(xlabel='Readout weight $w$',ylabel='Threshold $x_c$ (mm)',xlim=(0,.64),ylim=(4.55,8.05),xticks=[0,.2,.4,.6]);label(ax,'b','Feasible threshold and readout weight')
    handles,labels=ax.get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.54,.975),ncol=3,fontsize=7.0,handlelength=1.7,columnspacing=1.1)
    fig.text(.105,.07,'$x_{out}=w x_1+(1-w)x_2$. Shaded windows enforce the same threshold at both events.',fontsize=8,color='.3')
    fig.text(.105,.027,'An averaging linkage is a design hypothesis; its output load and feedback are not simulated.',fontsize=7.5,color='.4')
    return save(fig,'04_output_design','Zero-load virtual readout from the archived RL equilibria. Left shows full sampled history and binary threshold states with unresolved event intervals. Right includes exact endpoint feasibility windows and their intersection. Same-U window is stricter here; no mechanical implementation claimed.')
if __name__=='__main__':
    metadata=[fig02(),fig03(),fig04()]
    (FIG/'mechanics_figures_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2))
