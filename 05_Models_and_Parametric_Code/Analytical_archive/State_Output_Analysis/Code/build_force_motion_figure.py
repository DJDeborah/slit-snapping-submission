"""Existing 110-mm continuum and particle-free C4; no new simulation."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib
sys.path.insert(0,r'C:\Users\Dell\AppData\Local\Temp\codex-nature-plot-deps')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection,LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent;OUT=ROOT/'Figures'
HP=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-18 Full Mathematical Derivation\Snap_Mechanics_Comparison_Revision_20261014\Simulation\full_history_for_plot.json')
SP=WS/'Writing_V7_Title_and_Figure6_Revision_20261015/Data/Shapes/N2_event_states.npz'
SRC=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-10-3\cyn slit snapping video\Serial_Campaign_2026-10-08\baseline_postprocess_recovered')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
rec=lambda p:{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':10,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'none'})
h=read(HP);eps=np.array([r['strain'] for r in h])*100;force=np.array([r['force'] for r in h]);x=np.array([r['x_slit'] for r in h])
JJ=[np.where(np.isclose(eps,4.6))[0][0],np.where(np.diff(x[:,1])<-5)[0][0]+1]
slices=[slice(0,JJ[0]),slice(JJ[0],JJ[1]),slice(JJ[1],len(eps))]
z=np.load(SP);mouth=z['mouth'];Q=int(mouth[0,0]);D=z['u'];conn=[np.asarray(c,dtype=int)[np.asarray(c,dtype=int)>=0] for c in z['C']]
counts=Counter(tuple(sorted((int(a),int(b)))) for c in conn for a,b in zip(c,np.roll(c,-1)))
bd=np.array([e for e,n in counts.items() if n==1])
fig=plt.figure(figsize=(178/25.4,190/25.4));teal='#167D8D';pink='#A63761';gold='#bc8a2c';purple='#7359a1'
fig.text(.10,.973,'110-mm RL continuum core',fontsize=11,fontweight='bold')
ax=fig.add_axes([.10,.77,.33,.145]);aq=fig.add_axes([.10,.59,.33,.145],sharex=ax)
for aa,v in [(ax,force),(aq,x[:,0])]:
 for sl in slices:aa.plot(eps[sl],v[sl],color=teal,lw=1.4)
 for j,e in enumerate(JJ):
  col=[gold,purple][j]
  aa.plot(eps[e-1],v[e-1],'o',ms=3.5,mfc='white',mec=col);aa.plot(eps[e],v[e],'o',ms=3.5,c=col)
  aa.annotate('',xy=(eps[e],v[e]),xytext=(eps[e-1],v[e-1]),arrowprops=dict(arrowstyle='->',lw=1,color=col))
 aa.set_xlim(0,20);aa.grid(alpha=.12)
ax.set(ylabel='$P$ [N]',ylim=(-.004,.18),yticks=[0,.08,.16]);ax.tick_params(labelbottom=False)
aq.set(xlabel='$U/H$ [%]',ylabel='$x_1$ [mm]',ylim=(-1,23),xticks=[0,10,20],yticks=[0,10,20])
fig.text(.015,.935,'a',fontsize=12,fontweight='bold');fig.text(.10,.935,'Reaction and mouth transport',fontsize=10)
fig.text(.48,.935,'b',fontsize=12,fontweight='bold');fig.text(.52,.935,'Same material point p',fontsize=10)
for k in range(4):
 left=.50+k*.12;aa=fig.add_axes([left,.695,.12,.20]);Y=z['X']+D[k]
 aa.add_collection(PolyCollection([Y[c] for c in conn],facecolor='#d7e9eb' if k%2==0 else '#ead9e2',edgecolor='none'))
 aa.add_collection(LineCollection(Y[bd],colors='#253442',lw=.5))
 for i,p in enumerate(mouth):aa.plot(Y[p,0],Y[p,1],c=[teal,pink][i],lw=1.2)
 aa.plot(*Y[Q],'o',mfc='white',mec=pink,ms=4,mew=1)
 if k==0:aa.annotate('p',Y[Q],xytext=(3,4),textcoords='offset points',fontsize=10,c=pink)
 aa.set(xlim=(Y[:,0].min()-3,Y[:,0].max()+3),ylim=(-1,111),aspect='equal');aa.axis('off')
 aa.set_title([r'$A_1$',r'$B_1$',r'$A_2$',r'$B_2$'][k],fontsize=10,pad=2)
 fig.text(left+.06,.674,['4.4%','4.6%','11.7050%','11.7051%'][k],ha='center',fontsize=10)
incs=[(D[b]-D[a])[Q].tolist() for a,b in [(0,1),(2,3)]]
fig.text(.52,.632,'Δup = (+2.709, −1.506) mm',fontsize=10,color=gold)
fig.text(.52,.606,'Δup = (−1.091, +1.877) mm',fontsize=10,color=purple)
fig.text(.52,.578,'Components: transverse, axial',fontsize=10)

mesh=read(SRC/'mesh.json');reg=read(SRC/'registration.json');fields=np.load(SRC/'actual_ODB_surface_frames.npz');xyz=fields['coordinates'];times=fields['times'];ids=fields['node_ids'];ix={int(n):i for i,n in enumerate(ids)}
hh=np.genfromtxt(SRC/'loading_history.csv',delimiter=',',names=True);U=hh['compression_mm'];P=hh['P_defined_minus_RF3_N'];load=hh['time_s']<=1.0000001;Uf=np.interp(times,hh['time_s'],U)
colors={'ROD1':'#256b8e','ROD2':'#5797b6','ROD3':'#b94a39','ROD4':'#df8965','TOP_PLATE':'#c4c8c9','BOTTOM_PLATE':'#c4c8c9'};faces={b:[] for b in colors}
for face in mesh['surface_faces']:faces[face['body']].append([ix[n] for n in face['nodes']])
states=[dict(label=k,frame=i,U=float(Uf[i]),P=float(np.interp(times[i],hh['time_s'],P)),time=float(times[i])) for k,i in zip('BCD',[90,111,116])]
gaps={}
for rod in reg['rods']:
 s=rod['slits'][0];g=np.linalg.norm(xyz[:,ix[s['upper'][0]]]-xyz[:,ix[s['lower'][0]]],axis=1);gaps[rod['body']]=g-g[0]
fig.text(.10,.512,'Particle-free four-beam assembly',fontsize=11,fontweight='bold')
fig.text(.015,.473,'c',fontsize=12,fontweight='bold');fig.text(.10,.473,'Reaction and lower openings',fontsize=10)
fig.text(.48,.473,'d',fontsize=12,fontweight='bold');fig.text(.52,.473,'Native configurations',fontsize=10)
ax=fig.add_axes([.10,.30,.33,.145]);ag=fig.add_axes([.10,.10,.33,.15],sharex=ax)
sel=load&(U>=2.35);ax.plot(U[sel],P[sel],color='#253442',lw=1)
ax.set(xlim=(2.35,5.5),ylim=(2.18,2.67),ylabel='$P$ [N]',yticks=[2.2,2.4,2.6]);ax.tick_params(labelbottom=False)
k=int(np.argmin(abs(U-4.483608)));ax.plot(U[k],P[k],'o',mfc='white',mec=gold,ms=4)
ax.annotate('2.414 N',(U[k],P[k]),xytext=(4.15,2.60),fontsize=10,color=gold,arrowprops=dict(arrowstyle='-',color=gold,lw=.7))
for j,s in enumerate(states):
 ax.plot(s['U'],s['P'],'o',ms=3,c='#253442');ax.annotate(s['label'],(s['U'],s['P']),xytext=[(-4,7),(-8,-15),(4,-15)][j],textcoords='offset points',fontweight='bold',fontsize=10)
 for aa in [ax,ag]:aa.axvline(s['U'],c='#bbc1c5',ls=':',lw=.6,zorder=0)
for rod in reg['rods']:
 body=rod['body'];ag.plot(Uf,gaps[body],c=colors[body],lw=1.3,ls='--' if body in ['ROD2','ROD4'] else '-',label=body.replace('ROD','R'))
ag.set(xlabel='$U$ [mm]',ylabel=r'$\Delta g_1$ [mm]',ylim=(-.12,1.05*max(v[(Uf>=2.35)&(Uf<=5.5)].max() for v in gaps.values())),xticks=[2.5,3.5,4.5,5.5])
ag.legend(ncol=2,frameon=False,loc='upper left',columnspacing=.5,handlelength=1.1,handletextpad=.3,labelspacing=.15,borderpad=.1)
for aa in [ax,ag]:aa.grid(alpha=.12);aa.tick_params(length=3,pad=2)
fig.text(.54,.438,'RR: blue   RL: red',fontsize=10)
for j,s in enumerate(states):
 aa=fig.add_axes([.47+j*.175,.08,.175,.33],projection='3d')
 for body,cn in faces.items():aa.add_collection3d(Poly3DCollection([xyz[s['frame'],v] for v in cn],facecolors=colors[body],edgecolors='none',zsort='average'))
 aa.set(xlim=(-1,31),ylim=(-1,31),zlim=(0,46));aa.set_box_aspect((32,32,46),zoom=1.25);aa.view_init(elev=16,azim=-55);aa.set_proj_type('ortho');aa.set_axis_off()
 fig.text(.5575+j*.175,.405,f"{s['label']}\n{s['U']:.2f} mm",ha='center',va='top',fontsize=10,fontweight='bold',linespacing=1.2)
 if j==0:
  # Translate the projected physical 5-mm vector clear of the specimen base.
  projected=np.array([proj3d.proj_transform(xx,0,0,aa.get_proj())[:2] for xx in (0,5)])
  figure_xy=fig.transFigure.inverted().transform(aa.transData.transform(projected))
  delta=figure_xy[1]-figure_xy[0];start=np.array([.55,.155]);end=start+delta
  fig.add_artist(Line2D([start[0],end[0]],[start[1],end[1]],transform=fig.transFigure,color='#333',lw=1.2))
  fig.text((start[0]+end[0])/2,.13,'5 mm',ha='center',va='top',fontsize=10)
caption=('Figure 6. Successive reaction loss and signed output are distinct, jointly measurable design targets. '
'(a,b) The 110-mm RL continuum core has two reaction drops and uninterrupted decrease at every saved step after the first event. The lower mean-mouth transport x1 first advances and then retreats. Native event-adjacent configurations locate the same lower-lip material point p; both components of its displacement increment reverse, with rightward/upward positive. A and B label neighboring loading states, not a resolved dynamic trajectory; event brackets are 4.4–4.6% and 11.7050–11.7051%. Fields are X+u at unit scale. '
'(c,d) A separate particle-free C4 calculation relates native reaction to four lower-mouth distance increments and actual saved surface fields. R1/R2 are RR and R3/R4 are RL. B–D occur at 2.671, 3.897 and 4.173 mm; reaction is interpolated from the finer native force history at these field times. A later peak at 4.484 mm is 2.414 N, 5.37% below the first maximum; local recovery remains. This assembly demonstrates a lower later stage, whereas the core in (a) demonstrates uninterrupted sampled descent. The views are orthographic projections, not material cut planes. Complete histories, slit enlargements, two-rail controls and energy diagnostics are retained in the Supporting Information.')
for ext in ['png','pdf','svg']:fig.savefig(OUT/f'Figure_6_Force_and_Signed_Motion.{ext}',dpi=350)
fig.savefig(ROOT/'QA/Figure_6_preview.png',dpi=170);plt.close(fig)
(OUT/'Figure_6_caption.txt').write_text(caption,encoding='utf-8')
(OUT/'Figure_6_manifest.json').write_text(json.dumps({'sources':[rec(p) for p in [HP,SP,*[SRC/f for f in ['mesh.json','registration.json','actual_ODB_surface_frames.npz','loading_history.csv']]]],'point_node_index':Q,'point_increment_xy_mm':incs,'C4_states':states,'caption':caption,'canvas_mm':[178,190],'new_simulation':False},ensure_ascii=False,indent=2),encoding='utf-8')
print('Figure 6 complete')
