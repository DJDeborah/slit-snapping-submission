from pathlib import Path
import sys,json,hashlib,shutil,csv,html
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon,Circle
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.backends.backend_pdf import PdfPages
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data';FIG=ROOT/'figures';TMP=ROOT/'_tmp'
for folder in [DATA,FIG,TMP]:folder.mkdir(parents=True,exist_ok=True)
OLD=Path(r'F:\CodexOutputs\Figure_S16_Event_Thresholds_20261128')
BASE=Path(r'F:\CodexOutputs\日常小问题\Final_Main_SI_Sections_20261110\Data')
N5=Path(r'F:\CodexOutputs\日常小问题\Claude_Review_Implemented_20261112\Analysis\Parametric')
REV=Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22\Data')
FE=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-1\low_damping_rr_rl_20260906')
SECT=Path(r'F:\CodexOutputs\日常小问题\RR_RL_Contact_States_CrossSections_20261109')
sys.path.insert(0,str(ROOT/'code'))
from width_sections import FrozenKinematics
manifest=[]
previous_sources={x['original']:x for x in json.loads((DATA/'source_manifest.json').read_text(encoding='utf-8'))} if (DATA/'source_manifest.json').exists() else {}
def source(p):
 p=Path(p)
 if not p.exists():
  old=previous_sources.get(str(p))
  if old is None:raise FileNotFoundError(p)
  dest=ROOT/old['local'];assert hashlib.sha256(dest.read_bytes()).hexdigest()==old['sha256']
  if old not in manifest:manifest.append(old)
  return dest
 h=hashlib.sha256(p.read_bytes()).hexdigest();name=h[:10]+'_'+p.name;dest=DATA/name
 if not dest.exists():shutil.copy2(p,dest)
 if not any(z['sha256']==h and z['original']==str(p) for z in manifest):manifest.append(dict(original=str(p),local='data/'+name,sha256=h))
 return dest
def readcsv(p):return pd.read_csv(source(p))
def readjson(p):return json.loads(source(p).read_text(encoding='utf-8-sig'))
D=readcsv(OLD/'data/event_thresholds.csv');EVENT=readcsv(OLD/'data/all_contact_and_snap_events.csv')
models={ar:FrozenKinematics(source(BASE/(ar.lower()+'_model.json'))) for ar in ['RR','RL']}
Eref=9*(2/.153846)*(2*.130872)/(3*(2/.153846)+2*.130872)
fscale={ar:Eref/models[ar].emod for ar in models} # native energy scale -> N mm at t=1 mm
rom={};fem={};geom={};shapes={};qa=[]
for ar in ['RR','RL']:
 for w in [2,4,6,8]:
  row=D[(D.architecture==ar)&(D.parameter=='wT')&(D.parameter_value_mm==w)].iloc[0]
  rom[ar,w]=readcsv(OLD/'data/source_paths'/(row.case_id+'.csv'))
  name=f'{ar}_T{w}_B8_F_A050_MN'
  fem[ar,w]=readcsv(FE/'extracted'/(name+'.csv'))
  geom[ar,w]=readjson(FE/'extracted'/(name+'.json'))
  shapes[ar,w]=readjson(FE/'extracted'/(name+'_shapes.json'))
  d=fem[ar,w];meta=geom[ar,w]['meta'];assert meta['completed'] and not meta['has_error'] and d.time.iloc[-1]>=13
  src=Path(meta['source']);source(src)
  assert hashlib.sha256(source(src).read_bytes()).hexdigest()==meta['source_sha256']
  mask=(d.U>1)&(d.ALLIE.abs()>d.ALLIE.abs().max()*1e-5)
  q=dict(case=f'{ar}_T{w}_B8',completed=True,frames=len(d),element=meta['element'],Tload_s=meta['Tload'],Thold_s=meta['Thold'],max_KE_IE=float((d.ALLKE.abs()/d.ALLIE.abs())[mask].max()),p95_KE_IE=float((d.ALLKE.abs()/d.ALLIE.abs())[mask].quantile(.95)),max_AE_IE=float((d.ALLAE.abs()/d.ALLIE.abs())[mask].max()),mesh_converged=False,loading_rate_converged=False,ROM_force_conversion_N_per_native=fscale[ar])
  qa.append(q)
# New geometry check, retaining the same material and loading protocol.
keyjob='RL_T6p78125_B8_F_A050_MN'
keymeta=readjson(ROOT/'FEM_key_case/extracted'/(keyjob+'.json'))
keyfem=readcsv(ROOT/'FEM_key_case/extracted'/(keyjob+'.csv'))
keyshapes=readjson(ROOT/'FEM_key_case/extracted'/(keyjob+'_shapes.json'))
assert keymeta['meta']['completed'] and not keymeta['meta']['has_error'] and keyfem.time.iloc[-1]>=13
fem['RL',6.78125]=keyfem;geom['RL',6.78125]=keymeta;shapes['RL',6.78125]=keyshapes
source(ROOT/'FEM_key_case/registration.json');source(Path(keymeta['meta']['source']))
ratejob=keyjob+'_T24';ratefile=ROOT/'FEM_key_case_rate24/extracted'/(ratejob+'.csv')
ratefem=readcsv(ratefile) if ratefile.exists() else None
if ratefem is not None:
 ratemeta=readjson(ratefile.with_suffix('.json'));assert ratemeta['meta']['completed'] and ratefem.time.iloc[-1]>=26
 source(ROOT/'FEM_key_case_rate24/registration.json');source(Path(ratemeta['meta']['source']))
for case,d in [('RL_T6p78125_B8_T12',keyfem)]+([('RL_T6p78125_B8_T24',ratefem)] if ratefem is not None else []):
 mask=(d.U>1)&(d.ALLIE.abs()>d.ALLIE.abs().max()*1e-5)
 qa.append(dict(case=case,completed=True,frames=len(d),element='CPS4',Tload_s=24 if case.endswith('24') else 12,Thold_s=2 if case.endswith('24') else 1,max_KE_IE=float((d.ALLKE.abs()/d.ALLIE.abs())[mask].max()),p95_KE_IE=float((d.ALLKE.abs()/d.ALLIE.abs())[mask].quantile(.95)),max_AE_IE=float((d.ALLAE.abs()/d.ALLIE.abs())[mask].max()),mesh_converged=False,loading_rate_converged=False,ROM_force_conversion_N_per_native=fscale['RL']))
def release_record(d):
 result={}
 for slit in [1,2]:
  c=d[f'contact{slit}_norm'].values
  ids=[j for j in range(2,len(d)-3) if c[j-1]>1e-8 and np.all(c[j:j+3]<1e-8) and np.max(c[:j])>.005 and d.U.iloc[j]>1]
  if not ids:result[str(slit)]=None;continue
  j=ids[0];row=d.iloc[j-1]
  result[str(slit)]=dict(last_contact_U_mm=float(row.U),first_zero_U_mm=float(d.U.iloc[j]),last_contact_F_N=float(row.F),x1=float(row.x1),x2=float(row.x2))
 if result['1'] and result['2']:result['last_contact_force_change_percent']=100*(result['2']['last_contact_F_N']/result['1']['last_contact_F_N']-1)
 return result
keyresults={case:release_record(d) for case,d in [('wT6.78125_T12',keyfem),('wT8_T12',fem['RL',8])]+([('wT6.78125_T24',ratefem)] if ratefem is not None else [])}
keyresults['definition']='Last saved positive-contact frame before three consecutive zero-contact frames (threshold 1e-8 N), after contact has been established. These are dynamic pre-release levels, not the ROM fold forces.'
(DATA/'key_FEM_results.json').write_text(json.dumps(keyresults,indent=2))
# Dedicated preserved examples and physical-force/experimental records.
rr2=rom['RR',2];rl8=rom['RL',8]
recov=readcsv(REV/'recovery_complete_effect_sizes.csv')
recovery_paths={w:readcsv(REV/('RL_T6p78125_B8.csv' if w<7 else 'RL_T8_B8.csv')) for w in [6.78125,8.]}
means=readcsv(REV/'specimen5_means_recomputed.csv');exp3=readcsv(REV/'Sample3_Machine_PU.csv');exp5=readcsv(REV/'Sample5_Machine_PU.csv');marks=readcsv(REV/'verified_marker_observations.csv')
mu=readcsv(SECT/'Data/mu_release_same_metric.csv');interaction=readcsv(BASE/'interaction.csv');stages=readcsv(N5/'stage_extension_states.csv');n5reg=readjson(N5/'model_registration.json')
# Same-event kinematic identity, computed only from stored states.
pair=rl8[(rl8.U-11.903875479527349).abs()<1e-7]
assert len(pair)==2
m=models['RL'];nodepairs=[]
for _,r in pair.iterrows():
 q=np.fromstring(r.q,sep=';');n={k:v*m.S for k,v in m.geometry(q,r.U)[3].items()};nodepairs.append(n)
 assert np.max(abs(m.observables(q)[0]-[r.x1,r.x2]))<1e-8
root0=(nodepairs[0]['S1m']+nodepairs[0]['S1p'])/2;root1=(nodepairs[1]['S1m']+nodepairs[1]['S1p'])/2
mouth0=(nodepairs[0]['R1']+nodepairs[0]['R2'])/2;mouth1=(nodepairs[1]['R1']+nodepairs[1]['R2'])/2
droot=float(root1[0]-root0[0]);dmouth=float(mouth1[0]-mouth0[0]);dlever=dmouth-droot
mechanism=dict(case='RL_T8_B8',U_mm=float(pair.U.iloc[0]),trigger='upper contact release OC -> OO',tracked_slit=1,delta_x_mouth_mm=dmouth,delta_x_model_root_mm=droot,delta_x_relative_lip_mm=dlever,root_translation_fraction=droot/dmouth,delta_A1=float(pair.A1.iloc[1]-pair.A1.iloc[0]),identity_residual_mm=dmouth-droot-dlever,interpretation='kinematic decomposition; not a partition of energy or proof of a local S1 instability')
(DATA/'return_decomposition.json').write_text(json.dumps(mechanism,indent=2))
pd.DataFrame(qa).to_csv(DATA/'FEM_quality_and_scope.csv',index=False)
plt.rcParams.update({'font.family':'Arial','font.size':9,'axes.labelsize':9,'axes.titlesize':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'stix','legend.frameon':False})
INK='#253d4a';BLUE='#20788a';PURPLE='#a34d72';ORANGE='#cb831a';GRAY='#81888e';COL=[BLUE,PURPLE]
pdf=PdfPages(ROOT/'Mechanisms_geometry_and_FEM.pdf');figure_names=[]
def save(fig,name):
 for ext in ['png','svg']:fig.savefig(FIG/(name+'.'+ext),dpi=240,facecolor='white')
 pdf.savefig(fig,facecolor='white');figure_names.append(name);plt.close(fig)
def title(ax,label,text):ax.set_title(label+'  '+text,loc='left',weight='bold',pad=10)
def dim(ax,a,b,label,offset=(0,0),color=INK,fs=8):
 ax.annotate('',b,a,arrowprops=dict(arrowstyle='<->',lw=.7,color=color));c=(np.array(a)+np.array(b))/2+offset;ax.text(*c,label,ha='center',va='center',fontsize=fs,color=color,bbox=dict(fc='white',ec='none',pad=.1))
def outline(ax,ar,w=8,pos=None,color=INK,lw=.6,alpha=1):
 g=geom[ar,w]['geometry'];xy=np.array(g['X'] if pos is None else pos);lookup={n:xy[j] for j,n in enumerate(g['labels'])};segs=[np.array([lookup[a],lookup[b]]) for a,b in g['boundary']];ax.add_collection(LineCollection(segs,colors=color,linewidths=lw,alpha=alpha));return lookup
# 01 Physical geometry and observables.
fig=plt.figure(figsize=(12,8.4));gs=fig.add_gridspec(2,3,left=.055,right=.965,bottom=.10,top=.87,wspace=.33,hspace=.38)
fig.text(.055,.957,'Geometry and the quantities measured',fontsize=17,weight='bold');fig.text(.055,.917,'Profiles retain the actual two-slit mesh geometry; transverse sections define the out-of-plane depth.',fontsize=10)
for j,ar in enumerate(['RR','RL']):
 ax=fig.add_subplot(gs[0,j]);lookup=outline(ax,ar)
 ax.set_aspect('equal');ax.set_xlim(0,49);ax.set_ylim(14,151);ax.axis('off');title(ax,chr(97+j),ar+'  two-slit reference')
 for i in [1,2]:
  ref=geom[ar,8]['ref'][str(i)];x,y=ref['mouth_center'];ax.scatter(x,y,c=COL[i-1],s=16);ax.annotate('S'+str(i),(x,y),xytext=(-13,8),textcoords='offset points',fontsize=9,color=COL[i-1])
 for y,xc,lab in [(22.5,21.2079182,r'$w_B=8$'),(137.5,18,r'$w_T=8$')]:dim(ax,(xc-4,y),(xc+4,y),lab,(13,0))
 dim(ax,(4,25),(4,135),'',(0,0));ax.text(1.5,80,r'$L=110$',rotation=90,ha='center',va='center',fontsize=8)
 dim(ax,(43,20),(43,140),'',(0,0));ax.text(46,80,r'$H=120$',rotation=90,ha='center',va='center',fontsize=8)
 ax.plot([12,32],[20,20],c=INK,lw=1.3);ax.plot([9,28],[140,140],c=INK,lw=1.3)
 ax.annotate(r'$U,P$',(18,140),(18,149),ha='center',arrowprops=dict(arrowstyle='->',color=INK),fontsize=9)
 y2=geom[ar,8]['ref']['2']['mouth_center'][1]-25
 ax.text(24,40,r'$y_1=36.67$',ha='center',fontsize=8);ax.text(24,112,r'$y_2=$'+f'{y2:.1f}',ha='center',fontsize=8)
 ax.plot([8,31],[25,25],c=GRAY,lw=.6,ls=':');ax.text(29,28,'y=0',fontsize=7)
 ax.text(23,10,'Dimensions in mm; neck length 5 mm',ha='center',fontsize=7.5)
ax=fig.add_subplot(gs[0,2]);title(ax,'c','Five-slit position sweep')
ax.add_patch(Rectangle((-5,0),10,80,fc='#eef2f3',ec=INK,lw=.9))
ys=[16,35.2,40,59.2,64]
for i,y in enumerate(ys):
 sg=1 if i%2==0 else -1;xout=sg*5;xin=-sg*3.8;ax.plot([xout,xin],[y,y],color='white',lw=3);ax.plot([xout,xin],[y,y],c=COL[i%2],lw=.9);ax.text(sg*8,y,'S'+str(i+1),ha='left' if sg>0 else 'right',fontsize=9)
 ax.plot([-5,5],[0,0],c=INK,lw=2);ax.plot([-5,5],[80,80],c=INK,lw=2)
dim(ax,(20,0),(20,80),r'$L=80$',(5,0));dim(ax,(-20,0),(-20,35.2),r'$y_2$',(-2,0));dim(ax,(-5,-6),(5,-6),r'$W=10$',(0,-3))
ax.text(0,88,'RLRLR',ha='center',weight='bold');ax.set(xlim=(-30,35),ylim=(-15,93),aspect='equal');ax.axis('off')
ax=fig.add_subplot(gs[1,0]);title(ax,'d','Transverse sections at marked regions');ax.axis('off');ax.set(xlim=(0,12),ylim=(0,9))
for y,ww,tt,lab in [(7.5,10,1,'Body'),(4.5,8,1,'Upper / lower neck')]:
 ax.add_patch(Rectangle((1,y),ww,tt,fc='#e7eef1',ec=INK,lw=.8));dim(ax,(1,y-.4),(1+ww,y-.4),r'$W$' if ww==10 else r'$w_T$ or $w_B$',(0,-.1));ax.text(1,y+1.25,lab,fontsize=9);dim(ax,(1+ww+.5,y),(1+ww+.5,y+tt),r'$t$',(.4,0))
ax.text(1,2.4,'Two-slit FEM: plane stress, t = 1 mm',fontsize=9);ax.text(1,1.55,'Five-slit family: W = 10 mm, t = 16 mm',fontsize=9);ax.text(1,.7,'Section bending: I = t w^3 / 12',fontsize=10,color=BLUE)
ax=fig.add_subplot(gs[1,1]);title(ax,'e','Slit mouth and root detail');ax.axis('off');ax.set(xlim=(-1,11),ylim=(-4,6),aspect='equal')
ax.add_patch(Polygon([[0,0],[8.5,-.65],[8.5,-3],[0,-3]],fc='#e7eef1',ec=INK));ax.add_patch(Polygon([[0,.3],[8.5,.65],[8.5,3],[0,3]],fc='#e7eef1',ec=INK))
ax.scatter([8.5,8.5],[.65,-.65],s=24,c=BLUE);ax.scatter([0],[.15],s=24,c=PURPLE)
ax.text(8.75,.6,r'$R_i^+$',fontsize=10);ax.text(8.75,-.8,r'$R_i^-$',fontsize=10);ax.text(-.5,1,'root',fontsize=9,color=PURPLE)
dim(ax,(0,4),(8.5,4),r'$d_i$',(0,.6));dim(ax,(9.9,-.65),(9.9,.65),r'$g_{i0}$',(0,1.3));ax.text(4.3,-3.7,'Schematic detail; gap enlarged',ha='center',fontsize=8)
ax=fig.add_subplot(gs[1,2]);title(ax,'f','Fixed material observers');ax.axis('off')
texts=[r'$x_i=[u_x(R_i^-)+u_x(R_i^+)]/2$',r'$g_i=|R_i^+-R_i^-|$',r'$A_i=(g_i-g_{i0})/d_i$','x: translation of the mouth pair','g: separation within that pair','A: excess gap relative to slit depth','R / L: reference mouth side','FEM node pairs remain fixed in time']
for k,t in enumerate(texts):ax.text(0,.95-k*.115,t,fontsize=11 if k<3 else 9.5,va='top',color=INK)
fig.text(.055,.042,'The two-slit RR and RL families have different upper-slit heights and separately identified local laws. The five-slit core has no terminal necks.',fontsize=8.7)
save(fig,'01_Geometry_and_variable_definitions')
# 02 Mechanism: stability, interaction, exact finite kinematics, retained-contact history.
fig,axs=plt.subplots(3,2,figsize=(12,10.2));fig.subplots_adjust(left=.085,right=.96,bottom=.10,top=.89,wspace=.34,hspace=.61)
fig.text(.085,.958,'Opening, interaction and return have distinct mechanical tests',fontsize=16,weight='bold')
ax=axs[0,0];title(ax,'a','A released motion can change stability');xx=np.arange(3)
ax.bar(xx-.17,mu.mu_old_mm_minus2*1e5,width=.32,color=GRAY,label='Old contact constraints');ax.bar(xx+.17,mu.mu_released_mm_minus2*1e5,width=.32,color=PURPLE,label='After release');ax.axhline(0,c=INK,lw=.6);ax.set_xticks(xx,['RR S1','RL S1','RL S2']);ax.set_ylabel(r'$10^5\mu$ (mm$^{-2}$)');ax.legend(fontsize=8)
ax=axs[0,1];title(ax,'b','How lower opening loads the upper contact')
b=interaction[(interaction.U_mm==6)&(interaction.wB==8)&(interaction.wT.isin([3,5]))].sort_values(['family','wT'])
assert len(b)==4
x=np.arange(4);ax.bar(x-.22,b.frozen_lower*1e4,.22,label='Further shortening',color=GRAY);ax.bar(x,b.induced*1e4,.22,label='Lower opening',color=BLUE);ax.bar(x+.22,b.total*1e4,.22,label='Total',color=PURPLE);ax.axhline(0,c=INK,lw=.6);ax.set_xticks(x,[f'{r.family}\nwT={r.wT:g}' for r in b.itertuples()]);ax.set_ylabel(r'$10^4\,dp_2/dU$ (model units/mm)');ax.legend(fontsize=7.5,ncol=1,loc='upper right')
ax=axs[1,0];title(ax,'c','RL lower mouth during upper-slit release')
for k,n in enumerate(nodepairs):
 col=GRAY if k==0 else PURPLE
 for a,bn in [('S1m','R1'),('S1p','R2')]:ax.plot([n[a][0],n[bn][0]],[n[a][1],n[bn][1]],c=col,lw=2,marker='o',ms=3)
 ax.scatter(*((n['R1']+n['R2'])/2),c=col,s=35,label='Before' if k==0 else 'After')
ax.annotate('',mouth1,mouth0,arrowprops=dict(arrowstyle='->',color=PURPLE,lw=1.4));ax.annotate('root mean',root1,xytext=(39,62.8),arrowprops=dict(arrowstyle='-',lw=.6),fontsize=8)
ax.set(xlabel='x coordinate (mm)',ylabel='y coordinate (mm)',aspect='equal');ax.legend(fontsize=8);ax.text(.01,-.29,'Same U = 11.904 mm; upper contact OC -> OO',transform=ax.transAxes,fontsize=8.6)
ax=axs[1,1];title(ax,'d','Translation does not measure aperture')
ax.bar([0,1,2],[droot,dlever,dmouth],color=[GRAY,ORANGE,PURPLE]);ax.axhline(0,c=INK,lw=.6);ax.set_xticks([0,1,2],['Model root','Lip relative\nto root','Mouth total']);ax.set_ylabel('Horizontal increment (mm)')
for j,v in enumerate([droot,dlever,dmouth]):ax.text(j,v-.13,f'{v:.3f}',ha='center',va='top',fontsize=9)
ax.set_ylim(-4.2,.75);ax.text(.03,.90,r'$\Delta A_1=+0.193$; lower slit stays open',transform=ax.transAxes,fontsize=9,color=BLUE)
ax=axs[2,0];title(ax,'e','A retained contact locates the later event')
for yy,col in zip([34.8,35.2,36.0],[GRAY,BLUE,PURPLE]):
 s=stages[(stages.y2_mm==yy)&(stages.step_mm==.0625)&(stages.chart=='CCOOC')];ax.plot(s.U_mm,s.p2*1e4,c=col,label=f'y2 = {yy:g} mm')
ax.axhline(0,c=INK,lw=.6);ax.set(xlabel='Shortening U (mm)',ylabel=r'$10^4 p_2$ (model units)');ax.legend(fontsize=8)
ax=axs[2,1];title(ax,'f','Geometry sets the interval before return');dd=D[D.panel=='a']
for key,marker,col,lab,size in [('first_snap_U_mm','s',ORANGE,'First snap',38),('first_opening_U_mm','x',BLUE,'First opening',18),('first_snap_back_U_mm','o',PURPLE,'S3 return',24)]:
 ax.plot(dd.parameter_value_mm,dd[key],lw=.7,c=col);ax.scatter(dd.parameter_value_mm,dd[key],marker=marker,s=size,c=col if marker=='x' else None,facecolors='none' if marker!='x' else None,edgecolors=col if marker!='x' else None,label=lab,zorder=4)
ax.set(xlabel='S2 height y2 (mm)',ylabel='Event shortening U (mm)');ax.legend(fontsize=8)
fig.text(.085,.046,'p2 is the contact moment holding S2 closed. Its zero locates release; the newly allowed energy curvature tests local stability.',fontsize=9)
fig.text(.085,.020,'The root / lip split is a kinematic identity, not an energy partition. These panels do not resolve a unique dynamic landing.',fontsize=8.8)
save(fig,'02_Mechanism_from_contact_to_return')
# Same-axes continuum checks: actual FEM outline + both mouth displacement + gap + force.
metrics=[]
def feplate(ar,widths,number):
 fig,axs=plt.subplots(2,4,figsize=(13,6.9),gridspec_kw={'width_ratios':[.65,1.15,1.15,1.05]});fig.subplots_adjust(left=.05,right=.976,bottom=.19,top=.86,wspace=.45,hspace=.58)
 fig.text(.05,.955,f'{ar} geometry checks with archived continuum FEM',fontsize=17,weight='bold');fig.text(.05,.91,'Solid curves: existing reduced model. Open symbols: saved CPS4 FEM frames. No parameter refitting.',fontsize=10)
 for row,w in enumerate(widths):
  d=fem[ar,w];r=rom[ar,w];g=geom[ar,w];ax=axs[row,0]
  # States surround the strongest upper-opening increment, or show initial / final if S2 remains closed.
  if d.A2.max()>.3:
   ix=int(np.flatnonzero(d.A2.values>.05)[0]);ue=float(d.U.iloc[ix]);targets=[max(0,ue-.5),min(24.2,ue+.5)]
  else:targets=[0,20]
  for k,tar in enumerate(targets):
   sh=min(shapes[ar,w],key=lambda z:abs(z['U']-tar));outline(ax,ar,w,sh['pos'],color=[GRAY,PURPLE][k],lw=.65);ax.text(.01,-.025-k*.09,f'U={sh["U"]:.2f}',transform=ax.transAxes,va='top',fontsize=8,color=[GRAY,PURPLE][k])
  ax.set(xlim=(-6,62),ylim=(15,144),aspect='equal');ax.axis('off');title(ax,chr(97+row*4),f'wT={w}, wB=8 mm')
  for col,keys,ylabel in [(1,['x1','x2'],'Mouth displacement (mm)'),(2,['A1','A2'],'Excess aperture A')]:
   ax=axs[row,col];title(ax,chr(97+row*4+col),'Same fixed mouth pairs')
   for i,key in enumerate(keys):
    ax.plot(r.U,r[key],c=COL[i],lw=1.2,label='S'+str(i+1));ax.plot(d.U,d[key],c=COL[i],alpha=.25,lw=.55);ax.plot(d.U.iloc[::8],d[key].iloc[::8],ls='',marker='o' if i==0 else 's',mfc='none',mec=COL[i],ms=3.2,mew=.65)
   ax.axhline(0,c=GRAY,lw=.5);ax.set(xlabel='Shortening U (mm)',ylabel=ylabel,xlim=(0,24.5));ax.legend(fontsize=8)
  ax=axs[row,3];title(ax,chr(100+row*4),'Axial reaction at unit depth');ax.plot(r.U,r.reaction_model*fscale[ar],c=INK,lw=1.2,label='Reduced model');ax.plot(d.U,d.F,c=ORANGE,lw=.6,alpha=.6);ax.plot(d.U.iloc[::8],d.F.iloc[::8],ls='',marker='o',ms=3.1,mfc='none',mec=ORANGE,mew=.65,label='FEM');ax.set(xlabel='Shortening U (mm)',ylabel='P (N), t = 1 mm',xlim=(0,24.5));ax.legend(fontsize=7.8)
 fig.text(.05,.075,'FEM: 12-s loading + 1-s hold, implicit dynamics, full-integration CPS4. Snap transients and discrepancies remain visible.',fontsize=9)
 fig.text(.05,.046,'Local laws were previously identified within each family; RL 8/8 is a calibration case. These comparisons are not independent validation of every threshold.',fontsize=8.7)
 fig.text(.05,.019,'Model force uses the fixed small-strain modulus conversion Eref / Emodel at t = 1 mm; it is not rescaled to fit the FEM force.',fontsize=8.7)
 save(fig,f'{number:02d}_{ar}_model_and_FEM_same_axes')
feplate('RR',[2,8],3);feplate('RL',[4,8],4)
# 05 Force drop / recovery / mean force, with independent specimens.
fig,axs=plt.subplots(2,3,figsize=(13,8.1));fig.subplots_adjust(left=.065,right=.967,bottom=.13,top=.88,wspace=.40,hspace=.53)
fig.text(.065,.956,'A return, a force drop and decreasing stage forces answer different questions',fontsize=15,weight='bold')
for k,w in enumerate([6.78125,8.]):
 r=recovery_paths[w];e=recov[np.isclose(recov.wT_mm,w)].iloc[0];col=[BLUE,PURPLE][k]
 ax=axs[0,0];ax.plot(r.U,r.reaction_model/e.P2_pre,c=col,label=f'wT = {w:g} mm');ax.scatter([e.U2_mm,e.U3_mm],[1,e.P3_pre/e.P2_pre],c=col,s=20)
 ax=axs[0,1];ax.plot(r.U,r.x2,c=col,label=f'wT = {w:g} mm')
 ax=axs[0,2];vals=np.array([e.D2,e.C2,e.P3_pre-e.P2_pre])/e.P2_pre*100;ax.bar(np.arange(3)+(k-.5)*.32,vals,width=.32,color=col,label=f'{w:g} mm')
for ax in axs[0]:ax.axhline(0,c=GRAY,lw=.5)
title(axs[0,0],'a','Same itinerary, opposite pre-event trends');axs[0,0].set(xlabel='Shortening U (mm)',ylabel=r'$P/P_2^-$');axs[0,0].legend(fontsize=8);axs[0,0].text(.03,.29,'Later pre-event change: +6.39% / -9.80%',transform=axs[0,0].transAxes,fontsize=8.6)
# Force differences are shown on the same normalized P-U curve.
e=recov[np.isclose(recov.wT_mm,6.78125)].iloc[0];ax=axs[0,0]
post=e.P2_post/e.P2_pre;later=e.P3_pre/e.P2_pre
ax.annotate('',(5,1),(5,post),arrowprops=dict(arrowstyle='<->',color=BLUE,lw=.8));ax.text(5.5,1.025,r'$D_2$',color=BLUE,fontsize=9)
ax.hlines(post,e.U2_mm,20,color=BLUE,lw=.55,ls=':');ax.hlines(later,18,e.U3_mm,color=BLUE,lw=.55,ls=':')
ax.annotate('',(19,later),(19,post),arrowprops=dict(arrowstyle='<->',color=BLUE,lw=.8));ax.text(17.4,.985,r'$C_2$',color=BLUE,fontsize=9)
title(axs[0,1],'b','Both retain upper-mouth return');axs[0,1].set(xlabel='Shortening U (mm)',ylabel='Upper-mouth x2 (mm)');axs[0,1].legend(fontsize=8)
title(axs[0,2],'c','Loss and recovery');axs[0,2].set_xticks([0,1,2],[r'$D_2$',r'$C_2$',r'$C_2-D_2$']);axs[0,2].set_ylabel(r'Percent of preceding $P_2^-$');axs[0,2].legend(fontsize=8)
# Column names are preserved in source extracts; machine files have Ujaw_mm/P_global_N.
print('EXPERIMENT_COLUMNS',list(exp3),list(exp5))
def expcols(d):
 u=next(k for k in ['Ujaw_mm','U_mm','jaw_travel_mm','displacement_mm'] if k in d)
 p=next(k for k in ['P_global_N','P_N','force_N','force'] if k in d)
 return u,p
u,p=expcols(exp3);ax=axs[1,0];title(ax,'d','Specimen 3: drop and marker reversal');ax.plot(exp3[u],exp3[p],c=INK,lw=.9);ax.set(xlabel='Jaw travel (mm)',ylabel='P (N)');ax2=ax.twinx();mm=marks[marks['sample']==3]
for obs,t in mm.groupby('observer'):
 ax2.errorbar(t.Ujaw_mm,t.marker_dx_mm,yerr=t.dx_bound_mm,fmt='o',c=PURPLE,ms=3,lw=.7,capsize=2,label=obs)
ax2.axhline(0,c=PURPLE,lw=.55,ls=':');ax2.set_ylabel('Ink-marker displacement (mm)',color=PURPLE,fontsize=8.5)
u,p=expcols(exp5);ax=axs[1,1];title(ax,'e','Specimen 5: decreasing stage means');ax.plot(exp5[u],exp5[p],c=INK,lw=.9)
for k,r in means.iterrows():
 ax.axvspan(r.U_start,r.U_end,color=COL[k%2],alpha=.10);ax.hlines(r.mean_N,r.U_start,r.U_end,color=[BLUE,PURPLE,ORANGE][k],lw=2);ax.text((r.U_start+r.U_end)/2,r.mean_N+.055,f'{r.mean_N:.3f} N',ha='center',fontsize=8,color=[BLUE,PURPLE,ORANGE][k])
ax.set(xlabel='Jaw travel (mm)',ylabel='P (N)')
ax=axs[1,2];title(ax,'f','Three definitions on P versus U');ax.axis('off')
t=[r'Event loss: $D_j=P_j^- - P_j^+$',r'Net recovery: $C_j=P_{j+1}^- - P_j^+$',r'Pre-event change: $P_{j+1}^- - P_j^-$'+'\n'+r'$=C_j-D_j$',r'Stage mean: $\bar P=\frac{1}{U_b-U_a}\int_{U_a}^{U_b}P\,dU$','A local drop alone does not determine','the next pre-event force or stage mean.']
for k,s in enumerate(t):ax.text(0,.96-.16*k,s,fontsize=10 if k<4 else 9,va='top')
fig.text(.065,.060,'Models (a-c), specimen 3 (d), and specimen 5 (e) provide separate evidence. Marker motion is not the mouth-pair displacement.',fontsize=9)
fig.text(.065,.030,'The measured stage windows and their internal force rises are retained. One specimen per layout does not establish repeatability.',fontsize=8.8)
save(fig,'05_Force_drop_recovery_and_experiments')
# 06 Parameter slices with actual FEM points, no replacement event definition.
fig,axs=plt.subplots(2,3,figsize=(12,7.1));fig.subplots_adjust(left=.07,right=.969,bottom=.20,top=.86,wspace=.33,hspace=.55)
fig.text(.07,.956,'Do the geometric trends survive a continuum check?',fontsize=17,weight='bold');fig.text(.07,.911,'All panels use U = 20 mm, lower neck wB = 8 mm, and unchanged family parameters.',fontsize=10)
for rr,ar in enumerate(['RR','RL']):
 dat=D[(D.architecture==ar)&(D.parameter=='wT')].sort_values('parameter_value_mm');rows=[]
 for _,z in dat.iterrows():
  r=readcsv(OLD/'data/source_paths'/(z.case_id+'.csv')).drop_duplicates('U',keep='last');rows.append([z.parameter_value_mm,*[np.interp(20,r.U,r[key]) for key in ['x1','A2','reaction_model']]])
 q=np.array(rows);q[:,3]*=fscale[ar]
 for cc,(key,label) in enumerate([('x1','Lower-mouth x1 (mm)'),('A2','Upper excess aperture A2'),('F','P (N), t = 1 mm')]):
  ax=axs[rr,cc];title(ax,chr(97+rr*3+cc),ar+'  '+['Transport','Upper opening','Force'][cc]);ax.plot(q[:,0],q[:,cc+1],c=INK,lw=1.15,label='Reduced model')
  for w in ([2,4,6,6.78125,8] if ar=='RL' else [2,4,6,8]):
   f=fem[ar,w].drop_duplicates('U',keep='last');fv=float(np.interp(20,f.U,f[key]));rv=float(q[np.isclose(q[:,0],w),cc+1][0]);ax.scatter(w,fv,marker='o',s=37,facecolors='white',edgecolors=ORANGE,lw=1.4,zorder=5)
   metrics.append(dict(architecture=ar,wT_mm=w,wB_mm=8,U_mm=20,observable=key,ROM=rv,FEM=fv,signed_error=rv-fv))
  ax.set(xlabel='Upper-neck width wT (mm)',ylabel=label,xticks=[2,4,6,8,10]);ax.axhline(0,c=GRAY,lw=.5)
fig.legend(handles=[Line2D([],[],c=INK,label='Reduced model'),Line2D([],[],marker='o',mfc='white',mec=ORANGE,ls='',label='CPS4 FEM')],ncol=2,loc='lower center',bbox_to_anchor=(.5,.062))
fig.text(.07,.028,'These shared observables avoid equating finite-gap thresholds with first contact release. Uncomputed FEM widths are left blank.',fontsize=9)
save(fig,'06_Geometry_trends_with_FEM_points')
# Key configurations: every five-slit y2 point and both Figure 4 neck geometries.
fig,axs=plt.subplots(2,5,figsize=(12,7.8));fig.subplots_adjust(left=.055,right=.97,bottom=.105,top=.86,wspace=.35,hspace=.36)
fig.text(.055,.954,'The cross-sections behind the key parameter points',fontsize=17,weight='bold')
fig.text(.055,.912,'Seven y2 designs in the five-slit map and both RL designs in the force-recovery comparison.',fontsize=10)
for j,(ax,yy) in enumerate(zip(axs.flat,[33.6,34.0,34.4,34.8,35.2,35.6,36.0])):
 ax.add_patch(Rectangle((-5,0),10,80,fc='#eef2f3',ec=INK,lw=.8))
 for i,y in enumerate([16,yy,40,59.2,64]):
  sg=1 if i%2==0 else -1;ax.plot([sg*5,-sg*3.8],[y,y],c='white',lw=3);ax.plot([sg*5,-sg*3.8],[y,y],c=PURPLE if i==1 else BLUE,lw=.7)
  if i==1:ax.annotate('S2',(sg*5,y),xytext=(-17,y),arrowprops=dict(arrowstyle='-',lw=.5),fontsize=8)
 ax.set(xlim=(-23,21),ylim=(-6,86),aspect='equal');ax.axis('off');title(ax,chr(97+j),f'y2 = {yy:g} mm')
 if j==0:dim(ax,(13,0),(13,80),'80',(3,0));dim(ax,(-5,-3),(5,-3),'10',(0,-2))
contour=readcsv(Path(r'F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-23_Dots_Boundaries_Snapback\Geometry\RL_max_width\Cross_section_contour_mm.csv'))
ax=axs.flat[7];outline(ax,'RL',6.78125)
ax.set(xlim=(5,43),ylim=(0,165),aspect='equal');ax.axis('off');title(ax,'h','RL wT = 6.78125 mm');ax.text(.02,-.035,'wB = 8 mm',transform=ax.transAxes,fontsize=8)
ax=axs.flat[8];outline(ax,'RL',8);ax.set(xlim=(5,43),ylim=(0,165),aspect='equal');ax.axis('off');title(ax,'i','RL wT = 8 mm');ax.text(.02,-.035,'wB = 8 mm',transform=ax.transAxes,fontsize=8)
ax=axs.flat[9];ax.axis('off');ax.text(0,.94,'Fixed geometry',weight='bold',fontsize=10)
for j,t in enumerate(['Five slits:','L = 80, W = 10 mm','t = 16 mm','y = [16, y2, 40, 59.2, 64]','RLRLR, core clamped','','RL pair:','L = 110, H = 120 mm','W = 10, neck length 5 mm','S1 / S2 at 36.67 / 77 mm']):ax.text(0,.83-j*.077,t,fontsize=8.5)
fig.text(.055,.050,'(a-g) Registered layout schematics; slit gaps enlarged. (h-i) Mesh-derived physical outlines; both share the same neck mapping used in FEM.',fontsize=8.7)
fig.text(.055,.023,'The 6.78125-mm RL geometry now has a completed continuum FEM check. The seven five-slit layouts remain model predictions.',fontsize=8.7)
save(fig,'07_Key_geometry_sections')

# 08 The Figure 4 counterexample is tested without refitting.
fig,axs=plt.subplots(2,3,figsize=(12.5,8.0));fig.subplots_adjust(left=.075,right=.968,bottom=.17,top=.86,wspace=.36,hspace=.48)
fig.text(.075,.958,'The critical RL prediction tested against new continuum FEM',fontsize=16,weight='bold')
fig.text(.075,.912,'wB = 8 mm; fixed local laws and material. Lines: model. Open circles: 12-s FEM. Dots: 24-s FEM where available.',fontsize=9)
for rr,w in enumerate([6.78125,8.]):
 r=recovery_paths[w];d=fem['RL',w]
 for cc,kind in enumerate(['F','x','A']):
  ax=axs[rr,cc];title(ax,chr(97+rr*3+cc),f'wT = {w:g} mm  '+dict(F='Force',x='Mouth motion',A='Aperture')[kind])
  keys=['reaction_model'] if kind=='F' else ['x1','x2'] if kind=='x' else ['A1','A2']
  for i,k in enumerate(keys):
   col=INK if kind=='F' else COL[i];fkey='F' if kind=='F' else k
   ax.plot(r.U,r[k]*(fscale['RL'] if kind=='F' else 1),c=col,lw=1.3,label='Model' if kind=='F' else 'S'+str(i+1))
   ax.plot(d.U,d[fkey],c=col,alpha=.3,lw=.5);ax.plot(d.U.iloc[::7],d[fkey].iloc[::7],ls='',marker='o',mfc='none',mec=ORANGE if kind=='F' else col,ms=3,mew=.65)
   if w<7 and ratefem is not None:ax.plot(ratefem.U.iloc[::14],ratefem[fkey].iloc[::14],ls='',marker='.',c=ORANGE if kind=='F' else col,ms=2.3)
  ax.set(xlabel='Shortening U (mm)',ylabel=dict(F='P (N), t = 1 mm',x='Mean-mouth displacement (mm)',A='Excess aperture A')[kind],xlim=(0,24.5));ax.axhline(0,c=GRAY,lw=.5);ax.legend(fontsize=8)
fig.text(.075,.085,'Both FEM geometries develop upper opening and return. The new 6.78125-mm run does not reproduce the rising later pre-event force predicted by the model.',fontsize=9)
fig.text(.075,.050,'FEM preserves dynamic oscillations. Contact release, rapid visible opening, and the first ROM interior fold are distinct events.',fontsize=9)
fig.text(.075,.023,'RL 8/8 was used for model identification. New-width and loading-rate checks do not constitute mesh-converged equilibrium validation.',fontsize=8.7)
save(fig,'08_Key_RL_prediction_and_FEM')
# 09 Explicit contact and inertia evidence for the new width.
fig,axs=plt.subplots(2,2,figsize=(11.5,7.9));fig.subplots_adjust(left=.08,right=.965,bottom=.17,top=.86,wspace=.30,hspace=.46)
fig.text(.08,.957,'What the key FEM calculation does and does not verify',fontsize=16,weight='bold')
fig.text(.08,.913,'Same physical mouth points and nodal contact extraction; unfiltered transient response retained.',fontsize=10)
datasets=[('12 s',keyfem,ORANGE)]+([('24 s',ratefem,BLUE)] if ratefem is not None else [])
for name,d,col in datasets:
 ax=axs[0,0];ax.plot(d.U,d.contact2_norm,c=col,lw=1,label=name)
 ax=axs[0,1];mask=(d.U>1)&(d.ALLIE.abs()>d.ALLIE.abs().max()*1e-5);ax.plot(d.U[mask],(d.ALLKE.abs()/d.ALLIE.abs())[mask],c=col,lw=.7,label=name)
 ax=axs[1,0];rr=release_record(d);vals=[rr[str(i)]['last_contact_F_N'] for i in [1,2]];ax.plot([1,2],vals,'o-',c=col,label=name);ax.text(.48,.80 if name=='12 s' else .67, name+': '+f'{rr["last_contact_force_change_percent"]:+.2f}%',transform=ax.transAxes,fontsize=9,color=col)
ax=axs[0,0];title(ax,'a','Upper-contact force reaches zero');ax.set(xlabel='Shortening U (mm)',ylabel='Upper-lip contact force norm (N)');ax.legend(fontsize=8)
ax=axs[0,1];title(ax,'b','Inertia remains visible during snapping');ax.set(xlabel='Shortening U (mm)',ylabel='ALLKE / |ALLIE|');ax.legend(fontsize=8)
ax=axs[1,0];title(ax,'c','Last-contact frame force levels');ax.set(xticks=[1,2],xticklabels=['Before S1 release','Before S2 release'],ylabel='P (N)',xlim=(.8,2.2));ax.legend(fontsize=8)
ax=axs[1,1];title(ax,'d','Interpretation of the check');ax.axis('off')
lines=['Upper opening and mouth return: observed.','Rising later pre-event force: not reproduced.','Release is bracketed by saved contact frames.','The ROM fold is a different first event.','One mesh: mesh sensitivity remains untested.','Dynamic ratios do not certify equilibrium.']
for i,t in enumerate(lines):ax.text(0,.96-.15*i,t,fontsize=10,va='top',color=INK)
fig.text(.08,.087,'Panel c compares the last positive-contact frames before three successive zero-contact frames (threshold 10^-8 N).',fontsize=9)
fig.text(.08,.053,'These dynamic pre-release forces are not substituted for the equilibrium fold-to-release comparison in the reduced model.',fontsize=9)
fig.text(.08,.021,'Ratios use U > 1 mm and |ALLIE| > 10^-5 of its peak. ALLAE is zero for these full-integration models; this does not prove mesh convergence.',fontsize=8.7)
save(fig,'09_FEM_contact_rate_and_scope')

pdf.close()
pd.DataFrame(metrics).to_csv(DATA/'ROM_FEM_U20_comparison.csv',index=False)
(DATA/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(DATA/'figure_index.json').write_text(json.dumps(figure_names,indent=2))
(DATA/'checks.json').write_text(json.dumps(dict(FEM_cases=len(qa),source_hashes_verified=True,force_modulus_MPa=Eref,force_conversion=fscale,kinematic_identity=mechanism,figure_count=len(figure_names)),indent=2))
print('FIGURES',figure_names);print('DECOMPOSITION',mechanism);print('FEM_SCOPE',pd.DataFrame(qa)[['case','max_KE_IE','p95_KE_IE','max_AE_IE']].to_string(index=False))
