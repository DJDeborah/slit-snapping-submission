from pathlib import Path
import sys,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study_config import OUT,DESIGNS,dump
FIG=OUT/'Figures';FIG.mkdir(exist_ok=True)
COL=['#1676a7','#dd8b24','#4f9947','#c75852','#9163b0']
def edges(C):
 count={}
 for c in C:
  for a,b in zip(c,np.roll(c,-1)):
   k=tuple(sorted([int(a),int(b)]));count[k]=count.get(k,0)+1
 return np.array([k for k,n in count.items() if n==1])
def shape(ax,X,C,mouth,disp=None,color='#284f6d',ghost=False):
 if disp is None:disp=np.zeros_like(X)
 e=edges(C)
 if ghost:ax.add_collection(LineCollection(X[e],color='#d5dce1',lw=.5))
 Y=X+disp;ax.add_collection(LineCollection(Y[e],color=color,lw=.85))
 for i,ids in enumerate(mouth):ax.scatter(*Y[ids].mean(0),color=COL[i],s=15,zorder=4)
 ax.set_aspect('equal');ax.set_xlim(-35,35);ax.set_ylim(-3,104);ax.axis('off')
def geometry():
 fig,axs=plt.subplots(1,5,figsize=(12,6))
 for ax,(name,(side,y)) in zip(axs,DESIGNS.items()):
  z=np.load(OUT/'Data'/name/'mesh.npz') if (OUT/'Data'/name/'mesh.npz').exists() else None
  if z is not None:X,C,m=z['X'],z['C'],z['mouth']
  else:
   from run_controlled import Model,params
   model=Model(params(name));X,C,m=model.X,model.C,model.mouth
  shape(ax,X,C,m);ax.set_xlim(-13,13)
  ax.set_title(name.replace('_',' ')+'\n'+side,fontsize=10)
  for i,yy in enumerate(y):ax.text(-9,yy,str(i+1),fontsize=8,color=COL[i],ha='right')
  for a,b in zip(y[:-1],y[1:]):ax.text(8,(a+b)/2,str(b-a),fontsize=9,va='center')
  ax.text(0,-8,'Axial gaps: '+', '.join(map(str,np.diff(y)))+' mm',ha='center',fontsize=8)
 fig.suptitle('Controlled five-slit family: span placement and slit direction',fontsize=16,y=.97)
 fig.text(.5,.065,'All: 100 x 12.5 mm core; 20 mm end margins; slit kerf 0.30 mm; depth 10.7 mm; round head r=0.20 mm.',ha='center',fontsize=10)
 fig.text(.5,.025,'B and C: same gap multiset, different placement. A and E: same R/L count, two directions exchanged. S1 at bottom.',ha='center',fontsize=10)
 fig.subplots_adjust(top=.85,bottom=.15,wspace=.28)
 for ext in ['png','pdf']:fig.savefig(FIG/('01_Controlled_Geometries.'+ext),dpi=220)
 plt.close(fig)
def current():
 names=[n for n in DESIGNS if (OUT/'Data'/n/'curve.json').exists()]
 fig,axs=plt.subplots(2,len(names),figsize=(3*len(names),8),gridspec_kw={'height_ratios':[1,2]})
 if len(names)==1:axs=axs.reshape(2,1)
 for j,name in enumerate(names):
  folder=OUT/'Data'/name;r=json.loads((folder/'curve.json').read_text());z=np.load(folder/'mesh.npz');u=np.load(folder/'states.npz')['U']
  for i in range(5):axs[0,j].plot([v['U'] for v in r],[v['gaps'][i] for v in r],color=COL[i],label='S'+str(i+1))
  axs[0,j].set_title(name.replace('_',' ')+'\n'+DESIGNS[name][0],fontsize=11)
  axs[0,j].set_xlabel('U (mm), continuation coordinate');axs[0,j].set_ylabel('Mouth distance (mm)');axs[0,j].grid(alpha=.2)
  shape(axs[1,j],z['X'],z['C'],z['mouth'],u[-1],ghost=True)
  axs[1,j].set_title('Last saved state at U='+str(round(r[-1]['U'],3))+' mm',fontsize=10)
 axs[0,0].legend(ncol=3,fontsize=7);fig.suptitle('Pilot continuum outputs — provisional, local-energy-minimum continuation',fontsize=14)
 fig.text(.5,.015,'Actual X+u, scale 1. Different last saved states are NOT a matched-input comparison. No dynamic snap assertion.',ha='center',fontsize=10)
 fig.tight_layout(rect=[0,.04,1,.95]);fig.savefig(FIG/'00_Running_Pilot.png',dpi=170);plt.close(fig)
if __name__=='__main__':geometry();current()
