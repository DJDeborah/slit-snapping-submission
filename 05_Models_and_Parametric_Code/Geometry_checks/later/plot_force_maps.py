"""Two registered geometry planes and three independent force-transition conditions."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from force_staircase import OUT,BASE,DATA
plt.rcParams.update({'font.family':'Times New Roman','font.size':10,'mathtext.fontset':'stix','svg.fonttype':'none',
                     'pdf.fonttype':42,'axes.titleweight':'bold','axes.labelsize':11,'axes.spines.top':False,'axes.spines.right':False})
MAP=pd.read_csv(OUT/'force_maps.csv');EV=pd.read_csv(OUT/'force_events.csv');GAP=pd.read_csv(OUT/'force_intervals.csv')
curves_path=OUT/'plot_source_curves.csv'
if not curves_path.exists():
    sources=[BASE/f'paths/RL_T{t}_B{b}.csv' for t,b in [(10,6),(10,10),(5,4)]]
    sources.append(DATA/'mapped/RL_Y15_T7_B10_h0p2_PR2.csv')
    traces=[]
    for source in sources:
        tab=pd.read_csv(source,usecols=['U','chart','reaction_model','sample_role'])
        tab['trace']=source.stem
        traces.append(tab)
    pd.concat(traces,ignore_index=True).to_csv(curves_path,index=False)
curves=pd.read_csv(curves_path)
teal='#087D80';navy='#274B6D';wine='#963F64';gold='#BD832D';grey='#77838F'
classes={'zero events':('x','#B6BDC1','No switch'),'one event':('o',grey,'One switch'),
         'sampled descent':('v',teal,'Descent throughout sampled gaps'),'partial reload':('s',gold,'Partial force recovery'),
         'full reload':('^',wine,'Full force recovery'),'contains force rise':('*','#1E2022','Step-sensitive upward switch')}

def label(ax,i,title):
    ax.text(-.16,1.095,i,transform=ax.transAxes,fontsize=16,fontweight='bold',va='center')
    ax.set_title(title,loc='left',pad=11,fontsize=12)
    ax.tick_params(direction='out',length=3)

def save(fig,name):
    for ext in ['svg','pdf','png']:
        fig.savefig(OUT/f'{name}.{ext}',dpi=280,facecolor='white')
    plt.close(fig)

def map_axes(ax,plane):
    ax.set(xlabel=('Lower neck $w_B$ (mm)' if plane=='width' else 'Lower-slit shift $s$ (mm)'),
        ylabel='Upper neck $w_T$ (mm)',ylim=(1.55,10.5),yticks=[2,4,6,8,10])
    if plane=='width':ax.set(xlim=(1.6,10.4),xticks=[2,4,6,8,10])
    else:ax.set(xlim=(-22,22),xticks=range(-20,21,10))

def draw_atlas():
    fig,axs=plt.subplots(2,3,figsize=(13,8))
    fig.subplots_adjust(left=.075,right=.976,bottom=.157,top=.94,wspace=.37,hspace=.53)
    for j,plane in enumerate(['width','position']):
        key='wB_mm' if plane=='width' else 's_mm'
        for i,arch in enumerate(['RR','RL']):
            ax=axs[i,j];d=MAP[(MAP.architecture==arch)&(MAP.plane==plane)]
            label(ax,'abcdef'[3*i+j],f'{arch}  ·  '+('Two neck widths' if plane=='width' else 'Slit position and upper neck'))
            if i==0:
                z=d[d.n_finite==0];ax.scatter(z[key],z.wT_mm,marker='x',s=16,lw=.8,c='#ADB7BC')
                z=d[d.n_finite>0];h=ax.scatter(z[key],z.wT_mm,c=z.max_drop_pre_pct,cmap='viridis',
                    norm=Normalize(0,80),marker='o',s=22,lw=.25,edgecolors='white')
            else:
                for cls,(mk,c,_) in classes.items():
                    z=d[d.path_class==cls]
                    ax.scatter(z[key],z.wT_mm,marker=mk,s=65 if mk=='*' else 22,
                        c=c,linewidth=.7 if mk=='x' else .3,edgecolors='none' if mk=='x' else 'white',zorder=5 if mk=='*' else 3)
            map_axes(ax,plane)
            ax.text(1,.0,f'{len(d)} paths', transform=ax.transAxes,ha='right',va='bottom',fontsize=8.5,
                bbox=dict(facecolor='white',alpha=.8,edgecolor='none',pad=1.5))
    cb=fig.colorbar(h,ax=[axs[0,0],axs[0,1]],location='right',pad=.02,fraction=.022)
    cb.set_label('RR force drop (%)',fontsize=9);cb.set_ticks([0,20,40,60,80])
    ax=axs[0,2];label(ax,'c','RR upper release at fixed $w_B$')
    for b,c in [(5,navy),(8,teal),(10,wine)]:
        sub=EV[(EV.plane=='width')&(EV.architecture=='RR')&(EV.wB_mm==b)].sort_values('wT_mm')
        ax.plot(sub.wT_mm,sub.drop_pre_pct,'o-',ms=4,lw=1.25,c=c,label=f'$w_B={b}$ mm')
    ax.set(xlabel='Upper neck $w_T$ (mm)',ylabel='Same-input reaction drop (%)');ax.legend(frameon=False,fontsize=9,loc='lower left')
    ax=axs[1,2];label(ax,'f','Equal event count, different force recovery')
    for t,b,c in [(10,6,teal),(10,10,gold),(5,4,wine)]:
        d=curves[curves.trace==f'RL_T{t}_B{b}'];ax.plot(d.U,1e4*d.reaction_model,lw=1.5,color=c,label=f'{t}/{b}')
        e=EV[(EV.plane=='width')&(EV.architecture=='RL')&(EV.wT_mm==t)&(EV.wB_mm==b)]
        for name,face in [('P_pre','white'),('P_post',c)]:
            ax.scatter(e.U_mm,1e4*e[name],s=21,zorder=4,c=face,edgecolors=c,linewidth=.9)
    ax.set(xlabel='Shortening $U$ (mm)',ylabel=r'Reaction $10^4\hat P$ (mm$^{-1}$)',xlim=(-.5,25))
    ax.legend(title='$w_T/w_B$ (mm/mm)',frameon=False,fontsize=8.5,title_fontsize=9,loc='lower right')
    hs=[Line2D([],[],color=c,marker=m,ls='',markersize=6,label=text) for cl,(m,c,text) in classes.items()]
    fig.legend(handles=hs,ncol=3,loc='lower center',frameon=False,bbox_to_anchor=(.5,.015),columnspacing=2.8,fontsize=9.5)
    save(fig,'Geometry_force_staircase_maps')

def root_result(kind):
    return pd.read_csv(OUT/(kind+'_root_track.csv')),json.loads((OUT/(kind+'_root.json')).read_text())

def draw_transitions():
    fig,axs=plt.subplots(2,3,figsize=(13,7.5))
    fig.subplots_adjust(left=.072,right=.981,bottom=.101,top=.925,wspace=.41,hspace=.61)
    for ax,kind,k,head,xlab,ylab,col in zip(axs[0],['instant','recovery','tail'],'abc',
        ['Slope just after the second switch','Recovery before the third switch','Net force change over the final stroke'],
        ['Upper neck $w_T$ (mm)','Upper neck $w_T$ (mm)','Lower neck $w_B$ (mm)'],
        [r'$10^6 K^+_2$ (model units/mm)',r'$B_2/D_2-1$','$100[P(24.2)-P(20)]/P(20)$ (%)'],[teal,wine,navy]):
        tracked,res=root_result(kind);key='wB_mm' if kind=='tail' else 'wT_mm';fac=100 if kind=='tail' else 1
        label(ax,k,head);ax.axhline(0,c=grey,lw=.75)
        a=tracked[tracked.step==.2].sort_values(key);b=tracked[tracked.step==.1]
        ax.plot(a[key],fac*a.criterion,'o-',color=col,ms=4,lw=1.1,label='0.2 mm trace')
        ax.scatter(b[key],fac*b.criterion,marker='s',s=22,edgecolor=col,facecolor='white',zorder=5,label='0.1 mm trace')
        ax.set(xlabel=xlab,ylabel=ylab)
        fixed={'instant':'$w_B=5$ mm','recovery':'$w_B=8$ mm','tail':'$w_T=10$ mm'}[kind]
        ax.text(.04,.07,f'{fixed}\nTransition {res["root_mm"]:.4f} mm',transform=ax.transAxes,fontsize=9,
            bbox=dict(facecolor='white',alpha=.85,edgecolor='none',pad=1))
        if kind=='tail':ax.legend(frameon=False,fontsize=8.4,loc='center right')
    a=axs[1,0];label(a,'d','Two reactions at the same equilibrium fold')
    d=curves[curves.trace=='RL_Y15_T7_B10_h0p2_PR2']
    z=d[d.U.between(1.28,1.82)];a.plot(z.U,1e4*z.reaction_model,'-',lw=1.55,c=navy)
    ww=EV[EV.sample_id=='position_040'].iloc[:3]
    for j,row in enumerate(ww.itertuples()):
        c=wine if row.drop_pre_pct<0 else teal
        a.plot([row.U_mm]*2,[row.P_pre*1e4,row.P_post*1e4],color=c,lw=1.9)
        a.scatter([row.U_mm,row.U_mm],[row.P_pre*1e4,row.P_post*1e4],s=28,edgecolors=c,facecolors=['white',c],zorder=4)
    a.set(xlabel='Shortening $U$ (mm)',ylabel=r'Reaction $10^4\hat P$ (mm$^{-1}$)')
    a.text(.04,.05,'RL, $s=+15$ mm, $w_T/w_B=7/10$',transform=a.transAxes,fontsize=8.5)
    a=axs[1,1];label(a,'e','Step refinement changes the selected path')
    audit=json.loads((OUT/'force_rise_audit.json').read_text());ts=audit['additional_traces']
    for i,row in enumerate(ts):
        for e in row['events']:
            c=teal if e['D_pct']>=0 else wine
            a.scatter(i,e['D_pct'],marker='o' if e['D_pct']>=0 else 'v',s=37,c=c)
    a.axhline(0,color=grey,lw=.7);a.set(xticks=range(len(ts)),xticklabels=[str(x['step']) for x in ts],
      xlabel='Nominal step $h$ (mm)',ylabel='Signed reaction drop (%)',xlim=(-.45,3.45),ylim=(-12.5,14))
    a.annotate('Upward candidate',xy=(0,-8.6),xytext=(.5,-8.7),fontsize=9,arrowprops=dict(arrowstyle='-',lw=.7))
    a=axs[1,2];label(a,'f','Energy lowering and signed reaction change')
    for plane,m,c in [('width','o',navy),('position','^',teal)]:
        z=EV[EV.plane==plane];a.scatter(z.G,z.drop_pre_pct,s=9,c=c,marker=m,alpha=.65,lw=0,label=plane.title()+' scan')
    z=EV[EV.D<0];a.scatter(z.G,z.drop_pre_pct,s=50,marker='v',c=wine,zorder=5)
    a.axhline(0,c=grey,lw=.7);a.set(xscale='log',xlabel=r'Energy decrease $G$ (model units)',ylabel='Signed reaction drop (%)')
    a.legend(loc='upper left',frameon=False,fontsize=8.6)
    save(fig,'Resolved_force_transitions')

if __name__=='__main__':
    draw_atlas();draw_transitions()
