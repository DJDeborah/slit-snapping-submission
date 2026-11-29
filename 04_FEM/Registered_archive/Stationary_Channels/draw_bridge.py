from draw_channels import *
from matplotlib.colors import TwoSlopeNorm

def bridge():
 folder=ROOT/'Channels/N3_event1_S2';reg=json.loads((folder/'registration.json').read_text());p=reg['parameters'];tt=triplet(folder);rr=json.loads((ROOT/'Loading/N3/curve.json').read_text());e=np.array([r['strain'] for r in rr])*100;f=np.array([r['force'] for r in rr]);a=np.array([r['normal_gaps'][1] for r in rr])/p['W']
 fig,axs=plt.subplots(1,3,figsize=(12,4.1));axs[0].plot(e,a,color=COL[1],label='Loading path');axs[1].plot(e,f,color='#344e5a',label='Loading path')
 for label,(i,r),marker in zip('ASB',tt,['o','^','s']):
  for ax,y in zip(axs[:2],[r['normal_gaps'][1]/p['W'],r['force']]):
   ax.scatter(100*reg['strain'],y,marker=marker,s=50,color='#973e74',zorder=5);ax.annotate(label,(100*reg['strain'],y),xytext=(-22 if label=='A' else 8,8 if label=='S' else 3),textcoords='offset points')
 for ax in axs[:2]:ax.axvline(100*reg['strain'],ls='--',color='.6');ax.set(xlim=(2.6,3.6),xlabel='Compression U/H (%)')
 axs[0].set(ylabel='S2 normal aperture / W',title='a   A/S/B share the same compression',ylim=(-.035,.68));axs[1].set(ylabel='Top RF2 magnitude (N)',title='b   Each state has its own reaction',ylim=(-.003,.085))
 pts=json.loads((folder/'barrier_continuation.json').read_text())['points']
 axs[2].plot([100*r['strain'] for r in pts],[r['barrier_Nmm']*1e6 for r in pts],'-o',color=COL[1],ms=3);axs[2].set(xlabel='Compression U/H (%)',ylabel='Certified local barrier (nJ)',title='c   The barrier changes during loading');axs[2].set_ylim(bottom=0)
 fig.tight_layout(w_pad=2.5);save(fig,'R5_State_Observable_Bridge')

def evolution():
 fig,axs=plt.subplots(1,3,figsize=(11.5,4))
 for ax,name in zip(axs,['N2_event1_S1','N3_event1_S2','N4_event1_S3']):
  folder=ROOT/'Channels'/name
  if not (folder/'barrier_continuation.json').exists():continue
  d=json.loads((folder/'barrier_continuation.json').read_text());pts=d['points'];ax.plot([100*r['strain'] for r in pts],[r['barrier_Nmm']*1e6 for r in pts],'-o',color='#344e5a',ms=3);ax.set(xlabel='Compression U/H (%)',ylabel='Local barrier (nJ)',title=name.replace('_',' '),ylim=(0,None))
 fig.suptitle('Certified coexistence branches; no extrapolated zero-barrier points',y=1.02);fig.tight_layout();save(fig,'R6_Barrier_Evolution')

def energy():
 folders=[ROOT/'Channels'/n for n in ['N2_event1_S1','N2_event2_S2','N3_event1_S2','N4_event1_S3','N4_event2_S2']];fields=[];fig,axs=plt.subplots(1,5,figsize=(11,6))
 for folder in folders:
  reg=json.loads((folder/'registration.json').read_text());m=SourceModel(reg['parameters']);tt=triplet(folder);A=np.load(folder/f'root_{tt[0][0]+1}.npz')['U'];B=np.load(folder/f'root_{tt[2][0]+1}.npz')['U'];ea=m.material.evaluate(A)['element_energy'];eb=m.material.evaluate(B)['element_energy'];area=abs(np.cross(m.X[m.C[:,1]]-m.X[m.C[:,0]],m.X[m.C[:,2]]-m.X[m.C[:,0]]))/2*reg['parameters']['depth'];density=(eb-ea)/area;fields.append((m,density,reg))
 limit=float(np.quantile(abs(np.concatenate([d for m,d,r in fields])),.985));norm=TwoSlopeNorm(vcenter=0,vmin=-limit,vmax=limit)
 for ax,(m,d,r) in zip(axs,fields):
  coll=PolyCollection(m.X[m.C],array=d,cmap='RdBu_r',norm=norm,edgecolor='none',rasterized=True);ax.add_collection(coll);ax.add_collection(LineCollection(boundary(m.X,m.C),colors='.5',linewidths=.4));ax.autoscale();ax.set_aspect('equal');ax.set_xticks([]);ax.set_title(f'N={r["n"]}\nTransition {r["event_number"]}',fontsize=11)
 fig.subplots_adjust(right=.88,wspace=.9);cax=fig.add_axes([.91,.16,.016,.65]);fig.colorbar(coll,cax=cax,extend='both',label='Material Δψ = ψ(B) − ψ(A) (MPa)');fig.suptitle('Spatial energy redistribution at fixed compression',y=.99);save(fig,'R7_Spatial_Energy')

if __name__=='__main__':bridge();evolution();energy()
