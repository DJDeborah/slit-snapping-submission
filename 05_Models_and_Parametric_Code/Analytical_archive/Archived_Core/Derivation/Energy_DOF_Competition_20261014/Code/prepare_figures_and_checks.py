from pathlib import Path
import json,sys,shutil,hashlib,importlib.util
import numpy as np
import sympy as s
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
ROOT=Path(__file__).resolve().parents[1]
WORK=Path(r'H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence')
OLD=WORK/'Geometry_Barrier_Revision_20261012'; LAST=WORK/'Two_Slit_Energy_Story_20261013'
FIG=ROOT/'Figures'; FIG.mkdir(exist_ok=True); QA=ROOT/'QA';QA.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':12,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'savefig.bbox':'tight'})
def save(f,key):
 for ext in ['png','svg','pdf']:f.savefig(FIG/f'{key}.{ext}',dpi=240)
 plt.close(f)
sources={ 'G2':'F2_Two_Opening_Energy','G3':'F3_Deformation_and_Direction','G4':'F1_Opening_and_Reaction','G5':'S1_Loading_Energy_Map','G6':'F4_Barrier_Loading','G8':'F5_Spatial_Energy','G11':'F6_Numerical_Controls'}
for key,old in sources.items():
 for ext in ['png','svg','pdf']:shutil.copy2(LAST/'Figures'/f'{old}.{ext}',FIG/f'{key}.{ext}')
# Re-render only the old branch figure with the unified retained-coordinate name.
code=(LAST/'plot_results.py').read_text().replace('fixed q3 and q4','fixed ρ3 and ρ4')
scope={'__file__':str(LAST/'plot_results.py'),'__name__':'plot_archive'};exec(compile(code,'plot_archive','exec'),scope);scope['FIG']=FIG
scope['branches']()
for ext in ['png','svg','pdf']:(FIG/f'F7_Conditional_Branches.{ext}').replace(FIG/f'G9.{ext}')

f,axs=plt.subplots(1,4,figsize=(11.8,4.9),gridspec_kw={'width_ratios':[1,1,1,2.3]},layout='constrained')
for ax,n,letter in zip(axs,[2,3,4],'abc'):
 reg=json.loads((OLD/f'Geometry/N{n}/registration.json').read_text());p=reg['parameters'];bd=np.array(reg['reference_boundary_mm'])/p['W'];ax.add_patch(Polygon(bd,fc='#d4e0e7',ec='#263f4f',lw=.8))
 for i,m in enumerate(reg['mouths_mm']):
  m=np.array(m)/p['W'];ax.plot(m[:,0],m[:,1],color=scope['COL'][i],lw=2);ax.text(m[:,0].mean()+.3,m[:,1].mean(),f'S{i+1}',fontsize=9,va='center')
 ax.autoscale();ax.set(aspect='equal',xlabel='x/W',ylabel='y/W',title=f'{letter}   {p["sides"]}\nH/W = {p["H"]/p["W"]:g}');ax.set_xticks([2] if n==2 else [0])
ax=axs[3];ax.set_title('d   Right slit reference ports');ax.set_aspect('equal')
pts={'S−':(0,-.25),'S+':(0,.25),'R−':(2.4,-.25),'R+':(2.4,.25),'C−':(1.6,-1.25),'C+':(1.6,1.25)}
for aa,bb,col in [('S−','R−','#28689b'),('S+','R+','#df7b32'),('S−','S+','#666666'),('C−','R−','#666666'),('C+','R+','#666666')]:
 a=np.array(pts[aa]);b=np.array(pts[bb]);ax.plot([a[0],b[0]],[a[1],b[1]],color=col,lw=2 if aa.startswith('S') else 1.2,ls='--' if aa.startswith('C') else '-')
for name,pt in pts.items():ax.plot(*pt,'o',ms=5,color='#263f4f');ax.annotate(name,pt,xytext=(4,7 if name.endswith('+') else -16),textcoords='offset points',fontsize=11)
ax.annotate('',(2.4,.85),(0,.85),arrowprops=dict(arrowstyle='<->',color='.3'));ax.text(1.1,1.0,'arm length ℓ',ha='center',fontsize=10)
ax.text(.6,-2.0,'Initial straight arms\nFinite root gap h⁰\nC ports belong to the reduction',fontsize=10,ha='left',va='center')
ax.set(xlim=(-.45,3.1),ylim=(-2.6,1.9));ax.axis('off');save(f,'G1')

channels=['N2_event1_S1','N2_event2_S2','N3_event1_S2','N4_event1_S3','N4_event2_S2']
f,axs=plt.subplots(2,3,figsize=(12,7.5),layout='constrained');channel_records=[]
for ax,name,letter in zip(axs.flat,channels,'abcde'):
 dr=OLD/'Channels'/name;reg=json.loads((dr/'registration.json').read_text());rr=json.loads((dr/'roots.json').read_text());rows=json.loads((dr/'curve.json').read_text());p=reg['parameters'];i=reg['target_slit']-1;ea=rr[0]['energy'];x=np.array([r['q']+p['gaps'][i] for r in rows])/p['W'];y=np.array([r['energy']-ea for r in rows])*1000
 ax.plot(x,y,color='#315267');ax.set(xlabel=f'S{i+1} vertical separation / W',ylabel='Relative energy (μJ)',title=f'{letter}   N={reg["n"]}, event {reg["event_number"]}, U/H={reg["strain"]*100:g}%')
 for l,r in zip('ASB',rr):
  xx=(r['q']+p['gaps'][i])/p['W'];yy=(r['energy']-ea)*1000;ax.plot(xx,yy,'o',ms=4,color='#c56527');ax.annotate(l,(xx,yy),xytext=(4,8 if l!='S' else -14),textcoords='offset points',fontsize=9)
 ins=ax.inset_axes([.48,.52,.49,.37]);xs=(rr[1]['q']+p['gaps'][i])/p['W'];xa=(rr[0]['q']+p['gaps'][i])/p['W'];mask=(x>=xa-1e-7)&(x<=xs+(xs-xa)*.12);ins.plot(x[mask],y[mask]*1000,color='#315267');ins.plot([xa,xs],[0,(rr[1]['energy']-ea)*1e6],'o',ms=3,color='#c56527');ins.tick_params(labelsize=7);ins.set_title('Escape region (nJ)',fontsize=8);ins.set_ylim(-.1*(rr[1]['energy']-ea)*1e6,1.2*(rr[1]['energy']-ea)*1e6)
 channel_records.append(dict(channel=name,strain=reg['strain'],barrier_nJ=(rr[1]['energy']-ea)*1e6,release_uJ=(ea-rr[2]['energy'])*1000,indices=[r['full_negative_directions'] for r in rr]))
axs[1,2].axis('off');axs[1,2].text(.03,.8,'Same U in each panel\nA  stable source\nS  index-one saddle\nB  stable candidate target\n\nSmall barrier ≠ small release\nPanels use different vertical scales',fontsize=13,va='top');save(f,'G7')
(QA/'channels.json').write_text(json.dumps(channel_records,indent=2))

# Register all three observables directly to the saved nodal states.
reg=json.loads((OLD/'Geometry/N3/registration.json').read_text());p=reg['parameters'];mesh=np.load(OLD/'Geometry/N3/mesh.npz');X=mesh['X'];mouth=mesh['mouth'];u=np.load(OLD/'Loading/N3/states.npz')['U'];rows=json.loads((OLD/'Loading/N3/curve.json').read_text());xx=X[None,:,:]+u
d=xx[:,mouth[:,1]]-xx[:,mouth[:,0]];vertical=d[:,:,1];euclid=np.linalg.norm(d,axis=2)
normals=[]
for i,pair in enumerate(reg['lip_endpoints_mm']):
 tang=[]
 for m,r in pair:
  ids=[np.argmin(np.linalg.norm(X-np.array(pt),axis=1)) for pt in [m,r]];ids=sorted(ids,key=lambda k:X[k,0]);vec=xx[:,ids[1]]-xx[:,ids[0]];tang.append(vec/np.linalg.norm(vec,axis=1)[:,None])
 tv=tang[0]+tang[1];tv/=np.linalg.norm(tv,axis=1)[:,None];nv=np.c_[-tv[:,1],tv[:,0]];normals.append(np.sum(nv*d[:,i],axis=1))
normal=np.array(normals).T;arch=np.array([r['normal_gaps'] for r in rows]);normal_error=float(np.max(abs(normal-arch)));assert normal_error<1e-10
f,axs=plt.subplots(2,1,figsize=(9,5.5),sharex=True,layout='constrained');eps=np.array([r['strain'] for r in rows])*100;i=1
for a,label,col,ls in [(vertical,'Vertical separation v','#28689b','-'),(normal,'Normal aperture a','#df7b32','--'),(euclid,'Euclidean separation |R+ − R−|','#2b9478',':')]:axs[0].plot(eps,a[:,i]/p['W'],ls,color=col,label=label,lw=2)
axs[0].set(ylabel='Mouth distance / W',title='a   RRR middle slit from identical material markers');axs[0].legend(frameon=False,ncol=1,fontsize=11)
axs[1].plot(eps,(normal[:,i]-vertical[:,i])/p['W'],'--',color='#df7b32',label='(a − v) / W');axs[1].plot(eps,(euclid[:,i]-vertical[:,i])/p['W'],':',color='#2b9478',label='(|R+ − R−| − v) / W');axs[1].set(xlabel='Compression U/H (%)',ylabel='Difference / W',title='b   Rotation and sliding separate the observables');axs[1].legend(frameon=False);save(f,'G10')

# Independent exact and numerical algebra checks.
xi,L,EA,EI=s.symbols('xi L EA EI',positive=True);N=s.Matrix([[6*xi*(1-xi),1-4*xi+3*xi**2,-2*xi+3*xi**2]])
B=s.zeros(2,4);B[0,0]=1/L;B[1,1:4]=s.diff(N,xi)/L
K=s.integrate(B.T*s.diag(EA,EI)*B*L,(xi,0,1));expected=s.Matrix([[EA,0,0,0],[0,12*EI,-6*EI,-6*EI],[0,-6*EI,4*EI,2*EI],[0,-6*EI,2*EI,4*EI]])/L;assert s.simplify(K-expected)==s.zeros(4)
a,c,delta=s.symbols('a c delta',positive=True);xs=s.sqrt(a*delta/c);phi=lambda x:-a*delta*x+c*x**3/3;assert s.simplify(phi(-xs)-phi(xs)-4*a**s.Rational(3,2)*delta**s.Rational(3,2)/(3*s.sqrt(c)))==0
rng=np.random.default_rng(13);A=rng.normal(size=(5,5));Hzz=A.T@A+np.eye(5);Hzr=rng.normal(size=(5,2));Hrr=np.array([[1.,-2],[-2,1.]])
K=Hrr-Hzr.T@np.linalg.solve(Hzz,Hzr);H=np.block([[Hrr,Hzr.T],[Hzr,Hzz]]);T=np.block([[np.eye(2),np.zeros((2,5))],[-np.linalg.solve(Hzz,Hzr),np.eye(5)]]);err=float(np.max(abs(T.T@H@T-np.block([[K,np.zeros((2,5))],[np.zeros((5,2)),Hzz]]))));assert err<1e-12
frozen=ROOT.parent/'Inputs/frozen_models';signs=[];projerr=0.
for file in sorted(frozen.glob('*_model.json')):
 v=json.loads(file.read_text());rr=v['ref'];scale=v['S'];word='RR' if '_RR_' in file.name or file.name.startswith('RR_') else 'RL';arms=[]
 for i in range(2):
  sig=1 if word[i]=='R' else -1;sm=np.array(rr[f'S{i+1}m'])*scale;sp=np.array(rr[f'S{i+1}p'])*scale;rm=np.array(rr[f'R{2*i+1}'])*scale;rp=np.array(rr[f'R{2*i+2}'])*scale;lm=rm-sm;lp=rp-sp;assert sig*lm[0]>0 and sig*lp[0]>0 and max(abs(lm[1]),abs(lp[1]))<1e-10;arms.append([lm.tolist(),lp.tolist()])
  for _ in range(10):
   th,tau=rng.uniform(-.02,.5),rng.uniform(-.5,.5);rot=lambda t:np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]);hv=sp-sm;dv=rot(tau)@(hv+rot(sig*th/2)@lp-rot(-sig*th/2)@lm);aa=hv[1]+(np.linalg.norm(lp)+np.linalg.norm(lm))*np.sin(th/2);vv=aa*np.cos(tau)+(hv[0]+sig*(np.linalg.norm(lp)-np.linalg.norm(lm))*np.cos(th/2))*np.sin(tau);projerr=max(projerr,abs(dv[1]-vv),abs((rot(tau)@np.array([0,1]))@dv-aa))
 signs.append(dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),mouth_minus_root_mm=arms))
assert projerr<1e-12
# Observable-curvature identity on a nonlinear coordinate change, away from stationarity.
t=s.symbols('t',positive=True);q=s.symbols('q',positive=True);W=q**4/4;obs=q**2;Q=s.sqrt(t);force=(s.diff(W,q)/s.diff(obs,q)).subs(q,Q);chain=s.diff(W.subs(q,Q),t,2);pred=(s.diff(Q,t)**2*(s.diff(W,q,2)-force*s.diff(obs,q,2))).subs(q,Q);assert s.simplify(chain-pred)==0
report=dict(symbolic_checks=['quadratic director field stiffness integral','fold barrier coefficient and exponent','nonlinear observable force-curvature identity'],schur_congruence_max_abs_error=err,reference_models=len(signs),geometry_projection_max_abs_error_mm=projerr,normal_aperture_recompute_max_abs_error_mm=normal_error,reference_arm_records=signs,scope='Algebra, geometry and postprocessing checks; no new physical validation or equilibrium campaign.')
(QA/'DERIVATION_CHECKS.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='reference_arm_records'},indent=2))
