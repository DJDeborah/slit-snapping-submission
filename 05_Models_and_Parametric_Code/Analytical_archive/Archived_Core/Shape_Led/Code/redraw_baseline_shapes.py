"""Native cross sections and coupled responses from frozen recorded data only."""
from pathlib import Path
import os,sys,json,hashlib,importlib.util
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
R=Path(__file__).resolve().parents[1]
OLD=R.parent/'Advanced_Science_Manuscript_2026-10-06'
sys.path.insert(0,str(OLD/'Code'))
spec=importlib.util.spec_from_file_location('old_draw',OLD/'Code/redraw_early_compact.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
P=Path('H:/OneDriveTemp/D2/Research/slide6/2026-9-1/low_damping_rr_rl_20260906/extracted')
for f in ['Figures','Data','Video']: (R/f).mkdir(exist_ok=True,parents=True)
sources=[];allframes={};geoms={};marks={};selected={}
for c in ['RR','RL']:
 stem=f'{c}_T8_B8_F_A050_MN'
 ps=P/(stem+'_shapes.json');pm=P/(stem+'.json')
 frames=json.loads(ps.read_text());meta=json.loads(pm.read_text());g=meta['geometry']
 idx={int(n):i for i,n in enumerate(g['labels'])}
 edges=np.array([[idx[a],idx[b]] for a,b in g['boundary']])
 X=np.array(g['X']);allframes[c]=frames;geoms[c]=(X,edges)
 # Physical mouth endpoints use the same registered R positions as the main observables.
 ref=pd.read_csv(m.CC/'Data/geometry_reference_nodes_mm.csv');z=ref[ref.case==c+'_T8_B8']
 mouth=np.array([z[z.node==f'R{i}'][['X_mm','Y_mm']].iloc[0].values for i in range(1,5)])
 marks[c]=[[int(np.argmin(np.linalg.norm(X-r,axis=1))) for r in mouth[2*i:2*i+2]] for i in range(2)]
 targets=[0,2.5,3.5,12.2] if c=='RR' else [0,3.5,11.6,12.2]
 chosen=[min(frames,key=lambda f:abs(f['U']-u)) for u in targets];selected[c]=chosen
 (R/'Data'/f'Figure02_{c}_selected_shapes.json').write_text(json.dumps({'geometry':g,'mouth_indices':marks[c],'states':chosen},ensure_ascii=False),encoding='utf8')
 for p in [ps,pm,m.CC/'Data/geometry_reference_nodes_mm.csv']:
  sources.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
fig=plt.figure(figsize=(180/25.4,180/25.4))
gs=fig.add_gridspec(2,2,height_ratios=[1.55,1])
fig.subplots_adjust(left=.09,right=.98,bottom=.15,top=.94,wspace=.34,hspace=.43)
commonmin=min(np.array(f['pos'])[:,0].min() for states in selected.values() for f in states)-3
commonmax=max(np.array(f['pos'])[:,0].max() for states in selected.values() for f in states)+3
fig.text(.09,.985,'(a) RR: recorded cross sections',fontsize=10,va='top')
fig.text(.565,.985,'(b) RL: recorded cross sections',fontsize=10,va='top')
for j,c in enumerate(['RR','RL']):
 sub=gs[0,j].subgridspec(1,len(selected[c]),wspace=.08)
 X,edges=geoms[c];xmin=commonmin;xmax=commonmax
 for k,f in enumerate(selected[c]):
  ax=fig.add_subplot(sub[0,k]);pos=np.array(f['pos'])
  ax.add_collection(LineCollection(X[edges],colors='#C7C6C8',linewidths=.5))
  ax.add_collection(LineCollection(pos[edges],colors='#294E73',linewidths=.8))
  for site,indices in enumerate(marks[c]):
   point=pos[indices].mean(axis=0);ax.plot(*point,'o',color=m.COL[site],ms=2.3)
   if k==len(selected[c])-1:ax.annotate(f'S{site+1}',point,xytext=(3,1),textcoords='offset points',fontsize=8,color=m.COL[site])
  ax.set_aspect('equal');ax.set_xlim(xmin,xmax);ax.set_ylim(-2,163)
  ax.set_title(f'{c}{k}\n{f["U"]:.2f} mm',fontsize=8.5,pad=4)
  ax.set_xticks([]);ax.set_yticks([])
  for sp in ax.spines.values():sp.set_visible(False)
  if k==0:
   ax.plot([xmin+2,xmin+2],[2,22],color='black',lw=1.2)
   ax.text(xmin+3,10,'20 mm',fontsize=7.5,rotation=90,va='center')
 a=fig.add_subplot(gs[1,j]);cid=c+'_T8_B8'
 paths=[m.CC/'Data/Paths'/f'{cid}__arc__fresh.csv',m.CC/'Inputs/FEM'/f'{cid}_F_A050_MN.csv',m.CC/'Data'/f'{cid}_classified_atlas.csv']
 d,n,b=[pd.read_csv(p) for p in paths]
 m.branches(a,b)
 for i,col in enumerate(m.COL[:2],1):
  m.selected(a,d,f'x{i}',col)
  a.plot(n.U.iloc[::8],n[f'x{i}'].iloc[::8],ls='none',marker='o',mfc='none',mec=col,ms=2,mew=.6)
  for k,f in enumerate(selected[c]):
   v=float(np.interp(f['U'],n.U,n[f'x{i}']));a.plot(f['U'],v,'s',color=col,ms=3)
   if i==2:
    dy=14 if c=='RL' and k==2 else -16 if c=='RL' and k==3 else 7 if k%2 else -14
    a.annotate(f'{c}{k}',(f['U'],v),xytext=(3,dy),textcoords='offset points',fontsize=8,color=col)
 a.set(xlim=(0,24.2),ylim=(-38,37),xlabel=r'End shortening $U$ [mm]',ylabel=r'Mouth $x_i$ [mm]')
 a.axhline(0,c='#A8A5AB',lw=.6);m.panel(a,'cd'[j],c+' equilibria and driven observations')
 for p in paths:sources.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
handles=[Line2D([],[],c=m.COL[0],label='S1'),Line2D([],[],c=m.COL[1],label='S2'),Line2D([],[],c='black',label='Reached model'),Line2D([],[],c='black',ls='-.',label='Other stable'),Line2D([],[],c='black',ls='--',label='Index-one'),Line2D([],[],c='black',marker='o',mfc='none',ls='',label='Native FEM')]
fig.legend(handles=handles,ncol=3,loc='lower center',bbox_to_anchor=(.54,.015),fontsize=8.5)
for ext in ['png','pdf','svg']:fig.savefig(R/f'Figures/Figure_02_Native_Shape_Sequence.{ext}',dpi=600)
cap=('(a,b) Saved native CPS4 RR/RL cross sections at actual sampled shortening, shown at deformation scale one and common equal-aspect axes. Gray is the undeformed outline; navy is the recorded shape; S1/S2 mark registered physical mouths. RR0–RR3 and RL0–RL3 identify the states below. The RL strip separates the first opened configuration, a later positive-side state, and the state after lateral reversal. (c,d) Reached and alternative equilibria of the identified 29-coordinate finite-director model including V, with unsmoothed native dynamic FEM mouth samples. Squares locate sampled shapes on the same native history; they are not fitted static event loads. E1/E2 remain distinct analytical events at 2.98462/3.01451 mm and E3 at 11.90388 mm. Coarse shape sampling cannot resolve the complete jump or certify settled endpoints. Complete aperture and contact-resistance curves remain in the numerical archive and Supporting Information. Separate fitted RR/RL geometries and parameters are retained; dynamic fluctuations are not additional static branches. Movie M1 shows the recorded shape sequence.')
(R/'captions_02.json').write_text(json.dumps({'2':{'caption':cap}},ensure_ascii=False,indent=2),encoding='utf8')
(R/'Data/Figure02_SOURCE_MANIFEST.json').write_text(json.dumps({'sources':sources,'shape_frames':{c:[{k:f[k] for k in ['frame','time','U']} for f in v] for c,v in selected.items()},'deformation_scale':1,'protocol':'Recorded dynamic FEM, not new equilibrium/settling proof'},ensure_ascii=False,indent=2),encoding='utf8')
print('Figure2 actual native shapes completed')
