from pathlib import Path
import json, hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Arc

ROOT=Path(__file__).resolve().parents[1]
WORK=Path(r'H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence')
OLD=WORK/'Geometry_Barrier_Revision_20261012'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.titlesize':14,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'savefig.bbox':'tight'})
FIG=ROOT/'Figures';QA=ROOT/'QA'

def save(f,key):
    for ext in ['png','svg','pdf']:f.savefig(FIG/f'{key}.{ext}',dpi=240)
    plt.close(f)

coupling=WORK/'Loading_Energy_Theory_20261012/coupling_analysis.json'
loading=WORK/'Loading_Energy_Theory_20261012/loading_analysis.json'
inputs=[coupling,loading];records=[]
for item in json.loads(coupling.read_text())['channels']:
    s=item['states'][1]
    direct=np.array(s['direct']);relax=np.array(s['relaxation']);K=np.array(s['effective'])
    assert np.allclose(direct-relax,K,atol=1e-12)
    assert np.linalg.eigvalsh(relax).min()>-1e-9
    assert s['remaining_block_positive'] and s['full_index']==1
    vals,vectors=np.linalg.eigh(K);weights=vectors[:,0]**2
    assert np.allclose(weights,s['participation'],atol=1e-10)
    path=OLD/'Channels'/item['channel']/'roots.json';inputs.append(path)
    a,saddle,b=json.loads(path.read_text())
    forward=saddle['energy']-a['energy'];reverse=saddle['energy']-b['energy'];release=a['energy']-b['energy']
    assert min(forward,reverse)>0 and abs(reverse-forward-release)<1e-12
    records.append(dict(channel=item['channel'],frozen_background_min_eigenvalue_N_per_mm=float(np.linalg.eigvalsh(direct).min()),relaxed_min_eigenvalue_N_per_mm=float(vals[0]),min_individual_diagonal_N_per_mm=float(np.diag(K).min()),weights=weights.tolist(),effective_opening_count=float(1/(weights@weights)),forward_barrier_nJ=forward*1e6,reverse_same_saddle_barrier_nJ=reverse*1e6,release_nJ=release*1e6,reverse_to_forward_ratio=reverse/forward,source_energy_nJ=a['energy']*1e6,reference_strain=a['strain'],scope='Same stationary saddle, same registered specimen and imposed U. Reverse barrier uses this saddle only and is not the globally lowest return route.'))

rows=json.loads(loading.read_text())['N3_event1_S2']['points']
conditioning=[dict(strain=r['strain'],barrier_nJ=r['barrier_Nmm']*1e6,force_difference_N=r['states'][1]['force']-r['states'][0]['force'],equivalent_U_over_H_percent_per_nJ=1e-6*100/(80*abs(r['states'][1]['force']-r['states'][0]['force']))) for r in rows]
result=dict(channels=records,N3_local_inverse_conditioning=conditioning,source_hashes=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in inputs],new_calculation='Postprocessing of previously certified Hessians and stationary energies. No new equilibria, competing saddles, dynamics or count-controlled geometry scan.',findings={'all_five_frozen_background_curvatures_positive':all(r['frozen_background_min_eigenvalue_N_per_mm']>0 for r in records),'collective_saddles_with_positive_individual_diagonals':[r['channel'] for r in records if r['min_individual_diagonal_N_per_mm']>0],'count_monotonicity':'Not established; geometries are confounded and event dependence is visible within N2 and N4.','competing_slit_barrier_gap':'Not measured: requires multiple saddles from the same source at the same U.','return_probability':'Not computed; conservative directional barriers do not specify probabilities.'})
(QA/'DOF_COMPETITION.json').write_text(json.dumps(result,indent=2),encoding='utf8')

# Figure 1: physical geometry above, retained motions and dimension below.
f=plt.figure(figsize=(11.8,8.8),layout='constrained');grid=f.add_gridspec(2,3,height_ratios=[1.25,1])
COL=['#28689b','#df7b32','#2b9478','#85538f']
for j,n in enumerate([2,3,4]):
    ax=f.add_subplot(grid[0,j]);reg=json.loads((OLD/f'Geometry/N{n}/registration.json').read_text());p=reg['parameters'];bd=np.array(reg['reference_boundary_mm'])/p['W'];ax.add_patch(Polygon(bd,fc='#d4e0e7',ec='#263f4f',lw=1))
    for i,m in enumerate(reg['mouths_mm']):
        m=np.array(m)/p['W'];ax.plot(m[:,0],m[:,1],color=COL[i],lw=2)
        right=p['sides'][i]=='R'
        if right:ax.text(bd[:,0].max()+.32,m[:,1].mean(),f'S{i+1}',fontsize=10,va='center')
        else:ax.annotate(f'S{i+1}',xy=(m[:,0].mean(),m[:,1].mean()),xytext=(bd[:,0].max()+.32,m[:,1].mean()),fontsize=10,va='center',arrowprops=dict(arrowstyle='-',color='#6f7e87',lw=.6))
    ax.autoscale();ax.set(aspect='equal',xlabel='x/W',ylabel='y/W',title=f'{"abc"[j]}   {p["sides"]}  H/W={p["H"]/p["W"]:g}');ax.set_xticks([2] if n==2 else [0]);ax.tick_params(labelsize=11)
ax=f.add_subplot(grid[1,0]);ax.set_title('d   Opening and common lip rotation');ax.set_aspect('equal');ax.axis('off')
Sminus=np.array([0.,-.25]);Splus=np.array([0.,.25]);tau=.15;theta=.38
for sign,point,color in [(1,Splus,COL[1]),(-1,Sminus,COL[0])]:
    angle=tau+sign*theta/2;end=point+2.1*np.array([np.cos(angle),np.sin(angle)])
    ax.plot([point[0],end[0]],[point[1],end[1]],color=color,lw=2.8);ax.plot(*point,'o',color='#263f4f',ms=5);ax.plot(*end,'o',color='#263f4f',ms=5)
    ax.text(point[0]-.45,point[1],r'$S^+$' if sign==1 else r'$S^-$',fontsize=14);ax.text(end[0]+.08,end[1],r'$R^+$' if sign==1 else r'$R^-$',fontsize=14)
    C=point+np.array([1.1,sign*.95]);ax.plot([C[0],end[0]],[C[1],end[1]],'--',color='#6f7e87');ax.plot(*C,'o',color='#263f4f',ms=5);ax.text(C[0]-.3,C[1]+sign*.17,r'$C^+$' if sign==1 else r'$C^-$',fontsize=14)
ax.text(-.25,-1.85,r'$\theta_i=\chi_i^+-\chi_i^-$  (right slit)'+'\n'+r'$\tau_i=(\chi_i^++\chi_i^-)/2$',fontsize=14)
ax.set_xlim(-.7,2.9);ax.set_ylim(-2.05,1.95)
ax=f.add_subplot(grid[1,1]);ax.set_title('e   Carrier deformation coordinates');ax.axis('off')
t=np.linspace(0,1,150);ang=.12+.45*t*(1-t)+.18*t**2;X=np.r_[0,np.cumsum(np.cos(ang[:-1]))];Y=np.r_[0,np.cumsum(np.sin(ang[:-1]))];X*=3.1/X[-1];Y*=3.1/(len(t)-1)
ax.plot([0,3.1],[0,0],'--',color='#8f989e');ax.plot(X,Y,color=COL[0],lw=3)
for k in [0,-1]:
    xx=X[k];yy=Y[k];a=ang[k];ax.plot([xx-.4*np.cos(a),xx+.4*np.cos(a)],[yy-.4*np.sin(a),yy+.4*np.sin(a)],color=COL[1],lw=1.6)
ax.annotate('',xy=(3.1,-.35),xytext=(0,-.35),arrowprops=dict(arrowstyle='<->'));ax.text(1.3,-.65,r'$L_e$',fontsize=14)
ax.text(.05,1.0,r'$a_e$  material line extension'+'\n'+r'$\beta_e$  mean director rotation'+'\n'+r'$\phi_a,\phi_b$  end rotations',fontsize=14)
ax.text(.05,-1.12,'Curved response of a straight reference span',fontsize=11)
ax.set_xlim(-.4,3.6);ax.set_ylim(-1.45,1.9)
ax=f.add_subplot(grid[1,2]);ax.set_title('f   Compatible beam dimension');n=np.arange(2,5);ax.bar(n-.18,n,.36,color='#bbc4ca',label=r'Opening labels $n$');ax.bar(n+.18,9*n+9,.36,color=COL[0],label=r'Full compatible $9n+9$')
for nn in n:ax.text(nn+.18,9*nn+10,f'{9*nn+9}',ha='center',fontsize=12)
ax.set(xlabel='Number of slits n',ylabel='Coordinate count',xticks=n,ylim=(0,57));ax.legend(frameon=False,fontsize=11,loc='upper left')
save(f,'G1')

# Figure 12: same-state restrictions, modal participation, directional barriers and inverse conditioning.
f,axs=plt.subplots(2,2,figsize=(11,8),layout='constrained');labels=['2 / first','2 / second','3 / first','4 / first','4 / second'];x=np.arange(5)
ax=axs[0,0];ax.bar(x-.18,[r['frozen_background_min_eigenvalue_N_per_mm'] for r in records],.36,color='#8c9ca8',label='Frozen background');ax.bar(x+.18,[r['relaxed_min_eigenvalue_N_per_mm'] for r in records],.36,color=COL[0],label='Relaxed background');ax.axhline(0,color='black',lw=.7);ax.set_yscale('symlog',linthresh=.001);ax.set(xticks=x,xticklabels=labels,ylabel='Minimum curvature (N/mm)',title='a   Releasing the same background DOFs');ax.tick_params(axis='x',labelrotation=25,labelsize=10);ax.legend(frameon=False,fontsize=11)
ax=axs[0,1];bottom=np.zeros(5)
for i in range(4):
    weights=np.array([r['weights'][i] if i<len(r['weights']) else 0 for r in records]);ax.bar(x,weights,bottom=bottom,color=COL[i],label=f'S{i+1}');bottom+=weights
for j,r in enumerate(records):ax.text(j,1.04,f"{r['effective_opening_count']:.2f}",ha='center',fontsize=11)
ax.set(xticks=x,xticklabels=labels,ylim=(0,1.27),ylabel='Squared opening-direction weight',title=r'b   Participation  $N_{\rm eff}$ above bars');ax.tick_params(axis='x',labelrotation=25,labelsize=10);ax.legend(ncol=4,frameon=False,fontsize=10,loc='upper center',bbox_to_anchor=(.5,1.02))
ax=axs[1,0];ax.bar(x-.18,[r['forward_barrier_nJ'] for r in records],.36,color=COL[0],label=r'$A\to S$');ax.bar(x+.18,[r['reverse_same_saddle_barrier_nJ'] for r in records],.36,color=COL[1],label=r'$B\to S$');ax.set_yscale('log');ax.set(xticks=x,xticklabels=labels,ylabel='Candidate barrier (nJ)',title='c   Forward and return through the same saddle');ax.tick_params(axis='x',labelrotation=25,labelsize=10);ax.legend(frameon=False,fontsize=11)
ax=axs[1,1];ax.plot([r['strain']*100 for r in conditioning],[r['equivalent_U_over_H_percent_per_nJ'] for r in conditioning],'o-',color=COL[1],ms=4);ax.ticklabel_format(axis='y',style='sci',scilimits=(0,0));ax.set(xlabel='Compression U/H (%)',ylabel=r'Equivalent $\delta(U/H)$ (% per nJ)',title='d   Local energy-to-load conditioning for RRR');ax.text(.03,.9,r'$|\delta U|\simeq|\delta B|/|F_S-F_A|$',transform=ax.transAxes,fontsize=13)
save(f,'G12')
print(json.dumps({'channels':[{k:r[k] for k in ['channel','effective_opening_count','min_individual_diagonal_N_per_mm','reverse_to_forward_ratio']} for r in records],'findings':result['findings']},indent=2))
