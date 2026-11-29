from pathlib import Path
import os,sys,json,shutil,hashlib,re
sys.dont_write_bytecode=True
R=Path(r'F:\CodexOutputs\日常小问题\Claude_Review_Implemented_20261112')
O=R/'Figures/Fig6';O.mkdir(parents=True,exist_ok=True)
os.environ['MPLCONFIGDIR']=str(R/'_tmp/mpl_fig6')
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
D=Path(r'F:\CodexOutputs\日常小问题\Research_Space_Figure_Audit_20261109\Figure_Section_Packets\Data')
plt.rcParams.update({'font.family':'Arial','font.size':8.5,'axes.labelsize':8.5,'axes.titlesize':9,'legend.fontsize':7.2,'xtick.labelsize':7.5,'ytick.labelsize':7.5,'axes.linewidth':.65,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'stix'})
cols=['#167d8d','#a64069','#a47723','#6a5b9c'];files=[]
def read(name):return json.loads((D/name).read_text(encoding='utf-8-sig'))
def save(fig,n):
 for e in ['png','pdf','svg']:fig.savefig(O/(n+'.'+e),dpi=350,bbox_inches='tight',pad_inches=.06,facecolor='white')
 plt.close(fig);files.append(n)
def label(ax,l,title):ax.text(-.18,1.055,l,transform=ax.transAxes,fontweight='bold',fontsize=11,va='bottom');ax.set_title(title,loc='left',pad=10)
def inp(name):
 nodes={};elems=[];sets={};mode=None;sn=None
 for raw in (D/name).read_text(encoding='utf-8-sig').splitlines():
  s=raw.strip()
  if not s or s.startswith('**'):continue
  if s.startswith('*'):
   mode='node' if s.lower()=='*node' else 'elem' if s.lower().startswith('*element,') else 'set' if s.lower().startswith('*nset,') else None
   if mode=='set':sn=re.search(r'nset=([^,]+)',s,re.I).group(1);sets.setdefault(sn,[])
   continue
  v=[x.strip() for x in s.split(',') if x.strip()]
  if mode=='node':nodes[int(v[0])]=np.array([float(v[1]),float(v[2])])*.8
  elif mode=='elem':elems.append([int(x) for x in v[1:]])
  elif mode=='set':sets[sn]+=[int(x) for x in v]
 polys=np.array([[nodes[n] for n in e] for e in elems]);mouth=np.array([np.mean([nodes[n] for n in sets['SLIT_2_MOUTH_'+x]],axis=0) for x in ['LOWER','UPPER']])
 return polys,mouth
def polys(ax,p,lw=.12):ax.add_collection(PolyCollection(p,facecolor='#d4e0e5',edgecolor='#82949e',linewidth=lw));ax.autoscale();ax.set_aspect('equal')

# S32: six direct response panels and four true mesh sections with equal-scale gap details.
allq=pd.read_csv(D/'all_gap_solutions.csv');q=allq[np.isclose(allq.step,.1)].copy();gc=pd.read_csv(D/'source_reaction_curves.csv')
fig=plt.figure(figsize=(8.1,9.3));gs=fig.add_gridspec(3,3,height_ratios=[1.45,1.45,1.75],left=.09,right=.985,top=.945,bottom=.085,wspace=.45,hspace=.58)
axs=[fig.add_subplot(gs[i,j]) for i in range(2) for j in range(3)]
for i,(w,z) in enumerate(q.groupby('wh')):
 c=cols[i];z=z.sort_values('g0')
 axs[0].scatter(z.g0,np.full(len(z),w),s=18,facecolor='white',edgecolor=c,lw=.8)
 axs[0].text(.257,w,f'n={len(z)}',va='center',fontsize=7,color=c)
 axs[1].plot(z.g0,z.U_event,'o-',c=c,ms=3,lw=1.0,label=f'{w:.2f} mm')
 axs[3].plot(z.g0,z.K_after,'o-',c=c,ms=3,lw=1.0)
 axs[4].plot(z.g0,z.S3_before,'o-',c=c,ms=3,lw=1.0)
 axs[5].plot(z.g0,z.stability_before_release*1e3,'v-',c=c,ms=3,lw=.8,mfc='white')
 axs[5].plot(z.g0,z.stability_target*1e3,'o--',c=c,ms=3,lw=.8)
axs[0].axhline(2.56,c='#55636d',ls='--',lw=.6);axs[0].set(xlabel=r'Initial gap $g_0$ (mm)',ylabel=r'Neck width $w_n$ (mm)',yticks=[1.92,2.56,3.20],xlim=(.015,.305),ylim=(1.72,3.42));label(axs[0],'a','41 solved parameter pairs')
axs[1].set(xlabel=r'$g_0$ (mm)',ylabel='S2 event input (mm)');axs[1].legend(title=r'$w_n$',frameon=False,fontsize=7,title_fontsize=7);label(axs[1],'b','Release timing')
pref=float(q[np.isclose(q.wh,2.56)&np.isclose(q.g0,.03)].iloc[0].P_before)
for g,c in zip([.03,.06,.12,.24],cols):
 z=gc[np.isclose(gc.hinge_neck_width_mm,2.56)&np.isclose(gc.g0_nominal_vertical_mm,g)];axs[2].plot(z.U_physical_mm,z.reaction_model/pref,c=c,label=f'{g:g}',lw=1.1)
axs[2].set(xlabel='Shortening (mm)',ylabel=r'Reaction $P/P_{\rm ref}$');axs[2].legend(title=r'$g_0$ (mm)',frameon=False,fontsize=7,title_fontsize=7);label(axs[2],'c','Force paths at fixed neck width')
axs[3].axhline(0,c='#94a2a8',lw=.6);axs[3].set(xlabel=r'$g_0$ (mm)',ylabel=r'$K_{\rm after}/P_{\rm before}$ (mm$^{-1}$)');label(axs[3],'d','Post-event axial tangent')
axs[4].axhline(0,c='#94a2a8',lw=.6);axs[4].set(xlabel=r'$g_0$ (mm)',ylabel='S3 precursor aperture change (mm)');label(axs[4],'e','Opening at a neighbouring slit')
axs[5].axhline(0,c='#94a2a8',lw=.6);axs[5].set(xlabel=r'$g_0$ (mm)',ylabel=r'$10^3\lambda_{\min}$ (model units)');axs[5].legend([Line2D([],[],c='#566b76',marker='v',mfc='white',lw=.8),Line2D([],[],c='#566b76',marker='o',ls='--',lw=.8)],['Released source','Landing'],frameon=False,fontsize=7);label(axs[5],'f','Source and landing curvature')
cell=gs[2,:].subgridspec(1,4,wspace=.38)
geoaudit=[]
for i,tag in enumerate(['030','060','120','240']):
 ax=fig.add_subplot(cell[i]);p,mouth=inp('Wneck256_G'+tag+'.inp');polys(ax,p,lw=.08);ax.axis('off');ax.set_title(r'$g_0$ = '+f'{int(tag)/1000:g} mm',fontsize=8.5,pad=3)
 xy=p.reshape(-1,2);low=xy.min(0);high=xy.max(0);ax.set_xlim(low[0]-4,high[0]+15);ax.set_ylim(low[1]-3,high[1]+3)
 ax.plot([low[0]-2,low[0]-2],[low[1]+2,low[1]+12],c='#263e49',lw=1.5);ax.text(low[0]-5.5,low[1]+7,'10 mm',rotation=90,fontsize=6.5,va='center',ha='center')
 # A true coordinate zoom is essential: the global profiles almost coincide.
 ins=ax.inset_axes([.48,.34,.70,.33]);polys(ins,p,lw=.24);mid=mouth.mean(0);ins.set_xlim(mid[0]-.35,mid[0]+.85);ins.set_ylim(mid[1]-.40,mid[1]+.40);ins.set_aspect('equal');ins.axis('off')
 ins.plot(mouth[:,0],mouth[:,1],color=cols[i],lw=1.2);ins.plot([mid[0]+.25,mid[0]+.75],[mid[1]-.49,mid[1]-.49],c='#1d3541',lw=1.1,clip_on=False);ins.text(mid[0]+.5,mid[1]-.53,'0.5 mm',fontsize=5.8,ha='center',va='top',clip_on=False)
 if i==0:ax.text(-.17,1.08,'g',transform=ax.transAxes,fontweight='bold',fontsize=11)
 geoaudit.append(dict(nominal_gap_mm=int(tag)/1000,actual_mouth_pair=mouth.tolist(),source='Wneck256_G'+tag+'.inp'))
fig.text(.09,.025,'Four reference meshes at fixed neck width 2.56 mm; insets use the same spatial scale.',fontsize=7.5)
save(fig,'SI_32_revised')

# S33: the two models disagree in trend despite an identical observable threshold.
d=pd.read_csv(D/'parallel_gap_main_plot.csv');fig=plt.figure(figsize=(8.1,6.5));gs=fig.add_gridspec(2,3,height_ratios=[1.15,1.65],left=.09,right=.985,top=.93,bottom=.115,wspace=.46,hspace=.50);axs=[fig.add_subplot(gs[i,j]) for i in range(2) for j in range(3)]
for i,(model,z) in enumerate(d.groupby('model')):
 z=z.sort_values('gap_mm');c=cols[i];name={'beam':'Reduced model','continuum':'Continuum'}[model]
 axs[0].plot(z.gap_mm,z.opening_strain_pct,'o-',c=c,ms=4,lw=1.1,label=name);axs[0].vlines(z.gap_mm,z.opening_before_pct,z.opening_hit_pct,color=c,lw=1.6)
 axs[1].plot(z.gap_mm,z.opening_strain_pct-z.opening_strain_pct.iloc[0],'o-',c=c,ms=4,lw=1.1)
 axs[2].plot(z.gap_mm,z.opening_hit_pct-z.opening_before_pct,'o-',c=c,ms=4,lw=1.1)
axs[0].set(xlabel='Parallel kerf (mm)',ylabel='Opening threshold (% core strain)');axs[0].legend(frameon=False,fontsize=7);label(axs[0],'a','Same sustained-opening criterion')
axs[1].axhline(0,c='#94a2a8',lw=.6);axs[1].set(xlabel='Parallel kerf (mm)',ylabel='Threshold shift (percentage points)');label(axs[1],'b','Opposite changes with kerf')
axs[2].set(xlabel='Parallel kerf (mm)',ylabel='Before-to-hit bracket (percentage points)');label(axs[2],'c','Saved-sample resolution')
ax=axs[3];ax.axis('off');label(ax,'d','Reference continuum sections')
for row,tag in enumerate(['COMMON_G_0p03','B0_PARALLEL']):
 mesh=np.load(D/(tag+'_continuum_mesh.npz'));p=mesh['X'][mesh['C']];sub=ax.inset_axes([row*.50,0,.46,.98]);polys(sub,p,lw=.10);sub.axis('off');sub.set_title(['0.03 mm','0.24 mm'][row],fontsize=7.5,pad=2)
 xy=mesh['X'];sub.set_xlim(-10,12);sub.set_ylim(-3,83);sub.plot([7,7],[4,14],c='#233a46',lw=1.3)
 if row==1:sub.text(9,9,'10 mm',rotation=90,fontsize=6.5,va='center')
 z=read(tag+'_continuum_curve.json');fv=pd.DataFrame(z);bc=pd.read_csv(D/(tag+'_beam_branch.csv'));h=axs[4+row]
 cg=np.array(fv.normal_gaps.tolist())[:,1];bg=bc.S2_bisector_normal_gap_native_mm.to_numpy()*.8
 h.plot(bc.strain_core_actual*100,bg-bg[0],c=cols[0],lw=1.1,label='Reduced model');h.plot(fv.strain*100,cg-cg[0],c=cols[1],lw=1.1,label='Continuum');h.axhline(.25,c='#60727d',lw=.7,ls='--')
 h.set(xlabel='Core strain (%)',ylabel='S2 normal-gap increment (mm)',xlim=(0,15));h.legend(frameon=False,fontsize=7,loc='upper left');label(h,'ef'[row],['0.03-mm kerf','0.24-mm kerf'][row])
fig.text(.09,.025,'Threshold: normal-gap increment ≥0.25 mm for ≥3 saved states spanning strain ≥0.002.',fontsize=7.5)
save(fig,'SI_33_revised')
audit=dict(S32=dict(nominal_step_records=len(q),unique_parameter_pairs=len(q[['wh','g0']].drop_duplicates()),nearby_minimum_gap_spacing_mm={str(w):float(np.diff(np.sort(z.g0)).min()) for w,z in q.groupby('wh')},half_step_controls=len(allq)-len(q),reference_geometries=geoaudit,force_reference_model_units=pref),S33=dict(model_thresholds={model:z.sort_values('gap_mm')[['gap_mm','opening_strain_pct','opening_before_pct','opening_hit_pct']].to_dict('records') for model,z in d.groupby('model')}))
(O/'SI32_SI33_data_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8');shutil.copy2(__file__,O/Path(__file__).name)
print('SI32/SI33 COMPLETE',json.dumps({k:v if k!='S33' else '7 matched gaps, opposite trends' for k,v in audit.items()},indent=2),flush=True)
