"""Data-linked publication figures for a same-neck clamped RR/RL comparison."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,string
sys.dont_write_bytecode=True
from collections import Counter
import numpy as np
import pandas as pd
from scipy.linalg import null_space,eigh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection
from campaign_model import ResponseModel,Adapter,OUT,clean

F=OUT/'Figures';D=OUT/'Data';A=OUT/'Inputs/Archived'
CASES=['RR_T8_B8','RL_T8_B8'];BLUE='#227C9D';RED='#CA5549';TEAL='#36817A';GREY='#77828B'
COL=[BLUE,RED]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.titlesize':8.5,'axes.labelsize':8.5,
    'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'lines.linewidth':1.5,
    'xtick.labelsize':7,'ytick.labelsize':7,'legend.frameon':False,'pdf.fonttype':42,'svg.fonttype':'none'})

def path(c):return pd.read_csv(D/'Paths'/f'{c}__arc__fresh.csv')
def fe(c):return pd.read_csv(OUT/'Inputs/FEM'/f'{c}_F_A050_MN.csv')
def events(c):return json.loads((D/'Events'/f'{c}__arc__fresh.json').read_text())['events']
def segments(d):
    cut=(d.U.diff().abs()<1e-7)&((d.x1.diff().abs()+d.x2.diff().abs())>1e-4)
    return [z for _,z in d.groupby(cut.cumsum())]
def save(fig,name):
    for ex in ['png','pdf','svg']:fig.savefig(F/f'{name}.{ex}',dpi=400,bbox_inches='tight',facecolor='white')
    plt.close(fig);print(name,flush=True)
def title(ax,letter,txt):ax.set_title(f'({letter}) {txt}',loc='left',pad=7,fontweight='bold')
def selected(ax,d,key,col,yscale=1,lw=1.8,xkey='U'):
    for z in segments(d):ax.plot(z[xkey],z[key]*yscale,color=col,lw=lw,zorder=4)
def geometry(ax,c):
    nodes={};edges=Counter();mode=''
    for line in (OUT/'Inputs/FEM'/f'{c}.inp').read_text().splitlines():
        if line.startswith('*'):
            mode='n' if line.lower()=='*node' else 'e' if line.lower().startswith('*element,') else '';continue
        v=line.split(',')
        try:
            if mode=='n':nodes[int(v[0])]=[float(v[1]),float(v[2])]
            elif mode=='e':
                ids=[int(x) for x in v[1:] if x.strip()]
                for a,b in zip(ids,ids[1:]+ids[:1]):edges[tuple(sorted([a,b]))]+=1
        except (ValueError,IndexError):pass
    ax.add_collection(LineCollection([np.array([nodes[a],nodes[b]]) for (a,b),n in edges.items() if n==1],colors='#6C7880',linewidths=.5))
    ax.autoscale();ax.set_aspect('equal');ax.axis('off');m=ResponseModel(c)
    for i,col in enumerate(COL):
        p=(m.ref[f'R{2*i+1}']+m.ref[f'R{2*i+2}'])*m.S/2
        ax.plot(*p,'o',ms=2.8,color=col)
    for node,dy in [('B',-6),('T',6)]:
        p=m.ref[node]*m.S;ax.text(p[0]+14,p[1]+dy,'8',fontsize=6,ha='center')
    ax.text(.55,1.05,'widths (mm)',transform=ax.transAxes,fontsize=5.6,ha='center')

def prepare():
    summary={};ev=pd.read_csv(A/'all_events.csv');ev=ev[(ev.scheme=='arc')&ev['case'].isin(CASES)]
    ev.to_csv(D/'event_certificates.csv',index=False)
    for c in CASES:
        m=ResponseModel(c);ad=Adapter(m);d=path(c);b=pd.read_csv(D/f'{c}_stationary_atlas.csv')
        ss=segments(d);chosen=[]
        for rec in b.itertuples():
            same=False
            if rec.status in ['stable','marginal']:
                for z in ss:
                    if rec.U<z.U.min()-1e-7 or rec.U>z.U.max()+1e-7:continue
                    rr=z.iloc[(z.U-rec.U).abs().argmin()]
                    if rr.chart!=rec.chart:continue
                    q=np.fromstring(rec.q,sep=';');qq=np.fromstring(rr.q,sep=';')
                    if np.max(abs(q-qq))>.18:continue
                    yy=ad.solve_chart(qq,rec.chart,rec.U)[0]
                    if np.max(abs(q-yy[:m.N]))<1e-5:same=True;break
            chosen.append(same)
        b['on_selected_branch']=chosen;b.to_csv(D/f'{c}_classified_atlas.csv',index=False)
        spectra=[]
        for idx,rec in d.iterrows():
            y,ch,U=m.state(rec,True);q=y[:m.N];_,J,Hc,*_=m.geometry(q,U)
            Z=null_space(np.vstack([J,m.active(ch)]));HL=m.energy(q)[2]+np.einsum('k,kij->ij',y[m.N:m.N+2],Hc)
            _,DD,w,_=m.fields(q,npts=9);G=np.einsum('p,pki,pkj->ij',w,DD,DD)/w.sum()
            eig=eigh(Z.T@HL@Z,Z.T@G@Z,eigvals_only=True)
            spectra.append(dict(U=U,chart=ch,role=rec.sample_role,lambda1=eig[0],lambda2=eig[1],x1=rec.x1,x2=rec.x2))
        pd.DataFrame(spectra).to_csv(D/f'{c}_physical_spectrum.csv',index=False)
        root=pd.read_csv(D/f'{c}_fixedU_roots.csv');cov=pd.read_csv(OUT/'Checks'/f'{c}_search_coverage.csv')
        summary[c]=dict(fixedU_roots=len(root),root_status=root.status.value_counts().to_dict(),
            points=len(b),classified_status=b.status.value_counts().to_dict(),
            stable_unselected_points=int(((b.status=='stable')&~b.on_selected_branch).sum()),
            max_stationarity_residual=b.kkt.max(),seeds_attempted=int(cov.seeds.sum()),
            trace_count=b.label.nunique(),max_selected_KKT=d.kkt.max())
    (OUT/'Checks/atlas_summary.json').write_text(json.dumps(clean(summary),indent=2))

def branch_lines(ax,b,key,all_states=False):
    # Avoid drawing the same segment repeatedly when continuation from several
    # seeds retraces it. This is a display-only U/output occupancy rule; all
    # roots and all traces remain in the exported data.
    drawn=set()
    for label,z in b.groupby('label',sort=False):
        z=z.sort_values('k')
        for i,col in enumerate(COL,1):
            yy=f'{key}{i}'
            if yy not in z:continue
            eligible=~z.on_selected_branch
            if not all_states:eligible &= z.status.isin(['stable','unstable','marginal']) & (z.negative_count<=1)
            groups=(eligible.ne(eligible.shift())|z.status.ne(z.status.shift())|(z.U.diff().abs()>1.6)|(z[yy].diff().abs()>8)).cumsum()
            for _,zz in z.groupby(groups):
                if len(zz)<2 or not eligible.loc[zz.index[0]]:continue
                st=zz.status.iloc[0]
                tokens={(st,i,round(r.U/.16),round(getattr(r,yy)/.35)) for r in zz.itertuples()}
                if len(tokens & drawn)>.6*len(tokens):continue
                drawn.update(tokens)
                ls='-.' if st=='stable' else '--' if st in ['unstable','marginal'] else ':'
                color=col if st in ['stable','unstable','marginal'] else '#ACB1B5'
                ax.plot(zz.U,zz[yy],ls,color=color,lw=.95,alpha=.75 if st=='stable' else .48,zorder=1)

def energy_panel(ax,name,letter):
    p=pd.read_csv(D/'exact_event_conditional_profiles.csv');p=p[p.event==name]
    e=pd.read_csv(D/'exact_event_endpoints.csv');e=e[e.event==name].set_index('side');s=e.loc['before'];l=e.loc['after']
    i=1 if name in ['E1','E2'] else 2;scale=1e6 if name in ['E1','E2'] else 1e4
    # Each sweep is retained rather than claiming a globally minimal path.
    for direction,z in p.groupby('direction'):
        z=z.sort_values('angle').drop_duplicates('angle')
        ax.plot(z[f'x{i}'],(z.energy-s.energy)*scale,color=TEAL,lw=1.3,ls='-' if direction==1 else ':')
    ax.plot(s[f'x{i}'],0,'o',ms=4.8,mfc='white',mec='black',zorder=6)
    ax.plot(l[f'x{i}'],(l.energy-s.energy)*scale,'o',ms=4.8,color='black',zorder=6)
    ax.annotate('',xy=(l[f'x{i}'],(l.energy-s.energy)*scale),xytext=(s[f'x{i}'],0),
        arrowprops=dict(arrowstyle='->',lw=.75,color=GREY,connectionstyle='arc3,rad=.13',linestyle='--'))
    ax.axhline(0,color='#C7CCCF',lw=.6)
    power=6 if scale==1e6 else 4
    ax.set(xlabel=f'Mouth displacement $x_{i}$ (mm)',ylabel=rf'$10^{power}(\hat E-\hat E^-)$')
    title(ax,letter,f'RL {name}   $U={s.U:.5f}$ mm')
    ax.text(.03,.91 if name=='E3' else .06,rf'$\Delta\hat E={s.energy-l.energy:.3g}$',transform=ax.transAxes,fontsize=7)
    return s,l

def main_figure():
    fig,axs=plt.subplots(3,2,figsize=(7.2,8.5),gridspec_kw={'height_ratios':[1.35,.9,1.]})
    fig.subplots_adjust(left=.1,right=.985,bottom=.075,top=.88,hspace=.47,wspace=.32)
    for j,c in enumerate(CASES):
        d=path(c);f=fe(c);b=pd.read_csv(D/f'{c}_classified_atlas.csv')
        ax=axs[0,j];branch_lines(ax,b,'x')
        for i,col in enumerate(COL,1):
            ax.plot(f.U.iloc[::4],f[f'x{i}'].iloc[::4],'o',mfc='none',mec=col,ms=1.65,mew=.45,alpha=.5,zorder=2)
            selected(ax,d,f'x{i}',col)
        ax.axhline(0,color='#C7CCCF',lw=.6);ax.set(xlim=(0,24.2),ylim=(-37,36),xlabel='$U$ (mm)',ylabel='$x_i$ (mm)')
        title(ax,'ab'[j],c[:2]+'   clamped–clamped')
        ins=ax.inset_axes([.025,.65,.22,.31]);geometry(ins,c)
        ax.text(.99,.02,'Stable and index-one branches',transform=ax.transAxes,ha='right',fontsize=6,color=GREY)
        ax=axs[1,j]
        for i,col in enumerate(COL,1):
            ax.plot(f.U.iloc[::5],f[f'A{i}'].iloc[::5],'o',mfc='none',mec=col,ms=1.6,mew=.45,alpha=.5)
            selected(ax,d,f'A{i}',col)
        ax.set(xlim=(0,24.2),ylim=(-.08,1.9),xlabel='$U$ (mm)',ylabel='Aperture $A_i$');ax.axhline(0,color='#C7CCCF',lw=.6)
        title(ax,'cd'[j],c[:2]+'   opening programme')
        if j==0:ax.text(.45,.15,'Upper slit remains in contact',transform=ax.transAxes,fontsize=6.6,color=RED)
    for name,key,xoff in [('E1','release_1',-18),('E2','lambda',16),('E3','release_2',18)]:
        e=next(e for e in events(CASES[1]) if e['event']==key);U=e['U_event_mm'];i=2 if name=='E3' else 1
        ax=axs[0,1];y0=e['before'][f'x{i}'];y1=e['after'][f'x{i}']
        ax.annotate('',xy=(U,y1),xytext=(U,y0),arrowprops=dict(arrowstyle='->',color='black',lw=.9))
        if name!='E2':
            ax.annotate('E1 / E2' if name=='E1' else name,xy=(U,y0),xytext=(10,-36) if name=='E1' else (28,-6),textcoords='offset points',fontsize=7,
                arrowprops=dict(arrowstyle='-',lw=.5,color=GREY),ha='center')
        axs[1,1].axvline(U,color=GREY,ls=':',lw=.6)
    energy_panel(axs[2,0],'E2','e');energy_panel(axs[2,1],'E3','f')
    handles=[Line2D([],[],color=BLUE,label='Lower mouth 1'),Line2D([],[],color=RED,label='Upper mouth 2'),
        Line2D([],[],color='black',lw=1.8,label='Selected equilibrium'),Line2D([],[],color='black',ls='-.',lw=.85,label='Other stable equilibrium'),
        Line2D([],[],color='black',ls='--',lw=.85,label='Unstable equilibrium'),Line2D([],[],color='black',marker='o',mfc='none',ls='',ms=3,label='Abaqus dynamic history')]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.53,.99),ncol=2,fontsize=7.1,columnspacing=1.9)
    save(fig,'Fig2_CC_RR_RL_bifurcation_and_energy')

def full_atlas():
    fig,axs=plt.subplots(4,2,figsize=(7.2,9.4),sharex=True,sharey=True)
    fig.subplots_adjust(left=.1,right=.98,bottom=.065,top=.90,wspace=.22,hspace=.36)
    for j,c in enumerate(CASES):
        b=pd.read_csv(D/f'{c}_classified_atlas.csv');d=path(c)
        for r,ch in enumerate(['CC','OC','CO','OO']):
            ax=axs[r,j];branch_lines(ax,b[b.chart==ch],'x',True)
            for i,col in enumerate(COL,1):
                for z in segments(d):
                    zz=z[z.chart==ch]
                    ax.plot(zz.U,zz[f'x{i}'],color=col,lw=1.8)
            ax.set(xlim=(0,24.2),ylim=(-44,44));ax.axhline(0,color='#D3D6D8',lw=.5)
            title(ax,string.ascii_lowercase[2*r+j],f'{c[:2]}   {ch}')
            if j==0:ax.set_ylabel('$x_i$ (mm)')
            if r==3:ax.set_xlabel('$U$ (mm)')
    fig.legend(handles=[Line2D([],[],color=BLUE,label='Lower 1'),Line2D([],[],color=RED,label='Upper 2'),
        Line2D([],[],color='black',lw=1.8,label='Selected'),Line2D([],[],color='black',ls='-.',label='Other stable'),
        Line2D([],[],color='black',ls='--',label='Unstable'),Line2D([],[],color='#AAA',ls=':',label='Contact inadmissible')],
        loc='upper center',bbox_to_anchor=(.52,.99),ncol=3,fontsize=7)
    fig.text(.51,.93,'C: contact constraint active     O: contact constraint released; gaps still require checking',ha='center',fontsize=7)
    save(fig,'FigS_CC1_four_contact_charts')

def verification():
    fig,axs=plt.subplots(3,2,figsize=(7.2,8.3));fig.subplots_adjust(left=.11,right=.98,bottom=.07,top=.92,hspace=.44,wspace=.35)
    cert=pd.read_csv(D/'event_certificates.csv');mu=2*.130872;bulk=2/.153846;Em=9*bulk*mu/(3*bulk+mu)
    for j,c in enumerate(CASES):
        m=ResponseModel(c);d=path(c);f=fe(c);scale=Em/m.emod
        for r,key,fkey,lab in [(0,'reaction_model','F','$F/t_z$ (N mm$^{-1}$)'),(1,'energy','ALLSE','$E/t_z$ (N)')]:
            ax=axs[r,j];ax.plot(f.U,f[fkey],color=GREY,lw=.7,alpha=.65,label='Abaqus dynamic')
            selected(ax,d,key,'black',scale);ax.set(xlim=(0,24.2),xlabel='$U$ (mm)',ylabel=lab)
            title(ax,string.ascii_lowercase[2*r+j],c[:2]+('   compression reaction' if r==0 else '   stored energy'))
        s=pd.read_csv(D/f'{c}_physical_spectrum.csv');ax=axs[2,j]
        for k,col in [(1,BLUE),(2,TEAL)]:
            for _,z in s.groupby(((s.U.diff().abs()<1e-7)|s.chart.ne(s.chart.shift())).cumsum()):
                ax.plot(z.U,z[f'lambda{k}']*1e5,color=col,lw=1.25,label=f'λ{k}')
        e=cert[(cert['case']==c)&cert.certified_finite_transition]
        for rec in e.itertuples():ax.plot(rec.U_mm,rec.released_eigen*1e5,'x',color=RED,ms=4.5,mew=1.1)
        ax.axhline(0,color=GREY,lw=.6);ax.set_yscale('symlog',linthresh=.02)
        ax.set(xlim=(0,24.2),xlabel='$U$ (mm)',ylabel='$10^5\lambda^{phys}$ (mm$^{-2}$)')
        title(ax,'ef'[j],c[:2]+'   constrained stiffness')
    fig.legend(handles=[Line2D([],[],color='black',label='Analytical'),Line2D([],[],color=GREY,label='Abaqus dynamic'),
        Line2D([],[],color=BLUE,label='λ1'),Line2D([],[],color=TEAL,label='λ2'),Line2D([],[],color=RED,marker='x',ls='',label='Released direction')],loc='upper center',bbox_to_anchor=(.54,.99),ncol=5,fontsize=7)
    save(fig,'FigS_CC2_force_energy_and_stability')

def events_figure():
    fig,axs=plt.subplots(2,3,figsize=(8.5,6.1));fig.subplots_adjust(left=.08,right=.985,bottom=.1,top=.90,wspace=.39,hspace=.47)
    ends=pd.read_csv(D/'exact_event_endpoints.csv');m=ResponseModel('RL_T8_B8')
    for j,name in enumerate(['E1','E2','E3']):
        z=ends[ends.event==name];ax=axs[0,j]
        for rec in z.itertuples():
            q=np.fromstring(rec.q,sep=';');p,_,_,regs=m.fields(q,npts=35,plot=True)
            for ie in range(12):
                pp=p[np.array([r['element']==ie for r in regs])]
                ax.plot(pp[:,0],pp[:,1],ls='--' if rec.side=='before' else '-',color=GREY if rec.side=='before' else TEAL,lw=1.2)
            nod=m.geometry(q,rec.U)[3]
            for i,col in enumerate(COL):
                xy=(nod[f'R{2*i+1}']+nod[f'R{2*i+2}'])*m.S/2;ax.plot(*xy,'o',color=col,ms=3,mfc='white' if rec.side=='before' else col)
        ax.set_aspect('equal');ax.set(xlabel='$x$ (mm)',ylabel='$y$ (mm)');title(ax,'abc'[j],name+'   source and landing')
        energy_panel(axs[1,j],name,'def'[j])
    fig.legend(handles=[Line2D([],[],color=GREY,ls='--',label='Source configuration'),Line2D([],[],color=TEAL,label='Candidate landing')],loc='upper center',bbox_to_anchor=(.52,.99),ncol=2,fontsize=8)
    save(fig,'FigS_CC3_event_geometry_and_energy')

def interaction_fig():
    fig,axs=plt.subplots(2,2,figsize=(7.2,5.8));fig.subplots_adjust(left=.11,right=.97,bottom=.1,top=.90,hspace=.46,wspace=.35)
    for j,c in enumerate(CASES):
        d=pd.read_csv(A/f'{c}__arc__interaction.csv');d=d[d.regular & d.sample_role.eq('regular')].copy()
        cuts=np.array([e['U_event_mm'] for e in events(c)])
        d['event_interval']=np.searchsorted(cuts,d.U_mm)
        for _,z in d.groupby('event_interval'):
            axs[0,j].plot(z.U_mm,z.K12*1e4,color=TEAL)
            axs[0,j].plot(z.U_mm,z.K12_material*1e4,'--',color=BLUE,lw=1)
            axs[0,j].plot(z.U_mm,z.K12_geometric*1e4,':',color=RED,lw=1)
        axs[0,j].axhline(d.K12_direct.iloc[0]*1e4,color=GREY,ls='-.',lw=.85)
        axs[0,j].set(xlabel='$U$ (mm)',ylabel='$10^4 K_{12}^{rel}$',xlim=(0,24.2));title(axs[0,j],'ab'[j],c[:2]+'   relaxed interaction')
        # Upper contact resistance is meaningful only on the closed upper chart.
        dd=d[d.chart.str[1]=='C']
        for _,z in dd.groupby('event_interval'):
            axs[1,j].plot(z.U_mm,z.r2*1e4,color=RED,label='$p_2$')
        axs[1,j].axhline(0,color=GREY,lw=.6);axs[1,j].set(xlabel='$U$ (mm)',ylabel='$10^4 p_2$',xlim=(0,24.2));title(axs[1,j],'cd'[j],c[:2]+'   upper opening resistance')
    fig.legend(handles=[Line2D([],[],color=TEAL,label='Relaxed total'),Line2D([],[],color=BLUE,ls='--',label='Energy Hessian part'),Line2D([],[],color=RED,ls=':',label='Constraint curvature part'),Line2D([],[],color=GREY,ls='-.',label='Direct k12')],loc='upper center',bbox_to_anchor=(.53,.99),ncol=2,fontsize=7)
    save(fig,'FigS_CC4_relaxed_interaction')

if __name__=='__main__':
    if '--plot-only' not in sys.argv:prepare()
    main_figure();full_atlas();verification();events_figure();interaction_fig()
