"""Recompose existing stationary fields and energy channels. No solve or fitting."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\Dell\AppData\Local\Temp\codex-nature-plot-deps')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection,LineCollection
from matplotlib.ticker import FixedLocator,FuncFormatter,MaxNLocator
ROOT=Path(__file__).resolve().parents[1]; WS=ROOT.parent
OUT=ROOT/'Figures';OUT.mkdir(exist_ok=True)
CHANNEL=WS/'Geometry_Barrier_Revision_20261012/Channels'
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':10,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'none'})
COL=['#167D8D','#C8942E','#A63761'];INK='#253442';SLIT=['#167D8D','#A63761','#7359A1','#C8942E']
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def record(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def edges(C):
 c=Counter(tuple(sorted((int(a),int(b)))) for tri in C for a,b in zip(tri,np.roll(tri,-1)))
 return np.asarray([e for e,n in c.items() if n==1],int)
def title(ax,letter,text):
 ax.text(-.04,1.04,letter,transform=ax.transAxes,fontweight='bold',fontsize=12,va='bottom')
 ax.text(.07,1.04,text,transform=ax.transAxes,fontsize=10,va='bottom')

fig=plt.figure(figsize=(178/25.4,180/25.4))
gs=fig.add_gridspec(3,2,left=.065,right=.98,bottom=.075,top=.93,wspace=.42,hspace=.55,width_ratios=[1,1.08])
names=['N2_event2_S2','N3_event1_S2','N4_event1_S3'];records=[];numbers=[]
for row,name in enumerate(names):
 d=CHANNEL/name;reg=read(d/'registration.json');rr=read(d/'roots.json');curve=read(d/'curve.json')
 assert [r['full_negative_directions'] for r in rr]==[0,1,0]
 ax=fig.add_subplot(gs[row,0]);W=reg['parameters']['W'];H=reg['parameters']['H'];height=H/W
 step=height*.42
 for j,(lab,col) in enumerate(zip('ASB',COL),1):
  z=np.load(d/f'root_{j}.npz');P=(z['X']+z['U'])/W;P[:,0]+=(j-1)*step-(P[:,0].min()+P[:,0].max())/2
  ax.add_collection(PolyCollection(P[z['C']],facecolor=col,alpha=.2,edgecolor='none'))
  ax.add_collection(LineCollection(P[edges(z['C'])],colors=INK,linewidths=.5))
  for k,pair in enumerate(z['mouth']):ax.plot(P[pair,0],P[pair,1],color=SLIT[k],lw=1.3)
  centre=(j-1)*step
  ax.text(centre,-height*.08,lab,color=col,ha='center',va='top',fontsize=10,fontweight='bold')
 ax.set(xlim=(-step*.55,step*2.55),ylim=(-height*.2,height*1.04));ax.set_aspect('equal');ax.axis('off')
 title(ax,'ace'[row],f'N{reg["n"]}  {reg["parameters"]["sides"]}   U/H = {reg["strain"]*100:g}%')
 ax=fig.add_subplot(gs[row,1]);E0=rr[0]['energy'];B=(rr[1]['energy']-E0)*1e6;R=(E0-rr[2]['energy'])*1e6
 pts=sorted([r for r in curve if rr[0]['q']-1e-8<=r['q']<=rr[2]['q']+1e-8]+rr,key=lambda r:r['q'])
 ax.plot([r['q'] for r in pts],[(r['energy']-E0)*1e6 for r in pts],color=INK,lw=1.3)
 for j,(r,col,m) in enumerate(zip(rr,COL,['o','^','s'])):
  xx=r['q'];yy=(r['energy']-E0)*1e6
  ax.plot(xx,yy,m,color=col,ms=4)
  ax.annotate('ASB'[j],(xx,yy),xytext=([(3,6),(3,6),(-12,7)][j]),textcoords='offset points',color=col,fontsize=10)
 ax.set_yscale('symlog',linthresh=B/10,linscale=.75)
 ax.set_ylim(-R*1.7,B*3.2);ax.set_xlim(min(r['q'] for r in pts)-.15,max(r['q'] for r in pts)+.3)
 ax.axhline(0,color='#bfc5c9',lw=.6,zorder=0)
 ax.yaxis.set_major_locator(FixedLocator([-R,0,B]))
 ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p:'0' if v==0 else (f'{v:.1f}' if abs(v)<100 else f'{v:.0f}')))
 ax.xaxis.set_major_locator(MaxNLocator(4))
 ax.set(xlabel=rf'Opening $\eta_{{{reg["target_slit"]}}}$ [mm]',ylabel=r'$\Pi-\Pi_A$ [nJ]')
 title(ax,'bdf'[row],'Escape and candidate release')
 numbers.append({'channel':name,'B_nJ':B,'R_nJ':R,'q_mm':[r['q'] for r in rr],'force_N':[r['force'] for r in rr],'indices':[r['full_negative_directions'] for r in rr]})
 records.append({'panels':'abcdef'[row*2:row*2+2],'cohort':reg,'sources':[record(d/f) for f in ['registration.json','roots.json','curve.json','root_1.npz','root_2.npz','root_3.npz']],'display':'Actual X+u at unit deformation scale; normalized by W, translated horizontally for display. Same physical aspect within each row. Rows retain distinct geometry and scales. Profile ordinate symlog with linear threshold B/10.'})
fig.text(.5,.985,'A  stable source       S  index-one saddle       B  stable candidate',ha='center',va='top',fontsize=10)
caption=('Figure 5. Stationary configurations distinguish escape resistance from the energy available after a transition. '
'(a,c,e) Actual source A, index-one saddle S and stable candidate B at the same imposed shortening within each registered continuum channel: N2 RL (110 × 10 mm), N3 RRR (80 × 6.4 mm) and N4 RLLR (220 × 10 mm). '
'Fields are X+u at unit deformation scale, with horizontal display translations; each row has its own length scale. Colored mouth segments retain slit identity. '
'(b,d,f) Corresponding conditioned energy paths, with all other coordinates relaxed on the identified sheet. The opening coordinate ηi is relative vertical lip displacement, and energies are measured from A. '
'The symmetric logarithmic ordinate resolves both the small positive escape barrier and the larger decrease to B; its linear threshold is one tenth of the barrier. '
'The stationary indices are 0/1/0; B is a candidate destination, not a predicted dynamic landing. The selected N4 barrier remains mesh-sensitive (418 to 309 nJ on refinement). Full loading-dependent landscapes, remaining channels and convergence controls are in Section S5.')
for ext in ['png','pdf','svg']:fig.savefig(OUT/f'Figure_5_States_and_Energy.{ext}',dpi=350)
fig.savefig(ROOT/'QA/Figure_5_preview.png',dpi=170);plt.close(fig)
(OUT/'Figure_5_caption.txt').write_text(caption,encoding='utf-8')
(OUT/'Figure_5_manifest.json').write_text(json.dumps({'figure':'5','size_mm':[178,180],'fonts_pt':{'ordinary':10,'panel':12},'panels':records,'numerics':numbers,'caption':caption,'no_new_solve':True},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(numbers))
