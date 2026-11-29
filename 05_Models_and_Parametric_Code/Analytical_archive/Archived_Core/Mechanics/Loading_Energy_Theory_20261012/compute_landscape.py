"""Loading-dependent conditional landscape on the registered N3 geometry.

Every coloured sample is an FE conditional equilibrium, not an interpolated
double-well fit. Only display interpolation between samples is permitted.
"""
from pathlib import Path
import sys,json,shutil,time
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'Geometry_Barrier_Revision_20261012'
sys.path.insert(0,str(OLD))
import source_geometry as sg
from conditional_channel import Channel
import numpy as np

def main():
 out=ROOT/'Landscape';out.mkdir(parents=True,exist_ok=True)
 # Isolate mesh QA writes from the previously frozen study.
 sg.ROOT=ROOT/'Model'
 dest=sg.ROOT/'Geometry/N3';dest.mkdir(parents=True,exist_ok=True)
 shutil.copy2(OLD/'Geometry/N3/registration.json',dest/'registration.json')
 folder=OLD/'Channels/N3_event1_S2'
 reg=json.loads((folder/'registration.json').read_text());p=reg['parameters']
 m=sg.SourceModel(p);base=np.load(folder/'root_1.npz')['U'].ravel()
 certified=json.loads((folder/'barrier_continuation.json').read_text())['points']
 strains=[.0291,.03,.0306,.0312,.0315,.0318]
 qgrid=np.unique(np.r_[np.linspace(-.26,.45,45),np.linspace(.55,3.5,32)])
 results=[];t0=time.time()
 for strain in strains:
  ref=min(certified,key=lambda r:abs(r['strain']-strain));assert abs(ref['strain']-strain)<1e-10
  path=out/f'row_{strain:.5f}.json'
  if path.exists():
   row=json.loads(path.read_text());results.append(row);continue
  ch=Channel(m,1,strain*p['H']);u=base.copy();samples=[];states=[]
  for q in qgrid:
   u,r=ch.solve(float(q),u);r['accepted']=r['conditional_residual']<2e-7 and r['conditional_positive_definite']
   samples.append(r);states.append(u.reshape(-1,2).copy())
   if not r['accepted']:print('unresolved',strain,q,r['conditional_residual'],flush=True)
  row=dict(strain=strain,reference=ref,samples=samples)
  sg.dump(path,row);np.savez_compressed(out/f'states_{strain:.5f}.npz',U=states,X=m.X,C=m.C,mouth=m.mouth)
  results.append(row)
  print('completed',strain,'accepted',sum(r['accepted'] for r in samples),'/',len(samples),'seconds',round(time.time()-t0,1),flush=True)
 sg.dump(out/'landscape.json',dict(parameters=p,rows=results,q_definition='Relative vertical mouth displacement at S2; all remaining degrees of freedom relaxed',method='Connected conditional branch, inherited original geometry. Residual and positive-definiteness checked at every grid sample. Not a global minimum over all basins.'))
 print('finished',round(time.time()-t0,1),flush=True)

if __name__=='__main__':main()
