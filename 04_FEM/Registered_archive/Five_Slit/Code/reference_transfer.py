"""Reference elastic transfer, with direct constrained minimization verification."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.sparse import bmat,csc_matrix
from scipy.sparse.linalg import splu,spsolve
OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(OUT.parent/'Controlled_Multislit_Spacing_20261020'/'Code'))
from run_controlled import Model,kernel,dump
def calculate(side,spans,h=2.):
 p=kernel.defaults(5);p.update(H=100.,W=12.5,depth=1.,cut_ratio=10.7/12.5,head_ratio=.2/12.5,gaps=[.3]*5,
   positions=(np.r_[20,20+np.cumsum(spans)]/100).tolist(),sides=side,mesh_h=h,symmetric_mesh=True)
 m=Model(p);a=m.material.evaluate(np.zeros(m.ndof));H=a['H'][m.free][:,m.free].tocsc();D=np.zeros((5,m.ndof))
 for i,(lo,up) in enumerate(m.mouth):
  v=m.X[up]-m.X[lo];v/=np.linalg.norm(v);D[i,2*up:2*up+2]=v;D[i,2*lo:2*lo+2]=-v
 D=D[:,m.free];lu=splu(H);HD=lu.solve(D.T);K=np.linalg.inv(D@HD)
 T=HD@K;Q=np.zeros((2,m.ndof));Q[0,2*m.mouth[0,0]]=1;Q[1,2*m.mouth[0,0]+1]=1;Q=Q[:,m.free];J=Q@T
 # Independent saddle-point solve with all five unit mouth-increment vectors.
 block=bmat([[H,csc_matrix(D.T)],[csc_matrix(D),None]],format='csc')
 direct=splu(block).solve(np.vstack([np.zeros((len(m.free),5)),np.eye(5)]))
 return dict(sides=side,spacings_mm=spans,mesh_h_mm=h,K_N_per_mm=K,
   normalized_K=K/np.sqrt(np.outer(np.diag(K),np.diag(K))),J_Qa_mm_per_mm=J,
   constraint_residual_max=float(np.max(abs(D@T-np.eye(5)))),
   relative_direct_constrained_solution_error=float(np.linalg.norm(T-direct[:len(m.free)])/np.linalg.norm(T)),
   positive_eigenvalues_K=np.linalg.eigvalsh(K),
   reference_free_residual_N=float(np.max(abs(a['gradient'][m.free]))),
   scope='Pure elastic unloaded reference with positive finite kerf and fixed end displacements. Uses material Hessian only, excluding the legacy local-contact kernel. Local elastic redistribution only; not a finite-snap prediction.')
def main():
 cases={f's{s}':('RLRLR',[s,30-s,30-s,s]) for s in [6,8,10,12,15,20,24]}
 cases.update({s:(s,[15]*4) for s in ['RRLLR','RRLRL','RLRRL','RRRLL']})
 result={}
 for name,(side,spans) in cases.items():
  result[name]=calculate(side,spans);print(name,flush=True)
 result['s6_fine']=calculate('RLRLR',[6,24,24,6],1.2)
 result['s24_fine']=calculate('RLRLR',[24,6,6,24],1.2)
 dump(OUT/'reference_transfer.json',result)
if __name__=='__main__':main()
