from pathlib import Path
import sys,json,copy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_controlled import Model,params,OUT,dump
from continuum_energy import ContinuumEnergy

def audit(name='A_uniform',frame=5):
 f=OUT/'Data'/name;reg=json.loads((f/'registration.json').read_text());m=Model(reg['parameters'])
 states=np.load(f/'states.npz')['U'];u=states[min(frame,len(states)-1)].ravel();a=m.evaluate(u)
 rng=np.random.RandomState(912);d=np.zeros(m.ndof);d[m.free]=rng.normal(size=len(m.free));d/=np.linalg.norm(d)
 checks=[]
 for eps in [1e-4,1e-5,1e-6]:
  ap=m.evaluate(u+eps*d,False);am=m.evaluate(u-eps*d,False)
  fd=(ap['gradient']-am['gradient'])/(2*eps);ref=a['H']@d
  checks.append(dict(epsilon_mm=eps,hessian_direction_relative_error=float(np.linalg.norm(fd-ref)/np.linalg.norm(ref)),
      energy_direction_absolute_error=float(abs((ap['energy']-am['energy'])/(2*eps)-a['gradient']@d))))
 component=[]
 for offset in [0.,1e-3]:
  w=u+offset*d
  for label,fn in [('material',m.material.evaluate),('contact',m.contact)]:
   aa=fn(w,True)
   for eps in [1e-5,1e-7,1e-9]:
    ap=fn(w+eps*d,False);am=fn(w-eps*d,False);fd=(ap['gradient']-am['gradient'])/(2*eps);ref=aa['H']@d
    component.append(dict(component=label,offset_mm=offset,epsilon_mm=eps,relative_error=float(np.linalg.norm(fd-ref)/max(np.linalg.norm(ref),1e-15))))
 mirror=copy.deepcopy(m);mirror.X[:,0]*=-1
 mirror.material=ContinuumEnergy(mirror.X,mirror.C,m.p['C10'],m.p['D1'],m.p['depth'])
 mirror.contact_samples=[(sl[::-1],ma[::-1],si,we[::-1],pa[::-1]) for sl,ma,si,we,pa in m.contact_samples]
 um=u.reshape(-1,2).copy();um[:,0]*=-1;ar=mirror.evaluate(um.ravel());gref=a['gradient'].reshape(-1,2).copy();gref[:,0]*=-1
 result=dict(case_id=name,frame=min(frame,len(states)-1),derivative_checks=checks,component_checks=component,
 mirror_energy_absolute_error=float(abs(a['energy']-ar['energy'])),mirror_gradient_relative_error=float(np.linalg.norm(ar['gradient']-gref.ravel())/max(np.linalg.norm(gref),1e-12)),
 mirror_scope='Exact x-reflection of actual mesh and all oriented contact polylines; does not test remeshing convergence.',
 free_residual_N=float(abs(a['gradient'][m.free]).max()),plane_stress_residual=float(a['plane_stress_residual']))
 dump(OUT/'numerical_kernel_audit.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':audit()
