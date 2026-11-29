"""Read original registered FEM boundaries; never fit a new centreline.

The source polygons retain their straight CAD spans and discretized circular
heads. Only the external fixture is cut away at the registered core planes.
The resulting full end sections receive ideal clamped displacement.
"""
from pathlib import Path
import sys,json,hashlib
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent
sys.path.insert(0,str(WORK/'Ideal_Clamp_Core_20261010'))
import prepare_core_clamp as pc
sys.path.insert(0,str(WORK/'Uniform_Slit_Study_20261012'))
import curved_geometry as cg
from curved_geometry import np,Polygon,box,triangle

SOURCES={
 2:dict(path='F:/codex/2026-09-14/create-an-image-of/outputs/Boundary_Sequence_2026-09-22/abaqus/jobs/SEQ4_RL_Y0_T10_B10/SEQ4_RL_Y0_T10_B10.inp',planes=[25.,135.],scale=1.,W=10.),
 3:dict(path='D:/slide summer/2026-8-24/three_slit_corrected_explicit_final_S43_dt10/runs/PG3_RRR_CC_S43D10/PG3_RRR_CC_S43D10.inp',planes=[0.,100.],scale=.8,W=6.4),
 4:dict(path='F:/codex/2026-09-14/create-an-image-of/outputs/N4_CoreJoined_Single_2026-09-23/FEM/run/N4_CJ_RL_EMV_A050.inp',planes=[5.,225.],scale=1.,W=10.)}

def dump(path,value):
 def clean(v):
  if isinstance(v,dict):return {k:clean(w) for k,w in v.items()}
  if isinstance(v,(list,tuple)):return [clean(w) for w in v]
  if isinstance(v,np.ndarray):return v.tolist()
  if isinstance(v,np.generic):return v.item()
  return v
 Path(path).parent.mkdir(parents=True,exist_ok=True)
 Path(path).write_text(json.dumps(clean(value),indent=2,allow_nan=False),encoding='utf-8')

def register(n):
 s=SOURCES[n];path=Path(s['path']);nodes,els,sets,*_=pc.parse(path)
 counts=Counter(tuple(sorted((a,b))) for typ,c in els.values() for a,b in zip(c,c[1:]+c[:1]))
 adj=defaultdict(list)
 for (a,b),k in counts.items():
  if k==1:adj[a].append(b);adj[b].append(a)
 assert all(len(v)==2 for v in adj.values())
 first=min(adj);cycle=[first];last=None;now=first
 while True:
  nxt=next(x for x in adj[now] if x!=last)
  if nxt==first:break
  cycle.append(nxt);last,now=now,nxt
 assert len(cycle)==len(adj)
 source=Polygon([nodes[i] for i in cycle]);y0,y1=s['planes'];core=source.intersection(box(-1000,y0,1000,y1))
 assert core.geom_type=='Polygon' and core.is_valid and not core.interiors
 bd=np.asarray(core.exterior.coords[:-1]);bd=(bd-[0,y0])*s['scale']
 mouths=[];sides=[];lipends=[]
 for i in range(1,n+1):
  prefix=f'SLIT_{i}_' if n==3 else f'S{i}_'
  mouth=np.array([np.mean([nodes[j] for j in sets[prefix+'MOUTH_'+a]],axis=0) for a in ['LOWER','UPPER']])
  mouth=(mouth-[0,y0])*s['scale'];mouths.append(mouth)
  # Exact straight lip segments incident to each named mouth. Source rounding
  # can shift a mouth by submicrons; nearest contour vertex is registered.
  pair=[]
  for k,point in enumerate(mouth):
   at=int(np.argmin(np.linalg.norm(bd-point,axis=1)));assert np.linalg.norm(bd[at]-point)<2e-5
   candidates=[]
   for direction in [-1,1]:
    seq=[at];cur=at
    for _ in range(len(bd)):
     nxt=(cur+direction)%len(bd);dv=bd[nxt]-bd[cur]
     if abs(dv[1])>2e-5 or abs(bd[nxt,1]-point[1])>2e-5:break
     seq.append(nxt);cur=nxt
    candidates.append(seq)
   ids=max(candidates,key=lambda ids:np.linalg.norm(bd[ids[-1]]-point))
   assert np.linalg.norm(bd[ids[-1]]-point)>s['W']*.3
   pair.append([bd[at],bd[ids[-1]]])
  lipends.append(pair);sides.append('R' if np.mean(np.array(pair)[:,0,0])>np.mean(np.array(pair)[:,1,0]) else 'L')
 p=cg.defaults(n);p.update(H=(y1-y0)*s['scale'],W=s['W'],depth=1.,gaps=[float(q[1,1]-q[0,1]) for q in mouths],positions=[float(q[:,1].mean()/((y1-y0)*s['scale'])) for q in mouths],sides=''.join(sides),mesh_h=s['W']/4,symmetric_mesh=False,source_n=n)
 p.pop('cut_ratio');p.pop('head_ratio')
 reg=dict(n=n,source_input=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_core_planes_native=[y0,y1],scale=s['scale'],reference_boundary_mm=bd,mouths_mm=mouths,lip_endpoints_mm=lipends,parameters=p,geometry_rule='Original FEM boundary, no centreline fit or coordinate morph; straight spans and source arc discretization retained.',boundary_rule='Core cut at source registered planes; ideal full-section clamp. External fixture compliance is not inherited.',material_rule='Common base material C10=.130872 MPa, D1=.153846/MPa, b=1 mm. Source mass/stiffness scaling and loading dynamics are not inherited.')
 dump(ROOT/f'Geometry/N{n}/registration.json',reg)
 return reg

def mesh(p):
 n=p['source_n'];reg=json.loads((ROOT/f'Geometry/N{n}/registration.json').read_text());bd=np.array(reg['reference_boundary_mm']);vertices=[]
 for a,b in zip(bd,np.roll(bd,-1,axis=0)):
  hh=p['mesh_h'];
  if abs(a[1]-b[1])<2e-5 and 1e-5<a[1]<p['H']-1e-5:hh=min(hh,.45)
  count=max(1,int(np.ceil(np.linalg.norm(b-a)/hh)));vertices.extend(a+(b-a)*np.arange(count)[:,None]/count)
 v=np.array(vertices);seg=np.c_[np.arange(len(v)),np.roll(np.arange(len(v)),-1)]
 tr=triangle.triangulate(dict(vertices=v,segments=seg),'pq28a'+str(p['mesh_h']**2/2));X,C=tr['vertices'],tr['triangles'];lips=[];mouth=[];sf=[]
 for i,pair in enumerate(reg['lip_endpoints_mm']):
  ids=[];mm=[]
  for m,r in np.array(pair):
   vec=r-m;t=np.dot(X-m,vec)/np.dot(vec,vec);dist=np.linalg.norm(X-m-t[:,None]*vec,axis=1)
   ix=np.flatnonzero((dist<3e-5)&(t>=-1e-7)&(t<=1+1e-7));ix=ix[np.argsort(X[ix,0])];assert len(ix)>=3
   ids.append(ix);mm.append(int(np.argmin(np.linalg.norm(X-m,axis=1))))
  lips.append(ids);mouth.append(mm);center=np.array(reg['mouths_mm'][i]).mean(0);sf.append((center,np.array([1.,0.]),np.array([0.,1.]),1 if p['sides'][i]=='R' else -1,p['gaps'][i]))
 bottom=np.flatnonzero(X[:,1]<1e-8);top=np.flatnonzero(X[:,1]>p['H']-1e-8);fixed=np.unique(np.r_[2*bottom,2*bottom+1,2*top,2*top+1])
 area=sum(abs(np.cross(X[c[1]]-X[c[0]],X[c[2]]-X[c[0]]))/2 for c in C)
 err=abs(area-Polygon(bd).area)
 if err>1e-7*area:raise ValueError('Boundary area mismatch')
 dump(ROOT/f'Geometry/N{n}/mesh_h{p["mesh_h"]:g}_QA.json',dict(mesh_h_mm=p['mesh_h'],nodes=len(X),elements=len(C),area_error_mm2=err,polygon_area_mm2=Polygon(bd).area,source_mouth_mesh_error_mm=max(np.linalg.norm(X[mm]-np.array(reg['mouths_mm'][i]),axis=1).max() for i,mm in enumerate(mouth)),original_boundary_preserved=True))
 return X,C,lips,np.array(mouth),bottom,top,fixed,sf

class SourceModel(cg.UniformModel):
 def __init__(self,p):
  previous=cg.mesh;cg.mesh=mesh
  try:super().__init__(p)
  finally:cg.mesh=previous

if __name__=='__main__':
 for n in [2,3,4]:
  r=register(n);m=SourceModel(r['parameters']);np.savez_compressed(ROOT/f'Geometry/N{n}/mesh.npz',X=m.X,C=m.C,mouth=m.mouth)
  a=m.evaluate(np.zeros(m.ndof));print(n,len(m.X),r['parameters']['sides'],a['energy'],max(abs(a['gradient'])),flush=True)
