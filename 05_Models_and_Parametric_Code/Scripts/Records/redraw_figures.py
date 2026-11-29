from pathlib import Path
import os, sys, json, hashlib, shutil
ROOT=Path(__file__).resolve().parents[1]
os.environ['MPLCONFIGDIR']=str(ROOT/'_tmp/mpl')
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.colors import ListedColormap, BoundaryNorm
from PIL import Image

BASE=Path('F:/CodexOutputs'); DAILY=BASE/'日常小问题'
VAL=DAILY/'Claude_Review_Implemented_20261112/Analysis/Validation_Energy/Data'
EXP=BASE/'MultiSlit_Experimental_Demo_and_Branches_20261028/Experiment/Data'
AS=DAILY/'Main_Figures_Logic_Rebuilt_20261109/Assets/main3_5'
INK='#243640'; GRAY='#72818B'; TEAL='#167D88'; PURPLE='#955194'; GOLD='#B47C1C'
COL={5:'#C16B2D',8:'#247F94',10:'#715099'}
SC={1:'#61727E',2:'#167D88',3:'#B04371',4:'#858585',5:'#665394'}
SITE={1:'#0072B2',2:'#D55E00',3:'#009E73',4:'#8B5CAC',5:'#CC79A7'}
plt.rcParams.update({'font.family':'Arial','font.size':8,'axes.labelsize':8,'axes.titlesize':8.5,
 'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.spines.top':False,
 'axes.spines.right':False,'axes.linewidth':.7,'pdf.fonttype':42,'svg.fonttype':'none',
 'mathtext.fontset':'stixsans','text.color':INK,'axes.labelcolor':INK,'savefig.facecolor':'white'})
manifest=[]; audits={}
def source(p,name=None):
 p=Path(p); data=p.read_bytes(); sha=hashlib.sha256(data).hexdigest()
 dest=ROOT/'Data'/(name or p.name)
 if dest.exists() and dest.read_bytes()!=data:dest=dest.with_name(sha[:8]+'_'+dest.name)
 if not dest.exists():dest.write_bytes(data)
 if not any(x['sha256']==sha and x['source']==str(p) for x in manifest):
  manifest.append({'source':str(p),'copy':str(dest.relative_to(ROOT)),'sha256':sha})
 return dest
def csv(p,name=None):return pd.read_csv(source(p,name))
def js(p,name=None):return json.loads(source(p,name).read_text(encoding='utf-8-sig'))
def ax(f,rect,title='',letter=''):
 a=f.add_axes(rect);a.tick_params(length=2.6,pad=2)
 if title:a.set_title((letter+'  ' if letter else '')+title,loc='left',pad=5,fontweight='bold')
 return a
def save(f,name):
 f.canvas.draw();r=f.canvas.get_renderer();out=[]
 from matplotlib.text import Text
 for t in f.findobj(Text):
  if not t.get_visible() or not t.get_text().strip():continue
  b=t.get_window_extent(r)
  if b.x0 < -2 or b.y0 < -2 or b.x1>f.bbox.width+2 or b.y1>f.bbox.height+2:out.append(t.get_text())
 for ext in ['png','pdf','svg']:f.savefig(ROOT/'Figures'/(name+'.'+ext),dpi=400)
 f.savefig(ROOT/'_tmp'/(name+'_preview.png'),dpi=145)
 audits[name]={'outside_text':out,'axes':len(f.axes),'size_inches':f.get_size_inches().tolist()}
 print(name,'outside',out,flush=True);plt.close(f)

def figure3_physical():
 f=plt.figure(figsize=(7.2,8.6));f.text(.04,.980,'Figure 3   End exchange changes the opening sequence',weight='bold',fontsize=11,va='top')
 f.text(.04,.950,'Both grips constrain rotation and transverse motion. TrBc / TcBr describe end geometry.',fontsize=8)
 # Replot archived reference boundaries at equal physical scale.
 srcdir=DAILY/'Claude_Review_Implemented_20261112/Figures/Fig3/Sources'
 for j,end in enumerate(['TrBc','TcBr']):
  d=csv(srcdir/f'EXP_RR_{end}_reference_boundary.csv')
  a=ax(f,[.06+j*.46,.882,.41,.045]);a.axis('off')
  seg=np.array([[[r.y1_mm,r.x1_mm],[r.y2_mm,r.x2_mm]] for r in d.itertuples()])
  a.add_collection(LineCollection(seg,colors=INK,lw=.55));a.autoscale();a.set_aspect('equal')
  a.set_title(end+'   bottom → top',fontsize=8,pad=2)
 heads=csv(Path('H:/OneDriveTemp/D2/Research/slide6/2026-10-3/Advanced_Science_Manuscript_2026-10-06/Data/Experiments/EXPERIMENT_FIGURE_CURVES_FULL.csv'))
 cases=['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']; bounds=[[(10,266),(279,536),(550,806)],[(19,274),(289,545),(559,815)]]
 rows=[]
 for j,case in enumerate(cases):
  top=.851-j*.192; la='abcd'[j];lb='efgh'[j]
  f.text(.042,top,la+'  '+case.replace('_','–'),weight='bold',fontsize=9)
  photo=Image.open(source(AS/f'M3_{la}_photos_{case}.png')).convert('RGB')
  for k,(left,right) in enumerate(bounds[j%2]):
   im=photo.crop((left,176 if j<2 else 179,right,555 if j<2 else 557))
   a=ax(f,[.045+k*.15,top-.164,.138,.145]);a.imshow(im);a.axis('off')
   a.set_title(r'$U/D_0=$'+str([0,.11,.30][k]),fontsize=7.5,pad=2)
  a=ax(f,[.61,top-.159,.35,.139],['Transfer to upper','Lower only','Lower only','Both openings persist'][j],lb)
  for i in [1,2]:
   for method in ['EXP','AN','FEM']:
    d=heads[(heads.figure==10)&(heads['case']=='EXP_'+case)&(heads.method==method)&(heads.observer==f'h{i}/D0')]
    assert len(d)>0;rows.append(d)
    a.plot(d.abscissa,d.value,color=TEAL if i==1 else SC[3],ls='--' if method=='FEM' else '-',
     lw=.65 if method=='EXP' else 1,marker='o' if method=='EXP' else None,ms=2.4,mfc='white',mew=.5,
     markevery=max(1,len(d)//16),alpha=.6 if method=='EXP' else 1)
  a.set(xlim=(0,.64),ylim=(-.06,.96),xticks=[0,.3,.6],yticks=[0,.4,.8],xlabel=r'$U/D_0$',ylabel=r'$h_i/D_0$')
  if j==0:
   for u,c in [(.116,SC[3]),(.192,GRAY)]:a.axvline(u,c=c,ls=':',lw=.7)
   a.text(.03,.96,'Transfer input: exp. 0.114–0.118; model 0.192',transform=a.transAxes,fontsize=6.4,va='top')
 f.legend([Line2D([],[],c=TEAL),Line2D([],[],c=SC[3]),Line2D([],[],c=INK,marker='o',mfc='white',ls=''),Line2D([],[],c=INK),Line2D([],[],c=INK,ls='--')],
  ['Lower head','Upper head','Experiment','Beam model','FEM'],loc='center',bbox_to_anchor=(.5,.050),ncol=5,frameon=False,handlelength=1.3,columnspacing=.8)
 f.text(.04,.016,'TrBc: rectangular top, crossbar bottom. TcBr: exchanged ends. Photos retain their source aspect ratios.',fontsize=7)
 pd.concat(rows).to_csv(ROOT/'Data/Figure3_head_curves_plotted.csv',index=False)
 save(f,'Figure3_a_h_physical_end_exchange')

def figure3_design():
 C=csv(DAILY/'Manuscript_Coherent_Reanalysis_20261109/Data/Normalized_Curves.csv')
 EV=csv(DAILY/'Manuscript_Coherent_Reanalysis_20261109/Data/Normalized_Events.csv')
 M=csv(DAILY/'Manuscript_Coherent_Reanalysis_20261109/Data/Normalized_Metrics.csv')
 D=csv(DAILY/'Sequence_Setup_and_Observable_Audit_20261107/Analysis/state_words_578.csv')
 assert len(D)==578 and len(EV)==19
 f=plt.figure(figsize=(7.2,8.7));f.text(.04,.982,'Figure 3 continued   What does neck width change?',fontsize=11,weight='bold',va='top')
 words=['00>10','00>01','00>10>01','00>10>11'];colors=['#C4DDD9','#D4A6BE','#3E6B8F','#DCA953']
 for j,fam in enumerate(['RR','RL']):
  a=ax(f,[.115+j*.46,.720,.30,.213],fam+'   289 designs','ij'[j])
  s=D[D.architecture==fam].copy();s['code']=s.word_0p05.map(dict(zip(words,range(4))))
  z=s.pivot(index='wT_mm',columns='wB_mm',values='code').sort_index().sort_index(axis=1).to_numpy()
  a.pcolormesh(np.arange(.175,1.026,.05),np.arange(.175,1.026,.05),z,cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,4.5),4),linewidth=.3,edgecolor='#eeeeee')
  a.scatter(.8,.8,marker='*',fc='white',ec=INK,s=75);a.set(xlabel=r'Lower width $w_B/W$',ylabel=r'Upper width $w_T/W$',xticks=[.2,.6,1],yticks=[.2,.6,1],aspect='equal')
 f.legend([Patch(fc=c) for c in colors],['Lower only','Upper only','Transfer lower → upper','Accumulation lower → both'],loc='center',bbox_to_anchor=(.5,.656),ncol=2,frameon=False)
 f.text(.07,.628,r'Opening detection: $A_i\geq0.05$; follow each path to $U=24.2$ mm. Star: $w_T=w_B=8$ mm.',fontsize=7.2)
 f.text(.04,.595,r'Width series below: fixed $w_T=10$ mm; vary $w_B=2$–$10$ mm',fontsize=9.5,weight='bold')
 f.text(.04,.574,r'Same RL core and local laws. $H=120$ mm; $W=10$ mm. Rectangular necks at both ends.',fontsize=7.7)
 def lines(a,w,x,y,ls='-',lw=1.15):
  for _,s in C[C.wB_mm==w].groupby('segment',sort=False):a.plot(s[x],s[y],c=COL.get(w,'#BEC7CC'),ls=ls,lw=lw)
 a=ax(f,[.11,.376,.835,.157],'Force along the loading history','k');a.axvspan(.1,24.2/120,color='#edf0f2')
 for w in [2,3,4,6,7,9,5,8,10]:lines(a,w,'u_U_over_H','sigma_hat',lw=1.2 if w in COL else .65)
 for w in COL:
  for r in EV[EV.wB_mm==w].itertuples():
   a.plot([r.u_U_over_H]*2,[r.sigma_before,r.sigma_after],':',c=COL[w],lw=.8)
   a.plot(r.u_U_over_H,r.sigma_before,'o',mfc='white',mec=COL[w],ms=3)
   a.plot(r.u_U_over_H,r.sigma_after,'o',c=COL[w],ms=2.7)
 a.set(xlim=(0,.205),ylim=(0,1.7),xlabel=r'Imposed shortening $U/H$',ylabel=r'$\hat\sigma=(P/P_0)(W/w_B)$',xticks=[0,.05,.10,.15,.20])
 a.legend([Line2D([],[],c=COL[w]) for w in COL]+[Line2D([],[],c='#BEC7CC')],['$w_B=5$ mm','8 mm','10 mm','Other widths'],loc='upper right',ncol=2,frameon=False)
 a.text(.99,.47,'Shading: common final interval',transform=a.transAxes,ha='right',fontsize=7)
 for j,side in enumerate(['lower','upper']):
  a=ax(f,[.11+j*.47,.178,.365,.116],side.capitalize()+' mean-mouth motion','l'+str(j+1));a.axhline(0,c='#b9c1c5',lw=.7)
  for w in COL:
   lines(a,w,'u_U_over_H','xi_'+side+'_over_H')
   for r in EV[EV.wB_mm==w].to_dict('records'):
    a.plot([r['u_U_over_H']]*2,[r['x_'+side+'_before_mm']/120,r['x_'+side+'_after_mm']/120],':',c=COL[w],lw=.8)
  a.set(xlim=(0,.205),xlabel=r'Imposed shortening $U/H$',ylabel=r'$x_'+str(j+1)+r'/H$',xticks=[0,.1,.2])
 a=ax(f,[.11,.052,.365,.066],'Final-interval fitted slope','m');a.axhline(0,c=GRAY,lw=.7)
 a.plot(M.rB,M.fit_sigma_slope,c='#BCC5CA',lw=.8)
 for r in M.itertuples():a.plot(r.rB,r.fit_sigma_slope,'o',ms=3.7,c=COL.get(r.wB_mm,GRAY))
 a.set(xlim=(.17,1.03),ylim=(-1.05,.45),xticks=[.2,.5,.8,1],yticks=[-1,0],xlabel=r'Lower-neck ratio $w_B/W$',ylabel=r'Fit slope')
 f.text(.58,.120,'2–4 mm: rising mean trend\n5 mm: 0.835% range / mean\n6–10 mm: falling mean trend',fontsize=8,va='top',linespacing=1.5)
 f.text(.58,.046,'OLS fit over U = 12–24.2 mm;\nnot an event drop or instantaneous tangent.',fontsize=7.2)
 save(f,'Figure3_i_m_width_controls')
 audits['width_checks']={'curves':int(C.wB_mm.nunique()),'events':len(EV),'map_samples':len(D),'slope_window_mm':[12,24.2],'slope_source_values':M[['wB_mm','fit_sigma_slope']].to_dict('records')}

def figure4_models():
 R=csv(VAL/'recovery_complete_effect_sizes.csv');EV=csv(VAL/'recovery_events.csv')
 f=plt.figure(figsize=(7.2,8.5));f.text(.045,.98,'Figure 4   Same sequence and return, different later forces',fontsize=11,weight='bold',va='top')
 f.text(.045,.952,r'Matched RL models: lower neck $w_B=8$ mm; only upper-neck width differs.',fontsize=8)
 a=ax(f,[.105,.678,.49,.224],'Read loss and net recovery on P–U','a')
 b=ax(f,[.728,.678,.235,.224],'Both upper mouths return','b')
 c=ax(f,[.12,.458,.42,.141],'Endpoint bookkeeping','c')
 c.axhline(1,c=GRAY,lw=.7)
 effects=[]
 for w,col in [(6.78125,TEAL),(8.,PURPLE)]:
  r=R[R.wT_mm==w].iloc[0];d=csv(Path(r.source));ee=EV[EV.wT_mm==w]
  denom=r.P2_pre
  a.plot(d.U,d.reaction_model/denom,c=col,lw=1.3,label=f'{w:g} mm')
  b.plot(d.U,d.x2,c=col,lw=1.3)
  for v in ee.itertuples():
   a.plot(v.U_mm,v.P_pre/denom,'o',mfc='white',mec=col,ms=3.5)
   a.plot(v.U_mm,v.P_post/denom,'o',c=col,ms=3)
  # Endpoint arrows at separated x positions; the axes remain true P–U coordinates.
  xx=5.1 if w==6.78125 else 7.4
  a.annotate('',(xx,r.P2_post/denom),(xx,1),arrowprops={'arrowstyle':'->','lw':1,'color':col})
  a.text(xx+.25,(1+r.P2_post/denom)/2,r'$D_2$',fontsize=8,color=col)
  a.plot([r.U2_mm,r.U3_mm],[r.P2_post/denom]*2,ls=':',c=col,lw=.7)
  xc=r.U3_mm-1.3
  a.annotate('',(xc,r.P3_pre/denom),(xc,r.P2_post/denom),arrowprops={'arrowstyle':'->','lw':.9,'color':col})
  a.text(xc-.5,(r.P3_pre+r.P2_post)/2/denom+(.015 if w==6.78125 else -.05),r'$C_2$',color=col,fontsize=8,ha='right')
  if w==6.78125:
   seg=d[(d.U>=r.U2_mm)&(d.U<=r.U3_mm)].copy()
   seg=seg[(seg.U>r.U2_mm)|(np.abs(seg.reaction_model-r.P2_post)<1e-10)]
   seg=seg[(seg.U<r.U3_mm)|(np.abs(seg.reaction_model-r.P3_pre)<1e-10)]
   mean=np.trapezoid(seg.reaction_model,seg.U)/(seg.U.iloc[-1]-seg.U.iloc[0])/denom
   a.fill_between(seg.U,0,seg.reaction_model/denom,color=col,alpha=.065,zorder=-5)
   a.plot([r.U2_mm,r.U3_mm],[mean,mean],c=GOLD,ls='--',lw=1)
  vals=[1,r.P2_post/denom,r.P3_pre/denom];c.plot(range(3),vals,'o-',c=col,lw=1.2,ms=3.5)
  c.text(2.04,vals[-1],f'{r.peak_difference_percent:+.2f}%',color=col,va='center',fontsize=9,weight='bold')
  effects.append({'wT_mm':w,'later_force_percent':r.peak_difference_percent,'C2_D2':r.C2_over_D2,'x2_return_mm':r.upper_dx2})
 a.set(xlim=(0,25),ylim=(0,1.16),xlabel=r'Imposed shortening $U$ (mm)',ylabel=r'Reaction $P/P_2^-$',xticks=[0,12,24]);a.legend(title=r'$w_T$',frameon=False,loc='lower right')
 b.axhline(0,c=GRAY,lw=.6);b.set(xlim=(0,25),ylim=(-17,15),xlabel=r'$U$ (mm)',ylabel=r'$x_2$ (mm)',xticks=[0,12,24],yticks=[-15,0,15])
 c.set(xlim=(-.1,2.75),ylim=(.88,1.09),xticks=[0,1,2],xticklabels=[r'$P_2^-$',r'$P_2^+$',r'$P_3^-$'],ylabel=r'Force / $P_2^-$')
 f.text(.625,.592,r'$D_2=P_2^- - P_2^+$'+'\n'+r'$C_2=P_3^- - P_2^+$'+'\n'+r'$P_3^- - P_2^-=C_2-D_2$',fontsize=9,va='top',linespacing=1.8)
 f.text(.625,.475,'Gold: mean of the shaded teal stage.\nArea / interval length, not an endpoint.',fontsize=7.2)
 f.text(.045,.631,'1 = lower release; 2 = OC fold; 3 = upper release. Open / filled circles: before / after events.',fontsize=7.2)
 f.text(.045,.395,'Stationary continuum   the same material point Q at both events',fontsize=9.5,weight='bold')
 CONT=DAILY/'Claude_Review_Implemented_20261112/Figures/Fig4/Data/continuum_plotted_path.csv'
 d=csv(CONT);z=np.load(source(VAL/'E1_refined_states.npz'));old=np.load(source(DAILY/'Impact_CrossSections_Integrated_20261104/_tmp/fig1/raw/7b0ae064fe_N2_event_states.npz'))
 a=ax(f,[.035,.174,.30,.176],'Actual sections','d');a.axis('off');X=z['X'];C=z['C']
 for j,(u,label) in enumerate([(z['before'],'E1−'),(z['same_input_candidate'],'E1+'),(old['u'][2],'E2−'),(old['u'][3],'E2+')]):
  xy=X+u;xy=xy.copy();xy[:,0]+=j*45-(xy[:,0].max()+xy[:,0].min())/2
  a.add_collection(PolyCollection(xy[C],facecolor=TEAL if j<2 else PURPLE,edgecolor='none',alpha=.8))
  a.plot(*xy[225],'o',mfc='white',mec=INK,ms=2.8);a.text(j*45,116,label,ha='center',fontsize=7)
 a.set(xlim=(-24,160),ylim=(-6,130),aspect='equal')
 for rect,letter,title,x,y,xlabel,ylabel in [([.420,.187,.225,.154],'e','Force–input','U_mm','P_global_N',r'$U$ (mm)',r'$P$ (N)'),([.737,.187,.225,.154],'f','Force–energy','E_total_global_Nmm','P_global_N',r'$E$ (mJ)',r'$P$ (N)'),([.42,.060,.542,.063],'g','Point Q moves forward, then backward','U_mm','ux_Q225_mm',r'$U$ (mm)',r'$x_Q$ (mm)')]:
  a=ax(f,rect,title,letter)
  gr=[g for _,g in d.groupby('branch',sort=False)]
  for g in gr:a.plot(g[x],g[y],c=INK,lw=1.1)
  for k,col in [(0,TEAL),(1,PURPLE)]:
   p,q=gr[k].iloc[-1],gr[k+1].iloc[0]
   a.plot([p[x],q[x]],[p[y],q[y]],':',c=col,lw=1)
   a.plot(p[x],p[y],'o',mfc='white',mec=col,ms=3.1);a.plot(q[x],q[y],'o',c=col,ms=2.8)
  a.set(xlabel=xlabel,ylabel=ylabel)
  if letter in 'eg':a.set_xlim(0,22);a.set_xticks([0,10,20])
  if letter in 'ef':a.set_ylim(0,.17);a.set_yticks([0,.08,.16])
 f.text(.045,.128,'E1: ΔxQ = +1.933 mm\nE2: ΔxQ = −1.091 mm\nBoth: ΔP < 0 and ΔE < 0',fontsize=7.7,linespacing=1.6,va='top')
 f.text(.045,.004,'Dashed event links join saved equilibria; they do not resolve the transient. Models and observations are separate.',fontsize=6.8)
 audits['matched_effects']=effects;save(f,'Figure4_a_g_force_motion_core')

def figure4_five():
 ev=csv(BASE/'Sequential_Local_Global_Decoupling_20261030/Data/experimental_event_force_drops.csv')
 markers=csv(BASE/'Sequential_Local_Global_Decoupling_20261030/Data/verified_marker_observations.csv')
 info=js(EXP/'Summary.json'); means=csv(DAILY/'Claude_Review_Implemented_20261112/Figures/Fig4/Data/specimen5_means_recomputed.csv')
 f=plt.figure(figsize=(7.2,9.0));f.text(.035,.98,'Figure 4 continued   All five specimens, one row per specimen',fontsize=10.6,weight='bold',va='top')
 f.text(.035,.949,'h  Same-input photographs',weight='bold',fontsize=8.5)
 f.text(.325,.949,'i  Complete measured forces',weight='bold',fontsize=8.5)
 f.text(.717,.949,'j  Same-marker motion',weight='bold',fontsize=8.5)
 f.text(.035,.930,'All photographs: jaw travel ≈ 14.8 mm. S1–S5 run from bottom to top.',fontsize=7.3)
 table=[]
 for j,s in enumerate(range(1,6)):
  top=.902-j*.165;cc=SC[s];r=info[j];es=ev[ev['sample']==s];d=csv(EXP/f'Sample{s}_Machine_PU.csv')
  photo=Image.open(source(EXP/f'Sample{s}_CommonInput_Photo.png'));a=ax(f,[.055,top-.131,.15,.123]);a.imshow(photo);a.axis('off')
  f.text(.034,top+.004,f'h{s}  Specimen {s}',fontsize=8,weight='bold',color=cc)
  seq=' → '.join('S'+str(int(x)) for x in es.slit_added)
  f.text(.219,top-.020,seq.replace(' → ','\n↓\n'),fontsize=7.8,va='top',ha='center',color=cc,linespacing=1.3)
  a=ax(f,[.345,top-.121,.305,.113]);a.plot(d.Ujaw_mm,d.P_global_N,c=cc,lw=1)
  a.set(xlim=(0,17),ylim=(0,1.65),xticks=[0,8,16],yticks=[0,.8,1.6],ylabel=r'$P$ (N)')
  a.text(.02,.95,'i'+str(s),transform=a.transAxes,va='top',weight='bold',fontsize=8)
  for k,q in enumerate(es.itertuples()):
   u=(q.U_before_mm+q.U_after_mm)/2;y=(q.pre_force_median5_N+q.post_force_median5_N)/2
   a.annotate('S'+str(q.slit_added),(u,y),xytext=(7,15 if k%2==0 else 8),textcoords='offset points',color=SITE[q.slit_added],fontsize=7,arrowprops={'arrowstyle':'->','lw':.65,'color':SITE[q.slit_added]})
  if s==5:
   for q in means.itertuples():
    z=d[d.Ujaw_mm.between(q.U_start,q.U_end)];m=np.trapezoid(z.P_global_N,z.Ujaw_mm)/(z.Ujaw_mm.iloc[-1]-z.Ujaw_mm.iloc[0])
    assert abs(m-q.mean_N)<1e-10
    a.fill_between(z.Ujaw_mm,0,z.P_global_N,color=GOLD,alpha=.10)
    a.plot([q.U_start,q.U_end],[q.mean_N]*2,c=GOLD,lw=2)
    a.text((q.U_start+q.U_end)/2,q.mean_N+.10,f'{q.mean_N:.3f}',color=GOLD,fontsize=6.5,ha='center')
  if s==5:a.set_xlabel(r'Jaw travel $U_{jaw}$ (mm)')
  a=ax(f,[.76,top-.121,.215,.113]);m=markers[markers['sample']==s].copy();u=m.Ujaw_mm.fillna(0)
  a.axhline(0,c='#aab3ba',lw=.7)
  a.errorbar(u,m.marker_dx_mm,yerr=m.dx_bound_mm,fmt='o-',ms=2.6,capsize=2,lw=.8,color=cc)
  a.set(xlim=(0,15.5),ylim=(-31,13),xticks=[0,8,15],yticks=[-30,0,10],ylabel=r'$\Delta x$ (mm)')
  a.text(.02,.96,'j'+str(s)+'   '+m.observer.iloc[0],transform=a.transAxes,va='top',weight='bold',fontsize=8)
  if s==3:a.text(.03,.05,'−8.13 → +7.96 mm\nInitial position crossed',transform=a.transAxes,fontsize=6.4,color=cc)
  if s==5:a.set_xlabel(r'$U_{jaw}$ (mm)')
  table.append({'specimen':s,'sequence':seq,'drop_count':len(es),'force_rows':len(d),'marker_rows':len(m),'observer':m.observer.iloc[0],'photo':f'Data/Sample{s}_CommonInput_Photo.png'})
 f.text(.035,.042,'One specimen per layout. Marker bars: tracking / registration sensitivity; six positions per specimen.',fontsize=7)
 f.text(.035,.022,'Specimen 3 supports reference crossing. Specimen 5 supports decreasing stage means. Rapid motion is unresolved.',fontsize=7)
 pd.DataFrame(table).to_csv(ROOT/'Data/Five_specimen_panel_registry.csv',index=False)
 assert [x['drop_count'] for x in table]==[1,3,2,1,3]
 audits['five_specimens']=table;save(f,'Figure4_h_j_all_five_specimens')

if __name__=='__main__':
 figure3_physical();figure3_design();figure4_models();figure4_five()
 (ROOT/'Data/source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 (ROOT/'_tmp/figure_checks.json').write_text(json.dumps(audits,ensure_ascii=False,indent=2),encoding='utf-8')
