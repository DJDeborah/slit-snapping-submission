from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri

ROOT=Path(__file__).resolve().parents[1]
allrows=json.loads((ROOT/'Data/full_field_characterization.json').read_text())['records']
rows=[r for r in allrows if r['cohort']=='main']
labels=['2 / first','2 / second','3 / first','4 / first','4 / second']
colors=['#315e83','#e18b39','#338779','#995c82']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':12,
    'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})


def save(fig,key):
    for ext in ['png','pdf','svg']:
        fig.savefig(ROOT/'Figures'/f'{key}.{ext}',dpi=240,bbox_inches='tight')
    plt.close(fig)


fig=plt.figure(figsize=(12,8.7),layout='constrained')
grid=fig.add_gridspec(2,1,height_ratios=[1.12,1])
top=grid[0].subgridspec(1,5)
for i,r in enumerate(rows):
    ax=fig.add_subplot(top[0,i]);z=np.load(ROOT/'Data'/f'{r["channel"]}_fields.npz')
    X=z['X'];C=z['C'];d=z['full'];mouth=z['mouth'];tri=mtri.Triangulation(X[:,0]/r['W'],X[:,1]/r['H'],C)
    f=d[:,0]/max(abs(d[:,0]));im=ax.tripcolor(tri,f,cmap='RdBu_r',vmin=-1,vmax=1,shading='gouraud',rasterized=True)
    counts={}
    for cc in C:
        for a,b in zip(cc,np.roll(cc,-1)):
            edge=tuple(sorted([int(a),int(b)]));counts[edge]=counts.get(edge,0)+1
    from matplotlib.collections import LineCollection
    boundary=[X[list(edge)]/[r['W'],r['H']] for edge,count in counts.items() if count==1]
    ax.add_collection(LineCollection(boundary,colors='#34424d',linewidths=.35))
    for k,pair in enumerate(mouth):
        yy=X[pair,1].mean()/r['H'];ax.axhline(yy,color='#8b969f',lw=.5,ls=':',alpha=.55)
    ax.set(title=f'{chr(97+i)}  {labels[i]}\n{r["geometry"]}, H/W={r["H"]/r["W"]:g}',xlabel='Reference x/W',ylim=(0,1),ylabel='Reference y/H' if i==0 else '')
    ax.set_xlim(X[:,0].min()/r['W']-.12,X[:,0].max()/r['W']+.12)
    ax.tick_params(labelsize=9)
fig.colorbar(im,ax=fig.axes,location='right',shrink=.78,pad=.012,label=r'Incremental $d_x/\max|d_x|$')
bottom=grid[1].subgridspec(1,3)
x=np.arange(5)
ax=fig.add_subplot(bottom[0,0])
ax.bar(x-.18,[r['modes']['relaxed']['effective_openings'] for r in rows],.36,color='#98a9b6',label='Condensed direction')
ax.bar(x+.18,[r['modes']['full']['effective_openings'] for r in rows],.36,color=colors[0],label='Full-field mode')
ax.set(title='f  Opening participation',ylabel=r'$N_{\mathrm{eff}}$',xticks=x,xticklabels=labels,ylim=(0,2.8))
ax.tick_params(axis='x',labelrotation=30,labelsize=9);ax.legend(frameon=False,fontsize=9)
ax=fig.add_subplot(bottom[0,1])
ax.plot(x,[r['modes']['full']['area_participation'] for r in rows],'o',color=colors[0],label=r'Displacement $P_d$')
ax.plot(x,[r['modes']['full']['strain_participation'] for r in rows],'s',color=colors[1],label=r'Incremental strain $P_E$')
ax.set(title='g  Spatial participation',ylabel='Material-volume participation',yscale='log',ylim=(.003,1),xticks=x,xticklabels=labels)
ax.tick_params(axis='x',labelrotation=30,labelsize=9);ax.legend(frameon=False,fontsize=9)
ax=fig.add_subplot(bottom[0,2])
for k,offset,co in [('1',-.24,colors[0]),('2',0,colors[1]),('4',.24,colors[2])]:
    ax.bar(x+offset,[r['modes']['full']['smooth_bending_projection'][k] for r in rows],.23,color=co,label=f'{k} basis functions')
ax.set(title='h  Smooth bending projection',ylabel=r'$\eta_k$ of full-field displacement norm',ylim=(0,1.2),xticks=x,xticklabels=labels)
ax.tick_params(axis='x',labelrotation=30,labelsize=9);ax.legend(frameon=False,fontsize=9,loc='upper left')
save(fig,'G1')

fig,axs=plt.subplots(2,3,figsize=(12,8),layout='constrained')
ax=axs[0,0]
ax.bar(x-.18,[r['fixed_opening_lambda']*r['H']**2/.261744 for r in rows],.36,color=colors[0],label='Opening coordinates fixed')
ax.bar(x+.18,[r['full_negative_lambda']*r['H']**2/.261744 for r in rows],.36,color=colors[1],label='All free coordinates')
ax.axhline(0,lw=.7,color='black');ax.set(title='a  Conditional versus full stability',ylabel=r'$\lambda H^2/\mu$',xticks=x,xticklabels=labels)
ax.tick_params(axis='x',labelrotation=30,labelsize=9);ax.legend(frameon=False,fontsize=8)
ax=axs[0,1]
for off,vals,col,lab in [(-.27,[1]*5,colors[0],'Elastic'),(-.09,[r['modes']['full']['prestress_over_elastic'] for r in rows],colors[1],'Prestress'),(.09,[r['modes']['full']['contact_over_elastic'] for r in rows],colors[2],'Contact'),(.27,[r['modes']['full']['total_over_elastic'] for r in rows],colors[3],'Total')]:
    ax.bar(x+off,vals,.17,color=col,label=lab)
ax.axhline(0,color='black',lw=.7);ax.set(title='b  Curvature on the same full mode',ylabel='Directional curvature / elastic term',xticks=x,xticklabels=labels,ylim=(-2.6,1.6))
ax.tick_params(axis='x',labelrotation=30,labelsize=9);ax.legend(frameon=False,fontsize=8,ncol=2)
ax=axs[0,2]
for i,r in enumerate(rows):
    ax.scatter(r['modes']['full']['effective_openings'],r['modes']['full']['smooth_bending_projection']['1'],s=65,color=colors[0])
    offset=(5,6) if i not in [3,4] else ((-63,8) if i==3 else (5,-16))
    ax.annotate(labels[i],(r['modes']['full']['effective_openings'],r['modes']['full']['smooth_bending_projection']['1']),xytext=offset,textcoords='offset points',fontsize=9)
ax.set(title='c  Collectivity and shape are distinct',xlabel=r'Opening participation $N_{\mathrm{eff}}$',ylabel=r'First bending projection $\eta_1$',xlim=(.85,2.35),ylim=(.1,1.02))
ctrl=[r for r in allrows if r['cohort']=='robustness']
meshes=sorted([r for r in ctrl if r['penalty']==40],key=lambda r:r['mesh_h'])
penalties=sorted([r for r in ctrl if r['mesh_h']==1.25],key=lambda r:r['penalty'])
ax=axs[1,0]
for field,key,lab,col in [('smooth_bending_projection','1',r'$\eta_1$',colors[0]),('area_participation',None,r'$P_d$',colors[1]),('strain_participation',None,r'$P_E$',colors[2])]:
    vals=[r['modes']['full'][field][key] if key else r['modes']['full'][field] for r in meshes]
    ax.plot([r['mesh_h'] for r in meshes],vals,'o-',color=col,label=lab)
ax.set(title='d  Four-slit first saddle across meshes',xlabel='Mesh parameter h (mm)',ylabel='Participation or projection',yscale='log',ylim=(.003,1));ax.legend(frameon=False,fontsize=9,ncol=3)
ax=axs[1,1]
ax.plot([r['mesh_h'] for r in meshes],[r['modes']['full']['prestress_over_elastic'] for r in meshes],'o-',color=colors[1])
ax.axhline(-1,color='#666666',ls='--',lw=.8)
ax.set(title='e  Destabilizing prestress persists',xlabel='Mesh parameter h (mm)',ylabel='Prestress / positive elastic curvature',ylim=(-2.3,-.8))
ax=axs[1,2]
for key,lab,col in [('1',r'$\eta_1$',colors[0]),('2',r'$\eta_2$',colors[1]),('4',r'$\eta_4$',colors[2])]:
    ax.plot([r['penalty'] for r in penalties],[r['modes']['full']['smooth_bending_projection'][key] for r in penalties],'o-',color=col,label=lab)
ax.set(title='f  Penalty control at h = 1.25 mm',xlabel=r'Contact penalty (N/mm$^3$)',ylabel='Smooth bending projection',ylim=(.65,1));ax.legend(frameon=False,fontsize=9,ncol=3)
save(fig,'G2')
print('Saved two focused figures in PNG PDF and SVG')
