"""Native Standard general-self-contact validation; no hourglass elements."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent));from run_controlled import OUT,dump
RUN=Path('F:/codex-home%/abaqus-runs/controlled_multislit_spacing_20261020')
def prepare(name):
 src=OUT/'Data'/name;z=np.load(src/'mesh.npz');X=z['X'];C=z['C'].copy()
 # Abaqus requires positive reference element orientation.
 for i,c in enumerate(C):
  t=X[c];det=np.linalg.det(np.stack([t[1]-t[0],t[2]-t[0]],axis=1))
  if det<0:C[i]=c[[0,2,1]]
 job='CTRL_'+name;folder=RUN/job;folder.mkdir(parents=True,exist_ok=True);inp=folder/(job+'.inp')
 if inp.exists():raise RuntimeError('Existing native deck')
 lines=['*Heading','Controlled N5 spacing/direction, complete exterior contact','*Preprint, echo=NO, model=NO, history=NO, contact=NO','*Part, name=SPECIMEN','*Node']
 lines+=['%d, %.12g, %.12g'%(i+1,*q) for i,q in enumerate(X)]
 lines+=['*Element, type=CPS3, elset=ALL_FACES']
 lines+=['%d, %d, %d, %d'%(i+1,*(c+1)) for i,c in enumerate(C)]
 lines+=['*Solid Section, elset=ALL_FACES, material=NEO','1.','*End Part','*Assembly, name=Assembly','*Instance, name=SPECIMEN-1, part=SPECIMEN','*End Instance']
 def nset(label,ids):
  lines.append('*Nset, nset='+label+', instance=SPECIMEN-1')
  for i in range(0,len(ids),16):lines.append(', '.join(str(int(v)+1) for v in ids[i:i+16]))
 nset('BOTTOM',z['bottom']);nset('TOP',z['top']);nset('ALL_NODES',np.arange(len(X)))
 for i,(lo,up) in enumerate(z['mouth']):nset('S%d_LOWER'%(i+1),[lo]);nset('S%d_UPPER'%(i+1),[up])
 nset('POINT_Q',[z['mouth'][0,0]])
 lines+=['*End Assembly','*Material, name=NEO','*Density','1.12e-9','*Hyperelastic, neo hooke','0.130872, 0.153846',
 '*Surface Interaction, name=FRICTIONLESS','*Surface Behavior, pressure-overclosure=HARD','*Contact','*Contact Inclusions, ALL EXTERIOR','*Contact Property Assignment',',,FRICTIONLESS',
 '*Amplitude, name=RAMP, definition=SMOOTH STEP','0., 0., 12., 1., 15., 1.','*Boundary','BOTTOM, 1, 2','TOP, 1, 1',
 '*Step, name=LOAD_HOLD, nlgeom=YES, inc=100000','*Dynamic, application=QUASI-STATIC','0.001, 15., 1.e-10, 0.05',
 '*Boundary, op=NEW, amplitude=RAMP','BOTTOM, 1, 2','TOP, 1, 1','TOP, 2, 2, -14.',
 '*Output, field, time interval=0.025, time marks=NO','*Node Output','U, RF, V','*Element Output','S, LE','*Contact Output','CDISP, CFORCE, CSTRESS',
 '*Output, history, frequency=1','*Energy Output','ALLIE, ALLSE, ALLAE, ALLKE, ALLWK, ALLVD','*Node Output, nset=TOP','U2, RF2','*End Step']
 inp.write_text('\n'.join(lines)+'\n',encoding='ascii')
 reg=json.loads((src/'registration.json').read_text());reg.update(native_job=job,native_input=str(inp),native_input_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),
  contact='Abaqus Standard general contact, ALL EXTERIOR, frictionless hard contact; includes non-neighbor slit/carrier contact.',
  procedure='Implicit dynamic application=QUASI-STATIC; smooth 12s compression to U=14mm and 3s hold. Algorithmic dissipation and energy ratios must be checked; not transient-fidelity dynamics.',
  mesh_change='Exactly same nodes/triangles as pilot; reorder clockwise connectivity only. CPS3, no reduced-integration hourglass.',
  purpose='Native ODB reproduction and global-contact control. Local penalty pilot A after its nonlocal crossing is rejected as physical output evidence.')
 dump(folder/'registration.json',reg);(OUT/'Native').mkdir(exist_ok=True);dump(OUT/'Native'/(name+'.json'),reg)
 print(str(folder))
if __name__=='__main__':
 for name in sys.argv[1:]:prepare(name)
