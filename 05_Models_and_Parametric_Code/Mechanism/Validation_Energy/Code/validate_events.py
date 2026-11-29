from pathlib import Path
import os,sys,json,shutil,hashlib,csv,time
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
OUT=Path(r'F:\CodexOutputs\日常小问题\Claude_Review_Implemented_20261112\Analysis\Validation_Energy')
CODE=OUT/'Code';DATA=OUT/'Data';FIG=OUT/'Figures'
for p in [CODE,DATA,FIG]:p.mkdir(parents=True,exist_ok=True)
SRC=Path(r'F:\CodexOutputs\Force_Energy_Motion_Event_Audit_20261030\Continuum\Frozen_Sources')
BASE=Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence')
for name in ['regular_continuum.py','continuum_energy_reference.py']:shutil.copy2(SRC/name,CODE/name)
shutil.copy2(BASE/'Uniform_Slit_Study_20261012/curved_geometry.py',CODE/'curved_geometry.py')
sys.path.insert(0,str(CODE))
import numpy as np
import curved_geometry as cg
from scipy.linalg import eigh

def dump(name,x):
 def clean(v):
  if isinstance(v,dict):return {k:clean(a) for k,a in v.items()}
  if isinstance(v,(list,tuple)):return [clean(a) for a in v]
  if isinstance(v,np.ndarray):return v.tolist()
  if isinstance(v,np.generic):return v.item()
  return v
 (DATA/name).write_text(json.dumps(clean(x),indent=2),encoding='utf-8')

reg=json.loads((SRC/'Geometry_N2_registration.json').read_text())
p=json.loads((SRC/'Loading_N2_registration.json').read_text())
z=np.load(SRC/'Loading_N2_states.npz');states=z['U']
mesh_source=BASE/'Geometry_Barrier_Revision_20261012/Geometry/N2/mesh.npz'
geo=np.load(mesh_source);X=geo['X'];C=geo['C'];mouth=geo['mouth']
def frozen_mesh(p):
 lips=[];sf=[]
 for i,pair in enumerate(reg['lip_endpoints_mm']):
  ids=[]
  for a,b in np.array(pair):
   vec=b-a;t=(X-a)@vec/(vec@vec);dist=np.linalg.norm(X-a-t[:,None]*vec,axis=1)
   ix=np.flatnonzero((dist<3e-5)&(t>=-1e-7)&(t<=1+1e-7));ids.append(ix[np.argsort(X[ix,0])])
  lips.append(ids);center=np.array(reg['mouths_mm'][i]).mean(0);sf.append((center,np.array([1.,0.]),np.array([0.,1.]),1 if p['sides'][i]=='R' else -1,p['gaps'][i]))
 bottom=np.flatnonzero(X[:,1]<1e-8);top=np.flatnonzero(X[:,1]>p['H']-1e-8);fixed=np.unique(np.r_[2*bottom,2*bottom+1,2*top,2*top+1])
 return X,C,lips,mouth,bottom,top,fixed,sf
cg.mesh=frozen_mesh;m=cg.UniformModel(p)
qnode=int(mouth[0,0])
def record(U,u,a,info=None):
 r=m.metrics(u,a,U);K=(a['H'][m.free][:,m.free]).toarray();K=(K+K.T)/2
 ev=eigh(K,subset_by_index=[0,1],check_finite=False,eigvals_only=True)
 r.update(x_Q=float(u.reshape(-1,2)[qnode,0]),minimum_curvature_N_per_mm=float(ev[0]),second_curvature_N_per_mm=float(ev[1]),residual_N=float(np.max(np.abs(a['gradient'][m.free]))))
 if info:r.update(info)
 return r

old=json.loads((SRC/'Loading_N2_curve.json').read_text());i0=22
u0=states[i0].ravel();a=m.evaluate(u0);r0=record(4.84,u0,a)
assert abs(a['energy']-old[i0]['energy'])<1e-9,(a['energy'],old[i0]['energy'])
assert abs(r0['force']-old[i0]['force'])<1e-8
dump('source_reconstruction.json',dict(parameters=p,source_point=r0,q_node=qnode,exact_mesh_nodes=len(X),exact_mesh_elements=len(C),source_energy_error=a['energy']-old[i0]['energy']))
print('EXACT SOURCE',len(X),len(C),'Qnode',qnode,'energy',r0['energy'],'residual',r0['residual_N'],flush=True)

rows=[r0];uu=[u0.copy()];loU=4.84;lou=u0.copy();hiU=None;hiu=None
for U in np.arange(4.842,5.062,.002):
 u,a,info=m.solve(float(U),lou,maxiter=200,tol=1e-8)
 r=record(float(U),u,a,info);r['step_mm']=.002
 rows.append(r);uu.append(u.copy())
 dump('E1_continuation_002.json',rows)
 dx=r['x_Q']-rows[-2]['x_Q']
 print('STEP',round(U,6),'xQ',round(r['x_Q'],7),'lambda',r['minimum_curvature_N_per_mm'],'res',r['residual_N'],flush=True)
 if dx>.20:
  hiU=float(U);hiu=u.copy();break
 if r['residual_N']>3e-7:raise RuntimeError('Unresolved source branch')
 loU=float(U);lou=u.copy()
if hiU is None:raise RuntimeError('No jump located in archived bracket')

brackets=[];saved=[];rejected_stationary_states=[]
for it in range(18):
 low=record(loU,lou,m.evaluate(lou));high=record(hiU,hiu,m.evaluate(hiu))
 brackets.append(dict(iteration=it,pre=low,post=high,bracket_mm=hiU-loU,delta_P=high['force']-low['force'],delta_energy=high['energy']-low['energy'],delta_x_Q=high['x_Q']-low['x_Q']))
 saved.append((lou.copy(),hiu.copy()))
 dump('E1_bracket_refinement.json',brackets)
 if hiU-loU<1.e-6:break
 mid=(loU+hiU)/2;u,a,info=m.solve(mid,lou,maxiter=250,tol=1e-9)
 r=record(mid,u,a,info)
 if r['residual_N']>3e-7:raise RuntimeError('Midpoint residual too high')
 if r['x_Q']-low['x_Q']>.20 or r['minimum_curvature_N_per_mm'] < -1e-9:
  # A converged stationary point can be a saddle. Do not advance it as the
  # pre-event equilibrium simply because the Newton residual is small.
  if r['minimum_curvature_N_per_mm'] < -1e-9:
   rejected_stationary_states.append(r)
   dump('E1_rejected_stationary_states.json',rejected_stationary_states)
   u,a,info=m.solve(mid,hiu,maxiter=250,tol=1e-10)
   landing=record(mid,u,a,info)
   assert landing['minimum_curvature_N_per_mm']>0 and landing['residual_N']<3e-7,landing
  hiU=mid;hiu=u
 else:loU=mid;lou=u
 print('BISECT',it,loU,hiU,'width',hiU-loU,flush=True)
uc,ac,_=m.solve(loU,hiu,maxiter=250,tol=1e-10)
candidate=record(loU,uc,ac);pre=brackets[-1]['pre']
assert candidate['minimum_curvature_N_per_mm']>0 and candidate['residual_N']<3e-7
same_input=dict(U_mm=loU,pre=pre,candidate=candidate,delta_P=candidate['force']-pre['force'],delta_energy=candidate['energy']-pre['energy'],delta_x_Q=candidate['x_Q']-pre['x_Q'])
np.savez_compressed(DATA/'E1_refined_states.npz',X=X,C=C,mouth=mouth,before=lou.reshape(-1,2),after=hiu.reshape(-1,2),same_input_candidate=uc.reshape(-1,2),u_continuation=np.array(uu).reshape(-1,len(X),2),U_continuation=[r['U'] for r in rows])
dump('E1_summary.json',dict(old_bracket=[4.84,5.06],old_delta_energy=old[23]['energy']-old[22]['energy'],final=brackets[-1],same_input=same_input,interpretation='Quasistatic numerical branch jump bracket on unchanged archived mesh, constitutive law, contact and boundary conditions. Pre-event curvature remains positive to a contact-active-set change; this is not demonstrated to be a smooth zero-eigenvalue fold. No physical-time trajectory or unique dynamic landing is established.'))
os.environ['MPLCONFIGDIR']=str(CODE/'mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.labelsize':11,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'stix'})
fig,axes=plt.subplots(1,3,figsize=(10.8,3.05));fig.subplots_adjust(left=.08,right=.985,bottom=.23,top=.88,wspace=.4)
xx=np.array([v['U'] for v in rows]);last=brackets[-1]
for ax,field,ylab in zip(axes,['force','x_Q','energy'],[r'Reaction $P$ (N)',r'Material-point motion $x_Q$ (mm)',r'Stored energy $E$ (N mm)']):
 ax.plot(xx[:-1],[r[field] for r in rows[:-1]],color='#217C87',lw=1.5)
 ax.plot([pre['U'],candidate['U']],[pre[field],candidate[field]],color='#923F64',lw=1.4,ls='--')
 ax.scatter([pre['U']],[pre[field]],facecolors='white',edgecolors='#217C87',s=34,zorder=4)
 ax.scatter([candidate['U']],[candidate[field]],c='#923F64',s=25,zorder=4)
 ax.set(xlabel=r'Compression $U$ (mm)',ylabel=ylab,xlim=(4.83,4.935))
for ax,ch in zip(axes,'abc'):ax.text(-.19,1.06,ch,transform=ax.transAxes,fontweight='bold',fontsize=13)
axes[0].text(.03,.08,r'$\Delta P$ = '+f'{same_input["delta_P"]:.5f} N',transform=axes[0].transAxes,fontsize=9)
axes[1].text(.03,.84,r'$\Delta x_Q$ = '+f'{same_input["delta_x_Q"]:.3f} mm',transform=axes[1].transAxes,fontsize=9)
axes[2].text(.03,.1,r'$\Delta E$ = '+f'{same_input["delta_energy"]:.6f} N mm',transform=axes[2].transAxes,fontsize=9)
for ext in ['png','pdf','svg']:fig.savefig(FIG/('Main4_E1_refined.'+ext),dpi=400,bbox_inches='tight',pad_inches=.07)
plt.close(fig)
fig,axes=plt.subplots(1,3,figsize=(10.8,3.05));fig.subplots_adjust(left=.08,right=.985,bottom=.24,top=.88,wspace=.4)
axes[0].plot(xx[:-1],np.array([r['minimum_curvature_N_per_mm'] for r in rows[:-1]])*1e5,'o-',c='#217C87',ms=3,lw=1);axes[0].set(xlabel=r'$U$ (mm)',ylabel=r'Lowest curvature ($10^{-5}$ N/mm)')
width=np.array([.22]+[r['bracket_mm'] for r in brackets]);de=np.array([old[23]['energy']-old[22]['energy']]+[r['delta_energy'] for r in brackets]);axes[1].semilogx(width,de,'o-',c='#923F64',ms=3);axes[1].axhline(0,c='0.6',lw=.7);axes[1].set(xlabel=r'Input bracket $\delta U$ (mm)',ylabel=r'Endpoint $\Delta E$ (N mm)');axes[1].invert_xaxis()
axes[2].semilogx(width[1:],de[1:],'o-',c='#923F64',ms=3);axes[2].axhline(same_input['delta_energy'],c='0.5',ls=':',lw=1);axes[2].set(xlabel=r'Input bracket $\delta U$ (mm)',ylabel=r'Endpoint $\Delta E$ (N mm)');axes[2].invert_xaxis()
for ax,ch in zip(axes,'abc'):ax.text(-.19,1.06,ch,transform=ax.transAxes,fontweight='bold',fontsize=13)
for ext in ['png','pdf','svg']:fig.savefig(FIG/('SI_E1_refinement_audit.'+ext),dpi=400,bbox_inches='tight',pad_inches=.07)
plt.close(fig)
shutil.copy2(Path(__file__),CODE/Path(__file__).name)
print('DONE E1',brackets[-1]['bracket_mm'],same_input,flush=True)
