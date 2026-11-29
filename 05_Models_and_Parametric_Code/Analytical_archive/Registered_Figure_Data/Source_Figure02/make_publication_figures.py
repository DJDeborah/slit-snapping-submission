from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import FancyBboxPatch, Patch

ROOT=Path(__file__).resolve().parent
OPS=['e','rpi','mv','mh']; OP_LABEL={'e':r'$e$','rpi':r'$R_2$','mv':r'$m_v$','mh':r'$m_h$'}
PAIR_ORBIT={
('e','e'):'A',('mv','mv'):'A',('mh','mh'):'A',('rpi','rpi'):'A',
('mv','e'):'B',('e','mv'):'B',('rpi','mh'):'B',('mh','rpi'):'B',
('mv','mh'):'C',('e','rpi'):'C',('e','mh'):'D',('mv','rpi'):'D',
('rpi','e'):'E',('mh','mv'):'E',('mh','e'):'F',('rpi','mv'):'F'}
ORBIT_COLOR={'A':'#4C78A8','B':'#72B7B2','C':'#F2CF5B','D':'#54A24B','E':'#E45756','F':'#B279A2'}
FAMILY_COLOR={'RR':'#315D7A','RL':'#D47A2C'}
MOTIF_COLOR={'one outer hinge':'#4C78A8','staggered outer-inner pair':'#72B7B2','two inner hinges':'#777777',
             'two outer hinges':'#355C9A','three active hinges':'#F2CF5B','four active hinges':'#54A24B',
             'adjacent outer-inner pair':'#E45756','other':'#B279A2'}

def case_geometry(case):
    xy={int(n[0]):np.asarray(n[3:5],float) for n in case['nodes']};tri=[];edges=Counter()
    for e in case['elements']:
        c=[int(v) for v in e[1:]]
        for j in range(1,len(c)-1):
            ids=[c[0],c[j],c[j+1]]
            if all(k in xy for k in ids):tri.append(np.vstack([xy[k] for k in ids]))
        for a,b in zip(c,c[1:]+c[:1]):edges[tuple(sorted((a,b)))]+=1
    bd=[np.vstack([xy[a],xy[b]]) for (a,b),n in edges.items() if n==1]
    return tri,bd

def box(ax,xy,w,h,title,sub,fc,ec='#AAB3B9'):
    p=FancyBboxPatch(xy,w,h,boxstyle='round,pad=.018,rounding_size=.025',facecolor=fc,edgecolor=ec,linewidth=1.2)
    ax.add_patch(p);ax.text(xy[0]+w/2,xy[1]+h*.64,title,ha='center',va='center',weight='bold',fontsize=11)
    ax.text(xy[0]+w/2,xy[1]+h*.30,sub,ha='center',va='center',fontsize=8.5,color='#4E555A')

def fig1(cases):
    fig=plt.figure(figsize=(14,8.3));gs=fig.add_gridspec(2,1,height_ratios=[1.05,1.25],hspace=.15)
    ax=fig.add_subplot(gs[0]);ax.set_axis_off();ax.set_xlim(0,1);ax.set_ylim(0,1)
    box(ax,(.015,.55),.17,.27,r'$a=(\chi,g_U,g_L)$','architecture label','#EEF3F7')
    box(ax,(.215,.55),.17,.27,r'$[a]_G,\;H_a$','orbit + isotropy','#EAF1F8')
    box(ax,(.415,.55),.17,.27,r'$\Gamma_a$','complete BVP symmetry','#F1F4F5')
    box(ax,(.615,.55),.17,.27,r'$q_a(U),\;\Sigma(q)$','branch + state isotropy','#F2F5EF')
    box(ax,(.815,.55),.17,.27,r'$\{\beta,\alpha,F\}$','equivariant observables','#F7F2EC')
    for x in (.185,.385,.585,.785):ax.annotate('',xy=(x+.03,.685),xytext=(x,.685),arrowprops=dict(arrowstyle='-|>',lw=1.2,color='#5B6368'))
    ax.text(.5,.93,'Symmetry constrains equivalence and admissible branches; mechanics selects amplitudes and transitions',ha='center',fontsize=16,weight='bold')
    ax.text(.5,.875,r'$\Pi_{h\cdot a}(\rho_hq,U)=\Pi_a(q,U)\;\Rightarrow\;R_{h\cdot a}=\rho_hR_a,\;K_{h\cdot a}=\rho_hK_a\rho_h^T$',ha='center',fontsize=12)
    box(ax,(.05,.09),.39,.25,r'RR sector: $\chi=+1$','16 designs → 6 exact orbits → 4 aperture topologies','#EDF3F8',FAMILY_COLOR['RR'])
    box(ax,(.56,.09),.39,.25,r'RL sector: $\chi=-1$','16 designs → 6 exact orbits → 3 centre-line topologies','#FBF1E8',FAMILY_COLOR['RL'])
    ax.text(.5,.035,'A global reflection flips both slit handednesses but preserves the sector invariant $\chi$.',ha='center',va='center',fontsize=8.5,color='#555D62')
    ax2=fig.add_subplot(gs[1]);ax2.axis('off')
    rows=[['A','4',r'$T$',r'$\{e\}$','one inner','three active'],['B','4',r'$G_{gl}$',r'$\{e\}$','outer–inner','four active'],
          ['C','2',r'$C_2$',r'$\{e,R_2\}$','two inner','three active'],['D','2',r'$M_2$',r'$\{e,m_h\}$','one inner','four active'],
          ['E','2',r'$C_2$',r'$\{e,R_2\}$','two inner','two adjacent'],['F','2',r'$M_2$',r'$\{e,m_h\}$','two outer','four active']]
    table=ax2.table(cellText=rows,colLabels=['orbit','size','$\delta$','architecture isotropy $H_a$','RR aperture topology','RL hinge topology'],
                    cellLoc='center',colLoc='center',loc='center',colWidths=[.08,.08,.10,.20,.24,.24])
    table.auto_set_font_size(False);table.set_fontsize(10);table.scale(1,1.75)
    for (r,c),cell in table.get_celld().items():
        cell.set_linewidth(.5);cell.set_edgecolor('#C7CDD1')
        if r==0:cell.set_facecolor('#183B56');cell.get_text().set_color('white');cell.get_text().set_weight('bold')
        else:cell.set_facecolor(ORBIT_COLOR[rows[r-1][0]]+'20')
    fig.text(.03,.965,'a',fontsize=18,weight='bold');fig.text(.03,.44,'b',fontsize=18,weight='bold')
    fig.savefig(ROOT/'Fig1_symmetry_to_observable_hierarchy.png',dpi=360,bbox_inches='tight',facecolor='white');plt.close(fig)

def matrix_panel(subfig,family,cases,mesh):
    axs=subfig.subplots(4,4,sharex=True,sharey=True,gridspec_kw={'wspace':.04,'hspace':.05})
    cmap={x['case_id']:x for x in json.loads(mesh.read_text())['cases']}
    for i,lo in enumerate(OPS):
        for j,up in enumerate(OPS):
            ax=axs[i,j];cid=f'WU_U-{up}__L-{lo}';row=cases[(cases.family==family)&(cases.case_id==cid)].iloc[0]
            orb=row.architecture_orbit;c=ORBIT_COLOR[orb];tri,bd=case_geometry(cmap[cid]);ax.set_facecolor(c+'16')
            ax.add_collection(PolyCollection(tri,facecolor='#E9EEF1',edgecolor='none'));ax.add_collection(LineCollection(bd,colors='#23282C',linewidths=.45))
            ax.axvline(0,color='#B4BABE',lw=.4,ls=(0,(2,2)))
            raw_code=row.aperture_word_reversal_normalized if family=='RR' else row.hinge_rotation_word_reversal_normalized
            code=str(int(raw_code)).zfill(4) if not isinstance(raw_code,str) or raw_code.isdigit() else raw_code.zfill(4)
            sym=r'$\alpha$' if family=='RR' else r'$\beta$'
            label=f"{orb}  {sym} {code}\n{row.Fmax_robust_N:.3f} N"
            ax.text(.035,.97,label,transform=ax.transAxes,ha='left',va='top',fontsize=6.8,weight='bold',linespacing=1.05)
            ax.set_xlim(-72,72);ax.set_ylim(-3,175);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
            for s in ax.spines.values():s.set_color(c);s.set_linewidth(.55)
    for j,o in enumerate(OPS):axs[0,j].set_title(OP_LABEL[o],fontsize=11,pad=6)
    for i,o in enumerate(OPS):axs[i,0].set_ylabel(OP_LABEL[o],rotation=0,labelpad=13,fontsize=11)
    subfig.suptitle(f'{family} chirality sector',fontsize=16,weight='bold',y=.995,color=FAMILY_COLOR[family])
    subfig.text(.54,.962,r'upper operation $g_U$',ha='center',fontsize=9,weight='bold')
    subfig.text(.012,.50,r'lower operation $g_L$',rotation=90,va='center',fontsize=9,weight='bold')

def fig2(cases):
    fig=plt.figure(figsize=(15.8,10.0));subs=fig.subfigures(1,2,wspace=.025)
    matrix_panel(subs[0],'RR',cases,ROOT/'rr_extracted'/'peak_deformed_mesh.json')
    matrix_panel(subs[1],'RL',cases,ROOT/'rl_extracted'/'peak_deformed_mesh.json')
    fig.suptitle('Peak-compression morphology of all 32 operation combinations',fontsize=20,weight='bold',y=.998)
    fig.savefig(ROOT/'Fig2_RR_RL_all32_deformation_atlas.png',dpi=360,bbox_inches='tight',facecolor='white');plt.close(fig)

def fig3(cases,curves):
    fig,axs=plt.subplots(2,6,figsize=(16,6.4),sharex=True,sharey='row')
    for i,fam in enumerate(['RR','RL']):
        for j,orb in enumerate('ABCDEF'):
            ax=axs[i,j];g=cases[(cases.family==fam)&(cases.architecture_orbit==orb)]
            ys=[];grid=np.linspace(0,48.4,180)
            for cid in g.case_id:
                d=curves[(fam,cid)];ax.plot(d.U,d.F_smooth,color=ORBIT_COLOR[orb],alpha=.30,lw=1)
                ys.append(np.interp(grid,d.U,d.F_smooth))
            ax.plot(grid,np.mean(ys,axis=0),color=ORBIT_COLOR[orb],lw=2.2)
            ax.set_title(f'{orb}  n={len(g)}',fontsize=10,weight='bold');ax.grid(axis='y',color='#D8DDDF',lw=.5)
            if j==0:ax.set_ylabel(f'{fam}\nforce (N)',weight='bold')
            if i==1:ax.set_xlabel('compression (mm)')
            for s in ('top','right'):ax.spines[s].set_visible(False)
    fig.suptitle('Force–compression covariance within the twelve architecture orbits',fontsize=17,weight='bold')
    fig.tight_layout(rect=(0,0,1,.95));fig.savefig(ROOT/'Fig3_orbit_force_covariance.png',dpi=360,facecolor='white');plt.close(fig)

def fig4(cases,mixed,assoc):
    fig,axs=plt.subplots(2,2,figsize=(13.5,9.0));ax=axs[0,0]
    x=0
    for fam in ['RR','RL']:
        for orb in 'ABCDEF':
            g=cases[(cases.family==fam)&(cases.architecture_orbit==orb)];vals=g.Fmax_robust_N.to_numpy();
            ax.scatter(np.full(len(vals),x)+np.linspace(-.08,.08,len(vals)),vals,s=35,color=ORBIT_COLOR[orb],edgecolor='white',zorder=3)
            ax.plot([x-.22,x+.22],[vals.mean(),vals.mean()],color='#222',lw=1.2);x+=1
        x+=.7
    ax.set_xticks(list(range(6))+[6.7+i for i in range(6)],list('ABCDEF')+list('ABCDEF'));ax.text(2.5,-.18,'RR',transform=ax.get_xaxis_transform(),ha='center',weight='bold');ax.text(9.2,-.18,'RL',transform=ax.get_xaxis_transform(),ha='center',weight='bold')
    ax.set_ylabel(r'robust $F_{max}$ (N)');ax.set_title('a  Force is orbit-specific',loc='left',weight='bold');ax.grid(axis='y',color='#D9DDE0',lw=.5)
    ax=axs[0,1]
    cats=list(dict.fromkeys(cases.selected_topology_for_discussion));
    for i,cat in enumerate(cats):
        g=cases[cases.selected_topology_for_discussion==cat]
        for fam,mark in [('RR','o'),('RL','s')]:
            vals=g[g.family==fam].Fmax_robust_N.to_numpy();ax.scatter(np.full(len(vals),i)+(np.linspace(-.12,.12,len(vals)) if len(vals)>1 else 0),vals,marker=mark,s=38,color=FAMILY_COLOR[fam],alpha=.85,label=fam if i==0 else None)
    cat_label={'one inner hinge':'one\ninner','staggered outer-inner pair':'staggered\nmixed','two outer hinges':'two\nouter','two inner hinges':'two\ninner','three active hinges':'three\nhinges','four active hinges':'four\nhinges','adjacent outer-inner pair':'adjacent\npair'}
    ax.set_xticks(range(len(cats)),[cat_label.get(c,c) for c in cats],rotation=0,ha='center');ax.set_ylabel(r'robust $F_{max}$ (N)');ax.set_title('b  Similar topology does not imply similar force',loc='left',weight='bold');ax.legend(frameon=False);ax.grid(axis='y',color='#D9DDE0',lw=.5)
    ax=axs[1,0]
    for _,r in mixed.iterrows():
        d=pd.read_csv(ROOT/'mixed_extracted'/f"{r.job}__loading.csv");lab=f"{r.architecture}: {'H–C' if r.boundary_case=='topHinge_bottomClamp' else 'C–H'}"
        from scipy.signal import savgol_filter
        f=d.compression_force_N.to_numpy(float);win=min(15,len(f) if len(f)%2 else len(f)-1);fs=savgol_filter(f,win,2,mode='interp') if win>=5 else f
        ax.plot(d.compression_mm,fs,lw=1.8,label=lab,color=FAMILY_COLOR[r.architecture],ls='-' if 'topHinge' in r.boundary_case else '--')
    ax.set_xlabel('compression (mm)');ax.set_ylabel('force (N)');ax.set_title(r'c  Mixed end conditions remove site-reversal symmetry',loc='left',weight='bold');ax.legend(frameon=False,ncol=2,fontsize=8);ax.grid(color='#D9DDE0',lw=.5)
    ax=axs[1,1];a=assoc.sort_values('descriptive_eta_squared_Fmax');ax.barh(range(len(a)),a.descriptive_eta_squared_Fmax,color='#315D7A');pretty={'selected topology for discussion':'selected topology','aperture topology 5deg':'aperture topology','hinge localization motif':'hinge topology','architecture isotropy':'isotropy'};labs=[pretty.get(x.replace('_',' '),x.replace('_',' ')) for x in a.predictor];ax.set_yticks(range(len(a)),labs);ax.set_xlim(0,1);ax.set_xlabel(r'descriptive $\eta^2$ for $F_{max}$');ax.set_title('d  Architecture orbit is the strongest descriptor',loc='left',weight='bold');ax.grid(axis='x',color='#D9DDE0',lw=.5)
    for a in axs.ravel():
        for s in ('top','right'):a.spines[s].set_visible(False)
    fig.tight_layout();fig.savefig(ROOT/'Fig4_topology_force_and_boundary_conditions.png',dpi=360,facecolor='white');plt.close(fig)

def main():
    cases=pd.read_csv(ROOT/'all32_case_characterization.csv');long=pd.read_csv(ROOT/'all32_force_curves_smoothed.csv')
    curves={(f,c):g.rename(columns={'U':'U','F_smooth':'F_smooth'}) for (f,c),g in long.groupby(['family','case_id'])}
    mixed=pd.read_csv(ROOT/'mixed_extracted'/'mixed_bc_summary_raw.csv');assoc=pd.read_csv(ROOT/'all32_force_association_effect_sizes.csv')
    fig1(cases);fig2(cases);fig3(cases,curves);fig4(cases,mixed,assoc)
    print('figures written')
if __name__=='__main__':main()
