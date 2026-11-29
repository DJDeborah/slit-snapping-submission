from pathlib import Path
import json,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.collections import PolyCollection,LineCollection
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'Geometry_Barrier_Revision_20261012'
OUT=ROOT/'Figures';OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.titlesize':12,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'savefig.bbox':'tight'})
COL=['#28689b','#df7b32','#2b9478','#945194']
def save(fig,name):
 for ext in ['png','pdf','svg']:fig.savefig(OUT/f'{name}.{ext}',dpi=230)
 plt.close(fig)

def landscape():
 data=json.loads((ROOT/'Landscape/landscape.json').read_text());p=data['parameters'];rows=data['rows'];x=np.array([r['strain']*100 for r in rows]);q=np.array([r['q'] for r in rows[0]['samples']]);a=(q+p['gaps'][1])/p['W']
 Z=np.array([[(r['energy']-row['reference']['states'][0]['energy'])*1000 if r['accepted'] else np.nan for r in row['samples']] for row in rows]).T
 fig,axs=plt.subplots(1,2,figsize=(11.4,5.2),layout='constrained')
 for k,ax in enumerate(axs):
  mask=np.ones(len(a),bool) if k==0 else a<.115
  z=Z[mask];norm=TwoSlopeNorm(vmin=float(np.nanmin(z)),vcenter=0,vmax=float(np.nanmax(z)))
  im=ax.pcolormesh(x,a[mask],z,cmap='RdBu_r',norm=norm,shading='nearest',rasterized=True)
  for j,label in enumerate('ASB'):
   yy=np.array([(r['reference']['states'][j]['q']+p['gaps'][1])/p['W'] for r in rows]);ax.plot(x,yy,marker=['o','^','s'][j],ls=['-','--','-'][j],color=['#121212','#5d277c','#006d5b'][j],label=label,lw=1.4,ms=4)
  ax.set(xlabel='Compression U/H (%)',ylabel='S2 vertical mouth separation / W',title=['a   Relaxed energy over the opening channel','b   Enlargement of the escape barrier'][k],xlim=(x.min(),x.max()),ylim=(a[mask].min(),a[mask].max()))
  cb=fig.colorbar(im,ax=ax,label='Energy relative to A at each U (μJ)',shrink=.8)
  if k==0:
   cb.set_ticks([float(np.nanmin(z)),-8,-4,0,float(np.nanmax(z))]);cb.ax.set_yticklabels([f'{np.nanmin(z):.1f}','−8','−4','0',f'{np.nanmax(z):.1f}'])
 axs[0].legend(ncol=3,loc='upper left',framealpha=.9)
 save(fig,'F1_Loading_Energy_Map')

def bridge():
 d=json.loads((ROOT/'loading_analysis.json').read_text())['N3_event1_S2'];x=np.array(d['U_mm'])/d['parameters']['H']*100;B=np.array(d['barrier_Nmm'])*1e6
 fig,axs=plt.subplots(1,3,figsize=(10.5,4.2),layout='constrained')
 axs[0].plot(x,B,'o',ms=4,color=COL[1],label='Direct energy');axs[0].plot(x,np.array(d['integrated_barrier_Nmm'])*1e6,'-',color='#24333d',label='Reaction integral');axs[0].set(ylabel='Barrier (nJ)',title='a   Work conjugacy');axs[0].legend(fontsize=11)
 axs[1].plot(x,np.array(d['force_difference_N'])*1000,'o-',color=COL[0],ms=4,label=r'$F_S-F_A$');axs[1].plot(x,np.array(d['finite_difference_N'])*1000,'x',color=COL[1],label='Barrier derivative');axs[1].set(ylabel='Barrier slope (mN)',title='b   Reaction difference');axs[1].legend(fontsize=11)
 fit=d['fold_diagnostic'][1];xp=np.linspace(x.min(),fit['critical_strain']*100,100);yp=np.maximum(fit['slope']*xp/100*d['parameters']['H']+fit['intercept'],0)*1e4
 axs[2].plot(x,B**(2/3),'o',color=COL[1],ms=4,label='Computed');axs[2].plot(xp,yp,'--',color='#24333d',label='Fold fit (last 6)');axs[2].plot([fit['critical_strain']*100],[0],'x',color='#24333d',ms=7);axs[2].set(ylabel=r'Barrier$^{2/3}$ (nJ$^{2/3}$)',title='c   Fold scaling diagnostic');axs[2].legend(fontsize=11)
 for ax in axs:ax.set_xlabel('Compression U/H (%)')
 save(fig,'F2_Reaction_Barrier_Derivation')

def mechanism():
 allr=json.loads((ROOT/'coupling_analysis.json').read_text())['channels'];chosen=[next(r for r in allr if r['channel']==name) for name in ['N3_event1_S2','N4_event1_S3']]
 fig,axs=plt.subplots(2,2,figsize=(10,8.5),layout='constrained',gridspec_kw={'height_ratios':[1.3,1]})
 for k,item in enumerate(chosen):
  st=item['states'];K=np.array(st[1]['effective'])*1000;n=len(K);v=max(abs(K.ravel()));im=axs[0,k].imshow(K,cmap='RdBu_r',vmin=-v,vmax=v)
  for i in range(n):
   for j in range(n):axs[0,k].text(j,i,f'{K[i,j]:.3g}',ha='center',va='center',fontsize=10.5,color='white' if abs(K[i,j])>.6*v else 'black')
  axs[0,k].set(xticks=range(n),yticks=range(n),xticklabels=[f'S{i+1}' for i in range(n)],yticklabels=[f'S{i+1}' for i in range(n)],title=f'{"ab"[k]}   N={n} at saddle S');fig.colorbar(im,ax=axs[0,k],label='Relaxed stiffness (mN/mm)',shrink=.8,orientation='horizontal',pad=.06)
  w=np.array([r['participation'] for r in st]);base=np.zeros(3)
  for i in range(n):axs[1,k].bar(range(3),w[:,i],bottom=base,color=COL[i],label=f'S{i+1}');base+=w[:,i]
  axs[1,k].set(xticks=range(3),xticklabels=list('ASB'),ylim=(0,1.02),ylabel='Squared coordinate\namplitude fraction',title=f'{"cd"[k]}   Softest reduced curvature direction');axs[1,k].legend(ncol=n,loc='upper center',bbox_to_anchor=(.5,-.09),frameon=False)
 save(fig,'F3_Relaxed_Coupling')

def boundary(X,C):
 from collections import Counter
 c=Counter(tuple(sorted((int(a),int(b)))) for cc in C for a,b in zip(cc,np.roll(cc,-1)))
 return np.array([X[list(k)] for k,v in c.items() if v==1])

def spatial():
 sys.path.insert(0,str(OLD));import source_geometry as sg
 sg.ROOT=ROOT/'Model';fig,axs=plt.subplots(1,4,figsize=(10.5,5.6),layout='constrained');records=[]
 for kk,name in enumerate(['N3_event1_S2','N4_event1_S3']):
  folder=OLD/'Channels'/name;reg=json.loads((folder/'registration.json').read_text());m=sg.SourceModel(reg['parameters']);us=[np.load(folder/f'root_{i}.npz')['U'].ravel() for i in [1,2,3]];ee=[m.material.evaluate(u,False)['element_energy'] for u in us]
  area=np.abs(np.cross(m.X[m.C[:,1]]-m.X[m.C[:,0]],m.X[m.C[:,2]]-m.X[m.C[:,0]]))/2
  fields=[(ee[1]-ee[0])/(area*m.p['depth']),(ee[2]-ee[0])/(area*m.p['depth'])]
  for j,v in enumerate(fields):records.append((axs[2*kk+j],m.X,m.C,v,f'{"abcd"[2*kk+j]}   N={reg["n"]}  '+['S − A','B − A'][j]))
 lim=np.quantile(np.abs(np.concatenate([r[3] for r in records])),.985)
 for ax,X,C,v,title in records:
  pc=PolyCollection(X[C],array=v,cmap='RdBu_r',clim=(-lim,lim),edgecolor='none',rasterized=True);ax.add_collection(pc);ax.add_collection(LineCollection(boundary(X,C),colors='#34434c',linewidths=.45));ax.autoscale();ax.set(aspect='equal',title=title,xlabel='Reference x (mm)',ylabel='Reference y (mm)',xticks=[0])
 fig.colorbar(pc,ax=axs,label='Change in material energy density (N/mm²)',shrink=.65,extend='both')
 save(fig,'F4_Activation_Release_Map')

if __name__=='__main__':landscape();bridge();mechanism();spatial();print('Four figure sets saved')
