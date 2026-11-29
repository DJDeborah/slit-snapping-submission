"""Replot archived observations only. No simulation, smoothing, or data fitting.

Native canvas: 178 x 190 mm, all visible labels >=10 pt, panel labels 12 pt.
Run with E:/anaconda/python.exe. Source hashes and frame registrations are exported.
"""
from pathlib import Path
from collections import Counter
import json, hashlib
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from PIL import Image

W=Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence')
OUT=W/'State_Architecture_Revision_20261021'
FIG=OUT/'Figures'; FIG.mkdir(exist_ok=True,parents=True)
ANA=OUT/'Analysis'
mpl.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':10,
 'axes.titlesize':10,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,
 'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,
 'axes.spines.right':False,'axes.linewidth':.6,'xtick.major.width':.6,
 'ytick.major.width':.6,'lines.linewidth':1.0,'savefig.facecolor':'white'})
BLUE='#2774A6'; RED='#B44E4A'; INK='#20313D'; GRAY='#7A858A'
COLORS=dict(A='#4C78A8',B='#298E88',C='#AA7D13',D='#42944C',E='#CF534F',F='#9A62A1')
def jread(p):return json.loads(Path(p).read_text('utf-8-sig'))
def source(p):
 p=Path(p);return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def canvas():return plt.figure(figsize=(178/25.4,190/25.4))
def axes(fig,x,y,w,h):return fig.add_axes([x/178,y/190,w/178,h/190])
def txt(fig,x,y,s,**kw):return fig.text(x/178,y/190,s,fontsize=kw.pop('fontsize',10),**kw)
def label(fig,x,y,s):return txt(fig,x,y,s,fontsize=12,weight='bold',va='top')
def finish(fig,name,manifest,caption):
 for ext in ['png','pdf','svg']:
  fig.savefig(FIG/(name+'.'+ext),dpi=450)  # deliberately no bbox_inches: native page size
 manifest.update({'canvas_mm':[178,190],'minimum_font_pt':10,'panel_font_pt':12,
                  'deformation_scale':1,'smoothing':'none','new_simulations':False,
                  'script':source(__file__),'outputs':{e:source(FIG/(name+'.'+e))for e in ['png','pdf','svg']}})
 (ANA/(name+'_manifest.json')).write_text(json.dumps(manifest,indent=2,ensure_ascii=False),'utf8')
 (ANA/(name+'_caption.txt')).write_text(caption,'utf8')
 plt.close(fig)

def make_fig2():
 regpath=W/'Writing_V7_Title_and_Figure6_Revision_20261015/Data/Photos/registration.json'
 reg=jread(regpath)
 headpath=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-10-3\Advanced_Science_Manuscript_2026-10-06\Data\Experiments\EXPERIMENT_FIGURE_CURVES_FULL.csv')
 heads=pd.read_csv(headpath)
 physical=Path(r'F:\codex\2026-09-14\create-an-image-of\outputs\Experiment_Compact_2026-09-16\Reproduction\rrrl\data')
 paths=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-18 Full Mathematical Derivation\CC_RR_RL_Bifurcation_2026-09-22\Inputs\frozen_models')
 mapfile=W/'Writing_V7_AdvancedScience_Final_20261014/Data/Source_Figure05/Maps/Dense_maps_actual_evaluations.json'
 maps=jread(mapfile)['width_complete_evaluations']
 cases=['RR_TcBr','RR_TrBc','RL_TcBr','RL_TrBc']
 fig=canvas(); man={'figure':2,'sources':[source(regpath),source(headpath),source(mapfile)],'cases':[],
 'cohort_separation':'Top three rows: four physical-terminal experiments and matched models. Bottom: independent rectangular-neck analytical parameter family; no specimenwise identification is implied.',
 'head_observer':'Lateral displacement of registered round heads; exported h_i/D0. D0 is the archived nominal initial root span. Not mouth-midpoint x_i.',
 'aperture_observer':'Archived dimensionless mouth-gap increment A_i=(g_i-g_i0)/d_i; no experimental aperture time series is inferred.',
 'photograph_selection':'Three existing registered frames near U/D0=0,0.11,0.30, not inferred bifurcation/event labels.',
 'limitations':['No experimental aperture trace; model aperture and experimental head coordinates are distinct.','Preserves native AN/FEM/EXP mismatch and full available head traces.','Analytical parameter-map classifications depend on the finite loading protocol; no interpolated phase boundary.']}
 # Four object columns carry photographs, head motion and aperture with identical identities.
 for ci,case in enumerate(cases):
  x=11+43*ci
  label(fig,x-8,187,chr(97+ci));txt(fig,x+15.5,185,case.replace('_','–'),ha='center',weight='bold')
  photos=sorted([r for r in reg if r['case']==case],key=lambda r:r['stage'])[:3]
  for k,r in enumerate(photos):
   im=Image.open(r['image']).crop(r['crop'])
   pa=axes(fig,x-5+k*13.8,149,13.4,30);pa.imshow(im);pa.axis('off')
   txt(fig,x+1.7+k*13.8,179,f"{abs(r['U_over_D0']):.2f}",ha='center')
  ah=axes(fig,x,104,31.5,31)
  for oi,col in [(1,BLUE),(2,RED)]:
   for method in ['EXP','FEM','AN']:
    d=heads[(heads.figure==10)&(heads['case']=='EXP_'+case)&(heads.method==method)&(heads.observer==f'h{oi}/D0')]
    if method=='EXP':ah.plot(d.abscissa,d.value,color=col,lw=.65,alpha=.55,marker='o',ms=2.2,markevery=max(1,len(d)//18),mfc='white',mew=.6)
    else:ah.plot(d.abscissa,d.value,color=col,ls='-' if method=='AN' else '--',lw=1.0)
  ah.set(xlim=(0,.64),ylim=(-.04,.96),xticks=[0,.3,.6],yticks=[0,.4,.8])
  ah.axhline(0,color='#D4D9DC',lw=.5,zorder=0)
  ah.tick_params(length=2,pad=2)
  ah.set_xlabel(r'$U/D_0$',labelpad=1)
  if ci==0:ah.set_ylabel(r'$h_i/D_0$',labelpad=0)
  else:ah.set_yticklabels([])
  apath=paths/('EXP_'+case+'_path_archived.csv')
  fpath=physical/('EXP_'+case+'_raw_FE_observables.csv')
  dpath=physical/('EXP_'+case+'_frozen_model_observables.csv')
  an=pd.read_csv(apath);fe=pd.read_csv(fpath);D0=float(pd.read_csv(dpath).nominal_initial_root_span_mm.iloc[0])
  aa=axes(fig,x,60,31.5,29)
  for oi,col in [(1,BLUE),(2,RED)]:
   aa.plot(an.U/D0,an[f'A{oi}'],color=col,lw=1.1)
   aa.plot(fe.U/D0,fe[f'A{oi}'],color=col,lw=.9,ls='--')
  aa.axhline(.05,color=GRAY,lw=.65,ls=':')
  aa.set(xlim=(0,.64),ylim=(-.07,1.9),xticks=[0,.3,.6],yticks=[0,.8,1.6]);aa.tick_params(length=2,pad=2)
  aa.set_xlabel(r'$U/D_0$',labelpad=1)
  if ci==0:
   aa.set_ylabel(r'$A_i$ (AN/FEM)',labelpad=1)
   aa.yaxis.set_label_coords(-.186,.5)
  else:aa.set_yticklabels([])
  for r in photos:
   for axis in [ah,aa]:axis.axvline(max(0,r['U_over_D0']),color='#DDE2E5',lw=.5,zorder=0)
  man['cases'].append({'case':case,'D0_mm':D0,'photos':photos,'AN_aperture':source(apath),'FE_aperture':source(fpath),'normalization':source(dpath),'head_points':heads[(heads.figure==10)&(heads['case']=='EXP_'+case)&heads.observer.isin(['h1/D0','h2/D0'])].groupby(['method','observer']).size().to_dict().__str__()})
 txt(fig,5,146,'Initial / early / late frames: labels show registered '+r'$U/D_0$',color=GRAY)
 # Shared method and object legend sits in a dedicated band.
 handles=[Line2D([],[],color=BLUE,label='Lower'),Line2D([],[],color=RED,label='Upper'),Line2D([],[],color=INK,label='AN'),Line2D([],[],color=INK,ls='--',label='FEM'),Line2D([],[],color=INK,marker='o',ms=3,mfc='white',lw=.6,label='EXP (head)')]
 fig.legend(handles=handles,loc='center',bbox_to_anchor=(.53,140/190),ncol=5,frameon=False,handlelength=1.3,columnspacing=.8,handletextpad=.4)
 txt(fig,5,47,'Rectangular-neck control (separate analytical family)',weight='bold')
 categories={'none':('#C5CBCF','o'),'1':('#328B85','o'),'2':('#A95559','s'),'1>2':('#7C659B','D')}
 for fi,family in enumerate(['RR','RL']):
  ax=axes(fig,18+87*fi,10,48,28)
  for cat,(c,m) in categories.items():
   pts=[r for r in maps if r['family']==family and r['summary']['two_site_order']==cat]
   ax.scatter([r['top']for r in pts],[r['bottom']for r in pts],s=9,marker=m,c=c,linewidths=.2,edgecolors='white',zorder=3)
  ax.set(xlim=(1.6,10.4),ylim=(1.6,10.4),xticks=[2,6,10],yticks=[2,6,10]);ax.tick_params(pad=1,length=2)
  ax.set_xlabel(r'$w_T$ (mm)',labelpad=1);ax.set_ylabel(r'$w_B$ (mm)',labelpad=0)
  txt(fig,18+87*fi,40,chr(101+fi),weight='bold',fontsize=12);txt(fig,27+87*fi,40,family,weight='bold')
 legend=[Line2D([],[],marker=m,color='none',mfc=c,mec='none',ms=4,label=cat.replace('1>2','1→2'))for cat,(c,m)in categories.items()]
 fig.legend(handles=legend,loc='center',bbox_to_anchor=(.77,43/190),ncol=4,frameon=False,handletextpad=.1,columnspacing=.5,handlelength=.6)
 caption="Figure 2. Physical terminal placement changes observed motion and predicted opening programmes. (a–d) Each column follows one physical-terminal specimen: three registered video frames, experimental (circles with thin connecting lines), analytical (AN, solid) and archived continuum (FEM, dashed) round-head histories, and analytical/continuum aperture histories. Blue and red retain lower and upper identity. The photo labels give the actual registered U/D0 rounded to two decimals; the middle frame is an early state, not a certified instability event. All native history samples are retained; faint vertical guides mark the photograph shortenings. D0 is the archived nominal initial root span for that specimen; h_i is a round-head lateral displacement, distinct from the model mouth-midpoint coordinate x_i. A_i=(g_i-g_i0)/d_i denotes dimensionless aperture and its dotted reference is 0.05. No experimental aperture time series is inferred from head motion. The mismatch in event timing and the RL–TcBr upper trajectory remain visible. (e,f) Completed evaluations of the independent rectangular-neck analytical family, with top and bottom neck widths w_T and w_B varied. Colours/symbols encode the followed finite-site word over the prescribed loading window; grey denotes no finite site event. Points are actual evaluations, without interpolated phase boundaries. These maps are parameter controls, not fits to the four pictured specimens. Detailed position controls, continuum width-transfer tests, force-clock limitations and energy checks are retained in the SI."
 finish(fig,'Figure_02_terminal_state_analysis',man,caption)

def mesh(raw,frame):
 ids={int(n[0]):i for i,n in enumerate(raw['nodes'])};xy=np.asarray(raw['nodes'],float)[:,1:3]+np.asarray(frame['u'],float)[:,:2]
 triangles=np.array([[ids[int(n)]for n in el[1:4]]for el in raw['elements']])
 count=Counter(tuple(sorted((int(a),int(b))))for tri in triangles for a,b in zip(tri,np.roll(tri,-1)))
 edges=np.array([e for e,c in count.items()if c==1],int)
 return xy,triangles,edges
def drawmesh(ax,xy,tri,edge,c,alpha=.8,outline=True):
 ax.add_collection(PolyCollection(xy[tri],facecolors=c,edgecolors='none',alpha=alpha))
 if outline:ax.add_collection(LineCollection(xy[edge],colors=INK,linewidths=.35))

def make_fig4():
 provenance=W/'Final_Manuscript_Integration_20261021/Analysis/symmetry_0577_metric_provenance.json'
 prov=jread(provenance);rawdir=Path(prov['raw_folder'])
 reps=dict(A='snap4_u0_l0',B='snap4_u0_lm1',C='snap4_u0_lr2',D='snap4_u0_lm2',E='snap4_ur2_l0',F='snap4_ur2_lm1')
 raw={k:jread(rawdir/(v+'_raw.json'))for k,v in reps.items()}
 fig=canvas();man={'figure':4,'cohort':'Original exact-16 CC corrected-unit numerical registry. Initial bounding height 83.6302108765 mm; not the old 220 mm example or printed experimental specimens.','sources':[source(provenance)],'states':[],
  'metric':prov,'comparison_window_mm':[0,15], 'method':'All native force samples within the common 0-15 mm comparison window, with bold registered representatives and thinner same-orbit members. Actual final archived displacement fields; deformation scale one.','excluded':'Unclassified physical-terminal case16 is not used as orbit evidence.','limitations':['Six geometric orbits are not six unique observed opening words. A is incomplete; A and F share the observed word.','Native final-frame U differs among representatives.','Dynamic response and end state do not certify equilibrium branch stability.']}
 # Native upper half of the reference cell, transformed about its own centre.
 label(fig,3,188,'a');txt(fig,12,186,'Generate each unit',weight='bold')
 base,tri,edge=mesh(raw['A'],raw['A']['frames'][0]); cen=np.array([(base[:,0].min()+base[:,0].max())/2,(base[:,1].max())/2])
 keep=np.all(base[tri,1]>=-1e-7,axis=1);tr=tri[keep];edgecount=Counter(tuple(sorted((int(a),int(b))))for t in tr for a,b in zip(t,np.roll(t,-1)));ed=np.array([e for e,c in edgecount.items()if c==1])
 mat=[np.eye(2),np.diag([-1,1]),-np.eye(2),np.diag([1,-1])];op=[r'$e$',r'$m_v$',r'$r$',r'$m_h$']
 for i in range(4):
  ax=axes(fig,10+i*21.5,143,17,34);xy=(base-cen)@mat[i].T;drawmesh(ax,xy,tr,ed,'#BBCDD8')
  ax.set(xlim=(-12,12),ylim=(-23,23));ax.set_aspect('equal');ax.axis('off');txt(fig,18.5+i*21.5,177,op[i],ha='center')
 txt(fig,10,137,r'$r=m_vm_h$'+'; exchange units when y reverses',fontsize=10)
 # Lower-operation rows, upper-operation columns; exact matrix from the global action.
 label(fig,100,188,'b');txt(fig,109,186,'16 designs → 6 orbits',weight='bold')
 ax=axes(fig,124,141,38,31);matrix=[list('ABEF'),list('BAFE'),list('CDAB'),list('DCBA')]
 for row in range(4):
  for col in range(4):
   orbit=matrix[row][col];ax.add_patch(Rectangle((col,3-row),1,1,facecolor=COLORS[orbit],alpha=.23,edgecolor='white',lw=1));ax.text(col+.5,3.5-row,orbit,ha='center',va='center',weight='bold',color=COLORS[orbit])
 ax.set(xlim=(0,4),ylim=(0,4),xticks=np.arange(4)+.5,yticks=np.arange(4)+.5)
 ax.set_xticklabels(op);ax.set_yticklabels(op[::-1]);ax.tick_params(length=0,pad=3);ax.xaxis.tick_top()
 for spine in ax.spines.values():spine.set_visible(False)
 txt(fig,141,181,'Upper unit',ha='center');txt(fig,110,161,'Lower',rotation=90,ha='center',va='center')
 # A single quantitative response plot exposes both within- and between-class differences.
 label(fig,3,130,'c');txt(fig,12,128,'Same loading, different class responses',weight='bold')
 ax=axes(fig,17,76,150,43)
 for row in prov['rows']:
  orb=row['orbit'];members=row['members'].split('; ')
  for case in members:
   file=rawdir/(case+'_force.csv');d=pd.read_csv(file);rep=case==reps[orb]
   shown=d[d.compression_disp<=15]
   ax.plot(shown.compression_disp,shown.compression_force,color=COLORS[orb],lw=1.4 if rep else .6,alpha=1 if rep else .35,zorder=3 if rep else 2)
   man['sources'].append(source(file))
 ax.set(xlim=(0,15),ylim=(-4,240),xticks=[0,5,10,15],yticks=[0,100,200]);ax.set_xlabel(r'$U$ (mm)',labelpad=1);ax.set_ylabel(r'$P$ (N)',labelpad=1);ax.tick_params(length=2,pad=2)
 ax.axhline(0,lw=.5,color='#D5DADD');ax.legend(handles=[Line2D([],[],color=COLORS[k],label=k,lw=1.5)for k in reps],loc='upper left',frameon=False,ncol=6,handlelength=1.0,columnspacing=.6,handletextpad=.3,borderaxespad=.2)
 txt(fig,17,64,'Within-orbit RMS ≤ 0.577% of mean observed peak ('+r'$0\leq U\leq15$'+' mm)',fontsize=10)
 label(fig,3,60,'d');txt(fig,12,58,'Native end states of the six representatives',weight='bold')
 for i,(orb,case) in enumerate(reps.items()):
  rr=raw[orb];fr=rr['frames'][-1];xy,t,e=mesh(rr,fr);xref,_,_=mesh(rr,rr['frames'][0]);x0=(xref[:,0].min()+xref[:,0].max())/2;xy[:,0]-=x0;xref[:,0]-=x0
  ax=axes(fig,8+i*28,11,25,41);ax.add_collection(LineCollection(xref[e],colors='#CAD0D4',linewidths=.45));drawmesh(ax,xy,t,e,COLORS[orb],alpha=.6)
  ax.set(xlim=(-29,29),ylim=(-46,46));ax.set_aspect('equal');ax.axis('off')
  txt(fig,20.5+i*28,52,orb+('*'if orb=='A'else''),color=COLORS[orb],ha='center',weight='bold')
  txt(fig,20.5+i*28,8,f"{fr['compression_disp']:.2f}",ha='center')
  man['states'].append({'orbit':orb,'case':case,'field_source':source(rawdir/(case+'_raw.json')),'frame':fr['frame'],'time_s':fr['time'],'U_mm':fr['compression_disp'],'node_count':len(xy),'element_count':len(t),'reference_extent_mm':(np.ptp(xref,axis=0)).tolist(),'display':'Reference outline grey; final native mesh coloured; common physical scale; rigid x translation only.'})
 txt(fig,3,2,r'$U_f$'+' (mm); *A incomplete. Grey: reference. Deformation scale 1.',color=GRAY)
 caption="Figure 4. A registered two-unit symmetry family links generating operations, orbit classification, reaction and actual configuration. (a) Native reference-unit geometry under the identity e, vertical reflection m_v, 180° rotation r and horizontal reflection m_h. These are geometric operations on the unit; operations reversing the loading direction also exchange the order of the upper and lower units. (b) The exact 16 ordered designs form six global orbits; columns specify the upper-unit operation and rows the lower-unit operation. Colours preserve orbit identity throughout. (c) Native force–shortening samples over the common 0–15 mm comparison window from this same corrected-unit CC cohort. The full source histories remain archived; no smoothing or interpolation is applied to the plotted samples. Bold curves denote the registered representatives shown in (d); thin curves denote the other members. Within-orbit RMS is evaluated against the pointwise orbit mean on a 401-point common grid over 0≤U≤15 mm, then divided by the mean observed peak force of the orbit; the maximum is 0.5766233%. Interpolation is used only for this statistic, not for the plotted histories. (d) Actual final archived displacement fields of the six representatives, with reference outlines in grey and native displacement scale one. Final U_f is printed individually and the shapes share a common physical scale. These actual final states occur beyond the common curve-comparison window in (c); they are not claimed to be states at U=15 mm. A is incomplete: six geometric orbits do not imply six unique observed opening words, and A and F share an observed word in the available interval. This numerical cohort has a native initial bounding height of 83.6302 mm and force peaks of approximately 39–223 N; it is independent of the 220 mm demonstration and the printed terminal specimens. No unclassified physical-terminal case is used as symmetry evidence. These driven histories do not establish equilibrium branch stability."
 finish(fig,'Figure_04_symmetry_state_analysis',man,caption)

if __name__=='__main__':
 import sys
 if len(sys.argv)==1 or '2' in sys.argv:make_fig2()
 if len(sys.argv)==1 or '4' in sys.argv:make_fig4()
