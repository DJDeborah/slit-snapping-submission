"""Exact local Schur complement for all slit mouth coordinates."""
from pathlib import Path
import sys,json,shutil
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'Geometry_Barrier_Revision_20261012'
sys.path.insert(0,str(OLD))
import source_geometry as sg
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
sg.ROOT=ROOT/'Model'
records=[]
for name in ['N2_event1_S1','N2_event2_S2','N3_event1_S2','N4_event1_S3','N4_event2_S2']:
 folder=OLD/'Channels'/name;reg=json.loads((folder/'registration.json').read_text());p=reg['parameters'];n=reg['n']
 dest=sg.ROOT/f'Geometry/N{n}';dest.mkdir(parents=True,exist_ok=True);shutil.copy2(OLD/f'Geometry/N{n}/registration.json',dest/'registration.json')
 m=sg.SourceModel(p);upper=2*m.mouth[:,1]+1;lower=2*m.mouth[:,0]+1
 zfree=np.array([i for i in m.free if i not in upper]);loc={int(v):i for i,v in enumerate(zfree)}
 P=coo_matrix((np.ones(len(zfree)+n),(np.r_[zfree,upper],np.r_[np.arange(len(zfree)),[loc[int(i)] for i in lower]])),shape=(m.ndof,len(zfree))).tocsr()
 rr=json.loads((folder/'roots.json').read_text());item=dict(channel=name,states=[])
 for idx,r in enumerate(rr):
  zz=np.load(folder/f'root_{idx+1}.npz');u=zz['U'].ravel();a=m.evaluate(u);K=a['H'];Kzz=(P.T@K@P).tocsc();lu=splu(Kzz,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True});d=lu.U.diagonal();err=lu.U-diags(d)@lu.L.T
  pd=bool(np.array_equal(lu.perm_r,lu.perm_c) and np.all(d>0) and np.linalg.norm(err.data)/np.linalg.norm(lu.U.data)<1e-9)
  cross=(P.T@K[:,upper]).toarray();direct=K[upper][:,upper].toarray();relax=cross.T@lu.solve(cross);eff=direct-relax;eff=.5*(eff+eff.T);e,v=np.linalg.eigh(eff);w=v[:,0]**2;w/=w.sum()
  item['states'].append(dict(label='ASB'[idx],direct=direct.tolist(),relaxation=relax.tolist(),effective=eff.tolist(),eigenvalues=e.tolist(),participation=w.tolist(),effective_negative_directions=int(sum(e<0)),remaining_block_positive=pd,full_index=r['full_negative_directions']))
  assert pd and sum(e<0)==r['full_negative_directions']
 records.append(item);print(name,[(r['label'],np.round(r['eigenvalues'],7).tolist(),np.round(r['participation'],3).tolist()) for r in item['states']],flush=True)
sg.dump(ROOT/'coupling_analysis.json',dict(channels=records,units='N/mm',coordinates='Relative vertical mouth displacements in mm; all other free DOFs statically condensed',interpretation='Local conservative coupling, not fitted hysteron switching interactions. Eigenvectors use the Euclidean metric in these same-unit opening coordinates.'))
