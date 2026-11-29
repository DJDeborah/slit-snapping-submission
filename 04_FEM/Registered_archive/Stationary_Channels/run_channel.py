"""Conditional channel on a saved original-geometry loading branch.

All remaining slit DOFs relax. The coordinate q is the vertical relative
mouth displacement, not an optical opening threshold or a slit index.
"""
from source_geometry import *
from conditional_channel import Channel
from postprocess_uniform import classify
from scipy.sparse.linalg import splu
from scipy.sparse import diags

def certificate(m,u,row):
 a=m.evaluate(u);K=a['H'][m.free][:,m.free].tocsc();lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True});d=lu.U.diagonal();err=lu.U-diags(d)@lu.L.T
 same=bool(np.array_equal(lu.perm_r,lu.perm_c));rel=float(np.linalg.norm(err.data)/np.linalg.norm(lu.U.data));res=float(max(abs(a['gradient'][m.free])))
 row.update(full_negative_directions=int(sum(d<0)),full_residual=res,LDL_residual=rel,same_permutation=same,stationary_verified=same and rel<1e-9 and res<3e-7)
 return row

def run(n,event=0,site_override=None):
 folder=ROOT/f'Loading/N{n}';p=json.loads((folder/'registration.json').read_text());rows=json.loads((folder/'curve.json').read_text());summary=classify(p,rows);events=summary['jump_candidates'];dump(folder/'classification.json',summary)
 if len(events)<=event:raise ValueError('No such resolved jump: '+str(events))
 ev=events[event];k=ev['frame'];site=site_override if site_override is not None else ev['newly_developed_sites'][0]-1
 m=SourceModel(p);states=np.load(folder/'states.npz')['U'];u=states[k-1].ravel();U=rows[k-1]['U'];u,a,info=m.solve(U,u,maxiter=240,tol=1e-9)
 if not info['converged']:raise ValueError('Source refinement failed')
 ch=Channel(m,site,U);q0=float(u[ch.up]-u[ch.lo]);qpost=float(states[k].ravel()[ch.up]-states[k].ravel()[ch.lo]);dq=max(.12*p['W'],qpost-q0);qend=q0+1.5*dq
 name=f'N{n}_event{event+1}_S{site+1}';out=ROOT/'Channels'/name;out.mkdir(parents=True,exist_ok=True)
 grid=np.unique(np.r_[np.linspace(q0,qend,81),np.linspace(q0,q0+min(.06*p['W'],qend-q0),41)])
 rr=[];uu=[]
 for j,q in enumerate(grid):
  u,r=ch.solve(q,u);rr.append(r);uu.append(u.reshape(-1,2).copy());dump(out/'curve.json',rr)
  if j%15==0:print(name,j,'q',q,'Q',r['Q'],'k',r['relaxed_curvature'],'res',r['conditional_residual'],flush=True)
  if r['conditional_residual']>2e-7 or not r['conditional_positive_definite']:break
 np.savez_compressed(out/'states.npz',U=np.array(uu),X=m.X,C=m.C,mouth=m.mouth)
 roots=[]
 if rr and abs(rr[0]['Q'])<1e-7:
  r=certificate(m,uu[0].ravel(),dict(rr[0]));roots.append(r);np.savez_compressed(out/'root_1.npz',U=uu[0],X=m.X,C=m.C,mouth=m.mouth)
 for j in range(1,len(rr)):
  if rr[j-1]['Q']*rr[j]['Q']>=0:continue
  if abs(rr[j-1]['Q'])<1e-8 and j==1:continue
  lo,hi=rr[j-1]['q'],rr[j]['q'];qlow=rr[j-1]['Q'];q=(lo+hi)/2;u=uu[j-1].ravel()
  for it in range(30):
   u,r=ch.solve(q,u)
   if abs(r['Q'])<1e-9 and r['conditional_residual']<2e-7:break
   if r['Q']*qlow>0:lo=q;qlow=r['Q']
   else:hi=q
   trial=q-r['Q']/r['relaxed_curvature'];q=trial if lo<trial<hi else (lo+hi)/2
  r=certificate(m,u,r)
  if r['stationary_verified'] and all(abs(z['q']-r['q'])>1e-5 for z in roots):
   roots.append(r);np.savez_compressed(out/f'root_{len(roots)}.npz',U=u.reshape(-1,2),X=m.X,C=m.C,mouth=m.mouth)
 dump(out/'roots.json',roots)
 dump(out/'registration.json',dict(n=n,event_number=event+1,target_slit=site+1,compression=U,strain=U/p['H'],parameters=p,loading_event=ev,source_frame=k-1,post_frame=k,q_definition='vertical relative mouth displacement u_y_upper-u_y_lower; other DOFs relaxed',full_scan=len(rr)==len(grid),certified_indices=[z['full_negative_directions'] for z in roots],source_geometry_registration=str(ROOT/f'Geometry/N{n}/registration.json')))
 print('ROOTS',name,[(z['q'],z['full_negative_directions'],z['full_residual']) for z in roots],flush=True)

if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0,int(sys.argv[3])-1 if len(sys.argv)>3 else None)
