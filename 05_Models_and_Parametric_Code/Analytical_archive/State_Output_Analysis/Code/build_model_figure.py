"""Six-section Main Figure 1: geometry, actual local law and branch response."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\Dell\AppData\Local\Temp\codex-submission-review-deps')
sys.path.insert(0,r'C:\Users\Dell\AppData\Local\Temp\codex-nature-plot-deps')
sys.path.append(r'C:\Users\Dell\AppData\Local\Temp\codex-v7-science-deps')
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from scipy.signal import savgol_filter
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Figures';OUT.mkdir(exist_ok=True)
CC=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-18 Full Mathematical Derivation\CC_RR_RL_Bifurcation_2026-09-22')
COL=['#167D8D','#A63761'];INK='#253442';GRAY='#aab2b8';GOLD='#bc8a2c'
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':10,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'none'})
def rec(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def panel(ax,l,title):
 ax.text(-.04,1.04,l,transform=ax.transAxes,fontsize=12,fontweight='bold',va='bottom')
 ax.text(.07,1.04,title,transform=ax.transAxes,fontsize=10,va='bottom')
def outline(p):
 ns={};es=Counter();mode=''
 for line in p.read_text().splitlines():
  line=line.strip()
  if line.startswith('*'):mode='n' if line.lower()=='*node' else 'e' if line.lower().startswith('*element,') else '';continue
  v=line.split(',')
  try:
   if mode=='n':ns[int(v[0])]=[float(v[1]),float(v[2])]
   elif mode=='e':
    ids=[int(x) for x in v[1:] if x.strip()]
    for a,b in zip(ids,ids[1:]+ids[:1]):es[tuple(sorted((a,b)))]+=1
  except (ValueError,IndexError):pass
 return np.array([[ns[a],ns[b]] for (a,b),n in es.items() if n==1])
def selected(ax,d,k,col):
 cut=(d.U.diff().abs()<1e-7)&((d.x1.diff().abs()+d.x2.diff().abs())>1e-4)
 for _,z in d.groupby(cut.cumsum()):ax.plot(z.U,z[k],c=col,lw=1.35,zorder=4)
def branches(ax,d):
 seen=set()
 for _,z in d.groupby('label',sort=False):
  z=z.sort_values('k')
  for i,col in enumerate(COL,1):
   eligible=(~z.on_selected_branch)&z.status.isin(['stable','unstable','marginal'])&(z.negative_count<=1)
   groups=(eligible.ne(eligible.shift())|z.status.ne(z.status.shift())|(z.U.diff().abs()>1.6)|(z[f'x{i}'].diff().abs()>8)).cumsum()
   for _,q in z.groupby(groups):
    if len(q)<2 or not eligible.loc[q.index[0]]:continue
    status=q.status.iloc[0];tokens={(status,i,round(r.U/.16),round(getattr(r,f'x{i}')/.35)) for r in q.itertuples()}
    if len(tokens&seen)>.6*len(tokens):continue
    seen.update(tokens);ax.plot(q.U,q[f'x{i}'],ls='-.' if status=='stable' else '--',c=col,lw=.65,alpha=.55,zorder=1)
def smooth(x,y,breaks):
 out=np.asarray(y,float).copy();ids=np.searchsorted(breaks,np.asarray(x))
 for k in np.unique(ids):
  ix=np.where(ids==k)[0];win=min(71,len(ix)//2*2-1)
  if win>=5:out[ix]=savgol_filter(out[ix],win,2);out[ix[:2]]=np.asarray(y)[ix[:2]];out[ix[-2:]]=np.asarray(y)[ix[-2:]]
 return out
f=plt.figure(figsize=(178/25.4,172/25.4));paths=[]
nodep=CC/'Data/geometry_reference_nodes_mm.csv';nodes=pd.read_csv(nodep);paths.append(nodep);nn={}
ax=f.add_axes([.035,.635,.26,.31]);ax.axis('off');ax.set_aspect('equal')
for j,case in enumerate(['RR_T8_B8','RL_T8_B8']):
 n={r.node:np.array([r.X_mm,r.Y_mm]) for r in nodes[nodes.case==case].itertuples()};nn[case]=n
 p=CC/'Inputs/FEM'/f'{case}.inp';paths.append(p);seg=outline(p);off=np.array([j*45.,0.])
 ax.add_collection(LineCollection(seg+off,colors=GRAY,lw=.6))
 order=['B','P1','M0_1','C1','C2','M1_1','C3','C4','M2_1','P3','T']
 for a,b in zip(order,order[1:]):
  if (a,b) in [('C1','C2'),('C3','C4')]:continue
  ax.plot(*np.array([n[a]+off,n[b]+off]).T,c=INK,lw=1)
 for i in range(2):
  for k,sign in enumerate(['m','p']):ax.plot(*np.array([n[f'S{i+1}{sign}']+off,n[f'R{2*i+k+1}']+off]).T,c=COL[i],lw=1.7)
  pp=(n[f'R{2*i+1}']+n[f'R{2*i+2}'])/2+off;ax.annotate(f'S{i+1}',pp,xytext=(5,-1),textcoords='offset points',fontsize=10,color=COL[i])
 ax.text(n['B'][0]+off[0],8,case[:2],ha='center',fontsize=10)
 ax.annotate('',xy=n['T']+off+[-5,-12],xytext=n['T']+off+[-5,0],arrowprops=dict(arrowstyle='->',lw=.9,color=INK))
 ax.text(n['T'][0]+off[0]-17,n['T'][1]-5,'U',fontsize=10)
ax.set(xlim=(-1,101),ylim=(3,171));panel(ax,'a','Reference geometry')
ax.plot([1,1],[30,50],c=INK,lw=1);ax.text(-4,40,'20 mm',rotation=90,ha='right',va='center',fontsize=10)
ax=f.add_axes([.355,.68,.25,.245]);n=nn['RR_T8_B8'];pts=[]
for k,sign in enumerate(['m','p']):
 S=n[f'S1{sign}'];R=n[f'R{k+1}'];C=n[f'C{k+1}'];pts.extend([S,R,C])
 ax.plot(*np.array([S,R]).T,c=COL[0],lw=1.7);ax.plot(*np.array([C,R]).T,c=GOLD,ls=':',lw=1.2)
 for pt,t,col in [(S,'S','#7359A1'),(C,'C',INK),(R,'R',COL[0])]:
  ax.plot(*pt,'o',ms=3,c=col);ax.annotate(r'$'+t+r'^'+('-' if k==0 else '+')+'$',pt,xytext=(-10 if t=='C' else 5 if t=='S' else 0,-14 if k==0 else 8),textcoords='offset points',fontsize=10,color=col)
 pts2=[C+[-.6,-5],C] if k==0 else [C,C+[.6,5]];ax.plot(*np.array(pts2).T,c=INK,lw=1.3)
pts=np.array(pts);ax.set(xlim=(pts[:,0].min()-3,pts[:,0].max()+3),ylim=(pts[:,1].mean()-6,pts[:,1].mean()+6),aspect='equal');ax.axis('off');panel(ax,'b','Finite lip geometry')
ax.text(.5,-.16,r'$\chi^{\pm}=\tau\pm\sigma\vartheta/2$',transform=ax.transAxes,ha='center',fontsize=10)
ax=f.add_axes([.735,.70,.245,.215]);z=np.linspace(-.5,.5,201);theta=.3
for sigma,col,label in [(1,COL[0],'R'),(-1,COL[1],'L')]:ax.plot(z,(sigma*theta-z)**2/4,c=col,lw=1.4,label=label)
ax.set(xlabel=r'$\Delta\phi$ [rad]',ylabel=r'$\mathcal{E}_{\alpha}/k_{\alpha}$',ylim=(0,.17),xticks=[-.5,0,.5],yticks=[0,.08,.16]);ax.legend(loc='upper center',ncol=2,frameon=False,handlelength=.8,columnspacing=.7);panel(ax,'c','Alignment energy')
ax.text(.5,-.42,r'$\vartheta=0.3,\ \tau=\bar\phi$',transform=ax.transAxes,ha='center',fontsize=10)
for j,c in enumerate(['RR_T8_B8','RL_T8_B8']):
 p=CC/'Data/Paths'/f'{c}__arc__fresh.csv';rp=CC/'Inputs/FEM'/f'{c}_F_A050_MN.csv';bp=CC/'Data'/f'{c}_classified_atlas.csv';paths.extend([p,rp,bp]);d=pd.read_csv(p);raw=pd.read_csv(rp);b=pd.read_csv(bp)
 ax=f.add_axes([.105+j*.50,.245,.36,.295]);branches(ax,b)
 for i,col in enumerate(COL,1):
  selected(ax,d,f'x{i}',col);ys=smooth(raw.U,raw[f'x{i}'],[2.98462,3.01451,11.90388] if j else [2.5]);ax.plot(raw.U[::12],ys[::12],ls='',marker='o',mfc='none',mec=col,ms=2.4,mew=.55,alpha=.7)
 ax.axhline(0,c=GRAY,lw=.5);ax.set(xlim=(0,24.2),ylim=(-36,36),xticks=[0,8,16,24],yticks=[-30,0,30],ylabel=r'$x_i$ [mm]');ax.tick_params(labelbottom=False);panel(ax,'de'[j],c[:2]+' branches')
 if j:
  ax.axvline(11.90388,c=GRAY,lw=.6,ls=':');ax.text(.54,.84,'Release',transform=ax.transAxes,fontsize=10)
 aq=f.add_axes([.105+j*.50,.075,.36,.105],sharex=ax)
 for i,col in enumerate(COL,1):selected(aq,d,f'A{i}',col)
 aq.set(xlim=(0,24.2),ylim=(-.05,1.9),xticks=[0,8,16,24],yticks=[0,1.5],xlabel='$U$ [mm]',ylabel='$A_i$');aq.tick_params(length=3,pad=2)
f.legend(handles=[Line2D([],[],c=COL[0],label='S1'),Line2D([],[],c=COL[1],label='S2'),Line2D([],[],c=INK,label='Reached'),Line2D([],[],c=INK,ls='-.',label='Stable'),Line2D([],[],c=INK,ls='--',label='Unstable'),Line2D([],[],c=INK,ls='',marker='o',mfc='none',ms=3,label='FEM')],ncol=6,loc='center',bbox_to_anchor=(.51,.595),frameon=False,fontsize=10,handlelength=1.2,columnspacing=.65,handletextpad=.3)
caption=('Figure 1. Compatible geometry connects the local alignment law to opening participation. '
'(a) Registered RR/RL 8/8 physical outlines and effective carriers, with a 120-mm grip span, 110-mm core and two 5-mm necks. S1 and S2 run from bottom to top. '
'(b) The R-slit detail distinguishes physical mouths R, root ports S and carrier attachments C; dotted offsets are rigid. The complete R/L geometry and director fields are derived in the Supporting Information. '
'(c) The actual alignment energy at fixed reference-relative opening and zero mean mismatch, evaluated from the stated energy law; reversing orientation changes its preferred director difference. '
'(d,e) Reached, alternative stable and unstable model branches with separate driven FEM mouth histories; lower panels show distance apertures Ai. Driven FEM markers use the archived interval-specific display filter, with raw values retained in SI. '
'RR lower release is continuous, whereas RL distinguishes lower release, an interior fold and upper release at 2.985, 3.015 and 11.904 mm. The curves belong to the registered 120-mm terminal-model comparison; the 110-mm descending-force core is shown separately in Figure 6.')
for ext in ['png','pdf','svg']:f.savefig(OUT/f'Figure_1_Model_and_Interactions.{ext}',dpi=350)
f.savefig(ROOT/'QA/Figure_1_preview.png',dpi=170);plt.close(f)
(OUT/'Figure_1_caption.txt').write_text(caption,encoding='utf-8')
(OUT/'Figure_1_manifest.json').write_text(json.dumps({'sources':[rec(p) for p in dict.fromkeys(paths)],'canvas_mm':[178,172],'no_new_solve':True,'cohort':'120-mm neck model; RR/RL fitted separately, not pure orientation intervention','caption':caption},ensure_ascii=False,indent=2),encoding='utf-8')
print('Figure 1 complete')
