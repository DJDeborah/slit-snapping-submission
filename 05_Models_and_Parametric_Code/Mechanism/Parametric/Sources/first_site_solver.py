from pathlib import Path
import os,sys,time,json,itertools,types,copy
for x in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[x]='1'
sys.dont_write_bytecode=True
sys.path.insert(0,r'F:\CodexOutputs\MultiSlit_Experimental_Demo_and_Branches_20261028\Branches\SourceArchive\Code')
import silicone_beam as beam
import numpy as np
from scipy.optimize import root,brentq
from scipy.linalg import null_space
OUT=Path(__file__).resolve().parents[1]
def make(cfg):
 y=np.array(cfg.get('positions',[16,cfg.get('y2',28),40,cfg.get('y4',52),64]))/.8
 side=np.array([1 if c=='R' else -1 for c in cfg.get('arch','RLRLR')]);n=len(side)
 W=beam.WIDTH/.8;radius=beam.RADIUS/.8;kerf=beam.KERF/.8;lig=beam.LIGAMENT/.8
 xy=np.array([[-W/2,0],[W/2,0],[W/2,100],[-W/2,100]])
 geom=dict(architecture=cfg.get('arch','RLRLR'),boundary_node_xy_mm={str(i):p.tolist() for i,p in enumerate(xy)},boundary_edges_node_labels=[[0,1],[1,2],[2,3],[3,0]],slits=[])
 for i,yy in enumerate(y):
  head=np.array([-side[i]*(W/2-lig-radius),yy]);mouth=np.array([[side[i]*W/2,yy-kerf/2],[side[i]*W/2,yy+kerf/2]])
  geom['slits'].append(dict(sigma_R_plus_L_minus=int(side[i]),source_CAD_slit=dict(head_center_mm=head.tolist()),actual_node_sets=dict(MOUTH_LOWER=dict(mean_xy_mm=mouth[0].tolist()),MOUTH_UPPER=dict(mean_xy_mm=mouth[1].tolist()),TIP_WALL=dict(mean_xy_mm=(head+[-side[i]*radius,0]).tolist()))))
 old=beam.nm.geometry;beam.nm.geometry=lambda _:geom
 try:base=beam.nm.NSlitBeam('study',pr=2,rule='uniform',coupling='signed',enriched=True,ports='effective',boundary='core_clamped')
 finally:beam.nm.geometry=old
 for e,(aa,bb) in enumerate(base.elastic):
  L=np.linalg.norm(base.ref[bb]-base.ref[aa])*base.scale_length_mm;d=np.zeros((2,base.N));d[:,base.BIDX[e]]=-1
  if aa in base.DIDX:d[0,base.DIDX[aa]]=1
  if bb in base.DIDX:d[1,base.DIDX[bb]]=1
  base.K[e,e]+=base.params['emod']*(W-8)*L
  base.K+=d.T@(base.params['emod']*(W**3-8**3)/(12*L)*np.array([[4.,2.],[2.,4.]]))@d
 m=beam.PolynomialNSlitBeam(base,degree=cfg.get('degree',4),quadrature=cfg.get('quad',16))
 for e,(aa,bb) in enumerate(m.elastic):
  L=np.linalg.norm(m.ref[bb]-m.ref[aa])*m.scale_length_mm
  m.K[m.POLYIDX[e],m.POLYIDX[e]]+=m.params['emod']*(W**3-8**3)/(12*L)
 for j in range(m.base_N):
  if j>=m.ne and j not in m.TIDX:m.bounds[j]=(-np.pi,np.pi)
 m.calc=types.MethodType(beam.fast_calc,m);m.cacheq=None
 if cfg.get('alpha_ratio',1)!=1:
  i=cfg.get('target',2)-1;ratio=cfg['alpha_ratio']
  for j in (0,1):
   rel=np.zeros(m.N);rel[m.GIDX[i]]=1;rel[m.TIDX[i]]=(-1 if j==0 else 1)*side[i]/2;rel[m.DIDX['C%d%s'%(i+1,'m' if j==0 else 'p')]]=-1
   m.K+=(ratio-1)*m.params['alpha'][i]*np.outer(rel,rel)
  m.params['alpha'][i]*=ratio
 if cfg.get('e',0):
  m.closure=types.MethodType(lambda self,q,U:self.calc(q)[0].sum(axis=0)+self.Jlinear@q-np.array([cfg['e']/.8,100.])/self.scale_length_mm+np.array([0.,U/self.scale_length_mm]),m)
 return m

def curvature(m,y,chart):
 J,H=m.derivatives(y[:m.N]);A,_=m.active(chart);Z=null_space(np.vstack([J,A]));HL=m.energy_egh(y[:m.N])[2]+np.einsum('k,kij->ij',y[m.N:m.N+2],H)
 return np.linalg.eigvalsh(Z.T@HL@Z)[0]
def condense(m,y,U):
 n=m.nslit;M=m.jacobian(y,'C'*n,U/.8);rhs=np.zeros((len(y),n+1));rhs[m.N+1,0]=-1/(.8*m.scale_length_mm);rhs[m.N+2:,1:]=np.eye(n);dy=np.linalg.solve(M,rhs)
 return -dy[m.N+2:,0],-dy[m.N+2:,1:]
def cone_min(K):
 best=np.inf
 for n in range(1,len(K)+1):
  for ix in itertools.combinations(range(len(K)),n):
   ev,V=np.linalg.eigh(K[np.ix_(ix,ix)])
   for k in range(n):
    if np.all(V[:,k]>=-1e-9) or np.all(V[:,k]<=1e-9):best=min(best,float(ev[k]))
 return best

def evaluate(cfg,keep=False):
 t=time.time();res=dict(cfg);trace=[]
 try:
  m=make(cfg);ch='C'*m.nslit;q=np.zeros(m.N);maxerr=0.;bounds=np.array(m.bounds)
  for U in np.arange(0,4.0001,.5):
   r=m.solve_chart(q,ch,U/.8);q=r[0][:m.N]
   if r[3]>1e-8:raise ValueError('preparation_root_failure')
  y=r[0];p=-y[m.N+2:];ev=r[2]
  seat_bv=max(float(np.max(bounds[:,0]-q)),float(np.max(q-bounds[:,1])),0.)
  res.update(p_seat=p.tolist(),lambda_seat=float(ev),kkt_seat=r[3],seat_bound_violation=seat_bv)
  if seat_bv>1e-7:res.update(status='seat_model_bound',first='MB');return res
  if np.min(p)<=1e-8:res.update(status='not_seated',first='NS');return res
  if ev<=1e-8:res.update(status='unstable_seat',first='IS');return res
  lastU=4.;last=y.copy();lastp=p.copy();lastE=ev;mine=ev
  trace.append([4.,*p,ev])
  step=cfg.get('step',.2)
  for U in np.arange(4+step,cfg.get('umax',18)+step/2,step):
   rr=root(lambda yy:m.residual(yy,ch,U/.8),last,jac=lambda yy:m.jacobian(yy,ch,U/.8),tol=2e-10);y=rr.x
   err=float(np.max(abs(m.residual(y,ch,U/.8))));maxerr=max(maxerr,err)
   if err>1e-8:raise ValueError('continuation_root_failure')
   if np.max(abs(y[:m.N]-last[:m.N]))>.5:raise ValueError('branch_step_too_large')
   ev=curvature(m,y,ch);p=-y[m.N+2:];trace.append([float(U),*p,float(ev)])
   if np.min(p)<=0 or ev<=0:
    def solve(v):
     rr=root(lambda z:m.residual(z,ch,v/.8),last,jac=lambda z:m.jacobian(z,ch,v/.8),tol=1e-11)
     if np.max(abs(m.residual(rr.x,ch,v/.8)))>1e-8:raise ValueError('event_root_failure')
     return rr.x
    roots=[]
    for j in range(m.nslit):
     if lastp[j]>0 and p[j]<=0:roots.append((brentq(lambda v:-solve(v)[m.N+2+j],lastU,U,xtol=1e-10),j))
    if ev<=0:roots.append((brentq(lambda v:curvature(m,solve(v),ch),lastU,U,xtol=1e-10),-1))
    ue,jj=min(roots);ye=solve(ue);pe=-ye[m.N+2:];ee=curvature(m,ye,ch);err=float(np.max(abs(m.residual(ye,ch,ue/.8))))
    weak=np.flatnonzero(abs(pe)<1e-10).tolist()
    if jj==-1:dpu=np.full(m.nslit,np.nan);K=np.full((m.nslit,m.nslit),np.nan);kcone=np.nan
    else:dpu,K=condense(m,ye,ue);kcone=cone_min(K[np.ix_(weak,weak)]) if weak else np.nan
    status='closed_instability' if jj==-1 else 'release'
    first='B' if jj==-1 else '+'.join('S%d'%(j+1) for j in weak)
    bviol=max(float(np.max(bounds[:,0]-ye[:m.N])),float(np.max(ye[:m.N]-bounds[:,1])),0.)
    res.update(status=status,first=first,Uc=float(ue),p_event=pe.tolist(),dp_dU=dpu.tolist(),lambda_closed=float(ee),min_lambda_path=float(min(mine,ee)),kappa_cone=float(kcone),K_open=K.tolist(),max_kkt=max(maxerr,err),bound_violation=bviol,sec=time.time()-t)
    if bviol>1e-7:res.update(status='event_model_bound',first='MB')
    if keep:res.update(q_event=ye[:m.N].tolist(),y_event=ye.tolist(),trace=trace)
    return res
   if np.any(y[:m.N]<bounds[:,0]-1e-7) or np.any(y[:m.N]>bounds[:,1]+1e-7):raise ValueError('model_bound_reached')
   mine=min(mine,ev);lastU=U;last=y;lastp=p;lastE=ev
  res.update(status='no_event',first='NE',max_kkt=maxerr)
 except Exception as ex:res.update(status='unresolved',first='?',error=str(ex))
 if keep:res['trace']=trace
 return res
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 args=sys.argv[1:]
 cfgs=[]
 if not args or args[0]=='pilot':
  for y2,e in itertools.product([20.8,28.,35.2],[-12,-6,0,6,12]):cfgs.append(dict(kind='offset',y2=y2,y4=59.2,e=e))
  for y2,a in itertools.product([20.8,28.,35.2],[.03,.1,.3,1,3,10,30]):cfgs.append(dict(kind='alpha',y2=y2,y4=59.2,alpha_ratio=a))
  for tail in itertools.product('RL',repeat=4):cfgs.append(dict(kind='direction',y2=28.,y4=52.,arch='R'+''.join(tail)))
  name='pilot'
 else:
  name=args[0];cfgs=json.loads((OUT/(name+'_configs.json')).read_text('utf8'))
 result=[]
 with ProcessPoolExecutor(3) as pool:
  for z in pool.map(evaluate,cfgs,chunksize=1):
   result.append(z)
   if len(result)%25==0 or z['status']=='unresolved':print(json.dumps(dict(done=len(result),total=len(cfgs),last={k:v for k,v in z.items() if k in ['kind','y2','y4','alpha_ratio','arch','status','first','Uc','error']})),flush=True)
 (OUT/(name+'_results.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=True),encoding='utf8')
 print('DONE',name,len(result),flush=True)
