from pathlib import Path
import sys,json,hashlib
import numpy as np
OUT=Path(__file__).resolve().parents[1];BASE=OUT.parent/'Controlled_Multislit_Spacing_20261020'
sys.path.insert(0,str(BASE/'Code'))
from run_controlled import Model,kernel,dump
import prepare_abaqus as native
RUN=Path('F:/codex-home%/abaqus-runs/multislit_complete_writing_20261020')
CASES={
 'span8':dict(spans=[8,22,22,8]),
 'span12':dict(spans=[12,18,18,12]),
 'staggered6':dict(spans=[6,24,6,24]),
 'dir_RRLRL':dict(spans=[15]*4,sides='RRLRL'),
 'dir_RLRRL':dict(spans=[15]*4,sides='RLRRL'),
 'grouped6_P10':dict(spans=[6,6,24,24],penalty_scale=10),
 'ends6_P10':dict(spans=[6,24,24,6],penalty_scale=10),
 'middle6_P10':dict(spans=[24,6,6,24],penalty_scale=10),
 'ends6_fine':dict(spans=[6,24,24,6],mesh_h=1.2),
 'middle6_fine':dict(spans=[24,6,6,24],mesh_h=1.2),
 'ends6_seed_plus':dict(spans=[6,24,24,6],imperfection_mm=.02),
 'ends6_seed_minus':dict(spans=[6,24,24,6],imperfection_mm=-.02),
}
def main():
 native.OUT=OUT;native.RUN=RUN;manifest={}
 for name,spec in CASES.items():
  centers=np.r_[20,20+np.cumsum(spec['spans'])];side=spec.get('sides','RLRLR');h=spec.get('mesh_h',2.);eps=spec.get('imperfection_mm',0.)
  p=kernel.defaults(5);p.update(case_id=name,H=100.,W=12.5,depth=1.,cut_ratio=10.7/12.5,head_ratio=.2/12.5,gaps=[.3]*5,
   positions=(centers/100).tolist(),sides=side,mesh_h=h,symmetric_mesh=True)
  m=Model(p);X=m.X.copy();X[:,0]+=eps*np.sin(2*np.pi*X[:,1]/100)
  f=OUT/'Data'/name;f.mkdir(parents=True,exist_ok=True)
  np.savez_compressed(f/'mesh.npz',X=X,C=m.C,mouth=m.mouth,top=m.top,bottom=m.bottom)
  registration=dict(parameters=p,axial_spacings_mm=spec['spans'],centers_mm=centers,end_margins_mm=[20,20],
   boundary='Full bottom ux=uy=0; full top ux=0 and prescribed uy. Same clamp coordinates and slit-mouth node identities.',
   material='Plane-stress neo-Hookean C10=.130872 MPa,D1=.153846 MPa^-1,density1.12e-9 tonne/mm3,depth1mm.',
   kerf_mm=.3,head_radius_mm=.2,cut_depth_mm=10.7,reference_mesh_h_mm=h,imperfection_mm=eps,
   imperfection_map='Xx <- Xx + epsilon*sin(2*pi*Xy/H); both end faces unchanged. Mouth labels preserved; observer displacement measured from this perturbed reference.',
   normal_penalty_scale=spec.get('penalty_scale',1),scope='Registered extension and controls, all outcomes retained. Completion does not imply equilibrium stability or unique dynamic landing.')
  dump(f/'registration.json',registration)
  if not eps:
   z=np.zeros(m.ndof);a=m.evaluate(z);coupling=m.condensed(z,a);dump(f/'reference_coupling.json',coupling)
  if not (RUN/('CTRL_'+name)/('CTRL_'+name+'.inp')).exists():native.prepare(name)
  folder=RUN/('CTRL_'+name);inp=folder/('CTRL_'+name+'.inp')
  if spec.get('penalty_scale',1)!=1:
   txt=inp.read_text();old='*Surface Behavior, pressure-overclosure=HARD\n';assert txt.count(old)==1
   txt=txt.replace(old,'*Surface Behavior, pressure-overclosure=HARD, PENALTY=LINEAR\n, , 10.\n');inp.write_text(txt,encoding='ascii')
  reg=json.loads((folder/'registration.json').read_text());reg.update(native_input_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),purpose='Complete multislit manuscript campaign: spacing, direction and targeted numerical/imperfection controls.')
  dump(folder/'registration.json',reg);dump(OUT/'Native'/(name+'.json'),reg)
  manifest[name]=dict(spec);manifest[name].update(sides=side,centers_mm=centers,mesh_h_mm=h,imperfection_mm=eps,folder=str(folder),job='CTRL_'+name,nodes=len(X),elements=len(m.C))
  dump(OUT/'campaign_manifest.json',manifest);print(name,len(X),'nodes',flush=True)
if __name__=='__main__':main()
