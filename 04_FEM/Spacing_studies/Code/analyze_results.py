from pathlib import Path
import sys,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.geometry import LineString
from shapely.strtree import STRtree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study_config import OUT,DESIGNS,dump
from plot_controls import edges,COL,FIG

def read(name,ref=False):
 f=OUT/('Refinement' if ref else 'Data')/name
 return json.loads((f/'curve.json').read_text()),np.load(f/'mesh.npz'),np.load(f/'states.npz')['U']
def crossing_audit(X,C,u,centers):
 e=edges(C);xy=X+u;curves=[LineString(q) for q in xy[e]];tree=STRtree(curves);out=[]
 regions=[]
 for ed in e:
  dist=np.max(abs(X[ed,1,None]-np.array(centers)[None,:]),axis=0);j=np.argmin(dist);regions.append(int(j) if dist[j]<=3.2 else -1)
 for i,line in enumerate(curves):
  for j in tree.query(line):
   j=int(j)
   if j<=i or len(set(e[i]).intersection(e[j])):continue
   if line.crosses(curves[j]):
    local=regions[i]>=0 and regions[i]==regions[j]
    out.append(dict(edge_indices=[i,j],reference_slit_regions=[regions[i],regions[j]],within_registered_local_contact=bool(local)))
 return dict(crossing_count=len(out),nonlocal_crossing_count=sum(not v['within_registered_local_contact'] for v in out),crossings=out)
def draw(ax,z,u,title,subtitle=''):
 X,C,m=z['X'],z['C'],z['mouth'];ed=edges(C);Y=X+u
 ax.add_collection(LineCollection(X[ed],color='#d5dce1',lw=.4))
 ax.add_collection(LineCollection(Y[ed],color='#234e70',lw=.85))
 for i,(lo,up) in enumerate(m):
  ax.scatter(Y[[lo,up],0],Y[[lo,up],1],s=10,color=COL[i],zorder=4)
 q=Y[m[0,0]];ax.scatter(q[0],q[1],marker='*',s=55,color='#aa6100',edgecolor='white',lw=.4,zorder=5)
 ax.set_xlim(-24,34);ax.set_ylim(-3,102);ax.set_aspect('equal');ax.axis('off');ax.set_title(title,fontsize=10,pad=5)
 ax.text(.5,-.035,subtitle,ha='center',va='top',transform=ax.transAxes,fontsize=8)
def save(fig,name):
 for ext in ['png','pdf']:fig.savefig(FIG/(name+'.'+ext),dpi=220,bbox_inches='tight')
 plt.close(fig)
def analyze():
 summary={}
 for name in DESIGNS:
  r,z,u=read(name);g=np.array([v['gaps'] for v in r]);d=np.diff(g,axis=0);jj=np.flatnonzero(np.max(abs(d),axis=1)>2)+1
  q=u[:,z['mouth'][0,0]];events=[]
  for j in jj:
   dg=d[j-1];w=np.maximum(dg,0);neff=float(w.sum()**2/max(w@w,1e-30))
   events.append(dict(before_frame=int(j-1),after_frame=int(j),U_before_mm=r[j-1]['U'],U_after_mm=r[j]['U'],aperture_change_mm=dg,Q_motion_mm=q[j]-q[j-1],opening_participation=neff,force_change_N=r[j]['force']-r[j-1]['force']))
  picked={}
  for target in [6,7,8,10,11,12,14,20,26]:
   idx=[i for i,v in enumerate(r) if abs(v['U']-target)<1e-8]
   if not idx:continue
   i=idx[0];w=np.maximum(g[i]-.3,0);audit=crossing_audit(z['X'],z['C'],u[i],DESIGNS[name][1])
   picked[str(target)]=dict(frame=i,gaps_mm=g[i],Q_displacement_mm=q[i],net_opening_participation=float(w.sum()**2/max(w@w,1e-30)),force_N=r[i]['force'],residual_N=r[i]['residual'],min_contact_gap_mm=r[i]['min_contact_gap'],min_detF=r[i]['min_detF'],crossing_audit=audit)
  summary[name]=dict(last_U_mm=r[-1]['U'],frames=len(r),largest_change_candidates=events,selected=picked,
     initial_normalized_coupling=r[0]['normalized_relaxed_coupling'])
 dump(OUT/'results_summary.json',summary)
 # Same-input shape comparison: a readout state, not a snap certificate.
 valid=[n for n in DESIGNS if '14' in summary[n]['selected']]
 fig,axs=plt.subplots(1,len(valid),figsize=(2.5*len(valid),6.4))
 for ax,n in zip(np.atleast_1d(axs),valid):
  r,z,u=read(n);v=summary[n]['selected']['14'];draw(ax,z,u[v['frame']],n.replace('_',' ')+'\n'+DESIGNS[n][0],
   'Mouth distances S1 to S5 (mm)\n'+', '.join('%.1f'%a for a in v['gaps_mm'])+'\nEffective participation %.2f'%v['net_opening_participation'])
 fig.suptitle('Slit layout selects a different aperture pattern and transverse shape',fontsize=14,y=.99)
 fig.text(.5,.055,'Same input U = 14 mm; true X + u at scale 1. Star: common material point Q, reference (6.25, 19.85) mm.',ha='center',fontsize=9)
 fig.text(.5,.025,'Reached continuum stationary states; 2D, clamped ends, common material and kerf. Static continuation does not identify a dynamic landing.',ha='center',fontsize=9)
 fig.subplots_adjust(top=.85,bottom=.22,wspace=.12);save(fig,'02_Compared_Output_Shapes')
 # Explicit before/after states, no abstract map terminology.
 plans=[('A_uniform__step025',[6.5,6.75,10.,10.5,14.]),('C_short_middle',[6.,7.,10.,11.,14.]),('E_two_flip__step050',[10.,10.5,11.,12.,14.])]
 usable=[]
 for n,ts in plans:
  if not (OUT/'Data'/n/'curve.json').exists():continue
  r,z,u=read(n)
  if r[-1]['U']<max(ts):continue
  usable.append((n,ts,r,z,u))
 fig,axs=plt.subplots(len(usable),5,figsize=(12,4*len(usable)),squeeze=False)
 for row,(n,ts,r,z,u) in enumerate(usable):
  base=n.split('__')[0]
  for col,t in enumerate(ts):
   i=int(np.argmin([abs(v['U']-t) for v in r]));v=r[i]
   draw(axs[row,col],z,u[i],'U = %.2f mm'%v['U'],', '.join('%.1f'%g for g in v['gaps']))
  axs[row,0].text(-.18,.5,base.replace('_',' ')+'\n'+DESIGNS[base][0],transform=axs[row,0].transAxes,rotation=90,ha='center',va='center',fontsize=12)
 fig.suptitle('From closed mouths to distinct opening patterns',fontsize=16,y=.99)
 fig.text(.5,.015,'Each outline is an actual saved continuum state. Below: S1–S5 mouth distances in mm. Colored endpoints identify the same material mouths.',ha='center',fontsize=9)
 fig.subplots_adjust(top=.94,bottom=.055,hspace=.2,wspace=.06);save(fig,'03_Shape_Path_Atlas')
 # Reference-state relaxed coupling is defined away from active contact.
 fig,axs=plt.subplots(1,5,figsize=(13,3.5))
 for ax,n in zip(axs,DESIGNS):
  K=np.array(summary[n]['initial_normalized_coupling']);im=ax.imshow(K,cmap='RdBu_r',vmin=-1,vmax=1)
  for i in range(5):
   for j in range(5):ax.text(j,i,'%.2f'%K[i,j],ha='center',va='center',fontsize=7,color='white' if abs(K[i,j])>.65 else 'black')
  ax.set_xticks(range(5),['S'+str(i+1) for i in range(5)]);ax.set_yticks(range(5),['S'+str(i+1) for i in range(5)])
  ax.set_title(n.replace('_',' ')+'\n'+DESIGNS[n][0],fontsize=10)
 fig.colorbar(im,ax=axs.ravel().tolist(),fraction=.018,pad=.025,label='Normalized relaxed aperture stiffness')
 fig.suptitle('The same local slits have different coupling after carrier relaxation',fontsize=14,y=1.02)
 fig.text(.45,-.04,'Unloaded reference, all kerfs open. Positive/negative cross terms are conditional stiffnesses; they do not alone predict activation order.',ha='center',fontsize=9)
 save(fig,'04_Relaxed_Coupling')
 print(json.dumps({k:{'last_U':v['last_U_mm'],'candidate_intervals':[(e['U_before_mm'],e['U_after_mm']) for e in v['largest_change_candidates']]} for k,v in summary.items()},indent=2))
if __name__=='__main__':analyze()
