"""Mesh/penalty robustness of specified reached shapes, not a new path proof."""
from pathlib import Path
import sys,json,argparse,time
import numpy as np
import matplotlib.tri as tri
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_controlled import Model,OUT,dump

def transfer(X,C,u,Y):
 finder=tri.Triangulation(X[:,0],X[:,1],C).get_trifinder();ix=finder(Y[:,0],Y[:,1]);out=np.zeros_like(Y)
 good=ix>=0;tt=X[C[ix[good]]];M=np.stack([tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]],axis=-1)
 w=np.linalg.solve(M,(Y[good]-tt[:,0])[...,None])[...,0]
 out[good]=u[C[ix[good],0]]*(1-w.sum(axis=1))[:,None]+u[C[ix[good],1]]*w[:,0,None]+u[C[ix[good],2]]*w[:,1,None]
 if not good.all():
  from scipy.spatial import cKDTree
  d,j=cKDTree(X).query(Y[~good]);
  if max(d)>1e-6:raise ValueError('Transfer outside identical polygon '+str(max(d)))
  out[~good]=u[j]
 return out

def run(name,targets,h,penalty):
 src=OUT/'Data'/name;r=json.loads((src/'curve.json').read_text());z=np.load(src/'mesh.npz');us=np.load(src/'states.npz')['U']
 p=json.loads((src/'registration.json').read_text())['parameters'];p.update(mesh_h=h,penalty=penalty)
 m=Model(p);folder=OUT/'Refinement'/(name+'_h'+str(h)+'_p'+str(penalty));folder.mkdir(parents=True,exist_ok=True)
 dump(folder/'registration.json',dict(parameters=p,source=name,scope='Relaxation at fixed U after interpolation of the reached coarse state. Tests persistence of this local shape, not path/transition-order convergence.'))
 np.savez_compressed(folder/'mesh.npz',X=m.X,C=m.C,mouth=m.mouth,bottom=m.bottom,top=m.top)
 rows=json.loads((folder/'curve.json').read_text()) if (folder/'curve.json').exists() else []
 states=list(np.load(folder/'states.npz')['U']) if rows else [];t0=time.time()
 for target in targets:
  i=int(np.argmin([abs(v['U']-target) for v in r]));U=r[i]['U']
  if abs(U-target)>1e-8:raise ValueError('Requested state absent '+str(target))
  if any(abs(v['U']-U)<1e-8 for v in rows):continue
  start=transfer(z['X'],z['C'],us[i],m.X);fallback=[]
  try:m.material.evaluate(start.ravel(),False)
  except ValueError:
   if not rows:raise
   start=states[-1].copy();last=rows[-1]['U']
   for intermediate in np.arange(last+.5,U-.01,.5):
    uu,aa,ii=m.solve(float(intermediate),start,maxiter=160,tol=2e-5)
    ss,_=m.stability(aa) if ii['converged'] else ({'positive_definite':False},None)
    fallback.append(dict(U_mm=float(intermediate),info=ii,stability=ss))
    if not ii['converged'] or not ss['positive_definite']:raise RuntimeError('Refined continuation failed '+str(intermediate))
    start=uu.reshape(-1,2)
  u,a,info=m.solve(U,start,maxiter=160,tol=2e-5)
  st,_=m.stability(a) if info['converged'] else ({'positive_definite':False},None)
  row=m.metrics(u,a,U);row.update(info);row.update(st);row['point_P_displacement_mm']=u.reshape(-1,2)[m.mouth[2,0]].tolist()
  row['coarse_gaps_mm']=r[i]['gaps'];row['gap_difference_mm']=(np.array(row['gaps'])-r[i]['gaps']).tolist();row['elapsed_s']=time.time()-t0
  row['fine_mesh_continuation_if_transfer_inverted']=fallback
  if info['converged'] and st['positive_definite']:row.update(m.condensed(u,a))
  rows.append(row);states.append(u.reshape(-1,2));dump(folder/'curve.json',rows);np.savez_compressed(folder/'states.npz',U=np.array(states))
  print(name,h,penalty,U,info,st['positive_definite'],'gaps',np.round(row['gaps'],3),flush=True)
 dump(folder/'status.json',dict(completed=all(r['converged'] and r['positive_definite'] for r in rows),nodes=len(m.X),elements=len(m.C),elapsed_s=time.time()-t0))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('names',nargs='+');ap.add_argument('--targets',nargs='+',type=float,default=[10.,14.]);ap.add_argument('--h',type=float,default=1.2);ap.add_argument('--penalty',type=float,default=80.);a=ap.parse_args()
 for n in a.names:run(n,a.targets,a.h,a.penalty)
