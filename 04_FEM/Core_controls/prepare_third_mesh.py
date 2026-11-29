from pathlib import Path
import json,hashlib,re
import numpy as np
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'Ideal_Clamp_Core_20261010'
RUN=Path(r'F:\codex-home%\abaqus-runs\energy_results_20261011');RUN.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blocks(txt):
 out=[]
 for l in txt.splitlines():
  if l.startswith('**'):continue
  if l.startswith('*'):out.append([l,[]])
  elif out and l.strip():out[-1][1].append(l)
 return out
def vals(rows,generate=False):
 ns=[int(x) for l in rows for x in l.split(',') if x.strip()]
 if generate:return [i for a,b,c in zip(ns[::3],ns[1::3],ns[2::3]) for i in range(a,b+1,c)]
 return ns
def rows(ids):return [', '.join(map(str,ids[i:i+16])) for i in range(0,len(ids),16)]
existing=json.loads((ROOT/'NEW_FEM_REGISTRATION.json').read_text(encoding='utf-8'));oldreg=existing;new=[]
for fam in ['RL']:
 base=next(x for x in oldreg if x['job']==f'ENERGY_N2_{fam}_REF2');p=Path(base['input']);bb=blocks(p.read_text())
 X={};elements={}
 for h,v in bb:
  if h.lower()=='*node':
   for l in v:
    s=l.split(',');X[int(s[0])]=np.array([float(s[1]),float(s[2])])
  if h.lower().startswith('*element,'):
   typ=re.search('type=([^, ]+)',h,re.I).group(1)
   for l in v:
    s=[int(k) for k in l.split(',') if k.strip()];elements[s[0]]=(typ,s[1:])
 newX=dict(X);edgeids={};kids={};bytype={};eid=0
 def midpoint(a,b):
  key=tuple(sorted([a,b]))
  if key not in edgeids:edgeids[key]=max(newX)+1;newX[edgeids[key]]=(X[a]+X[b])/2
  return edgeids[key]
 oldarea=0.;newarea=0.
 def area(ids,xx):
  a=np.array([xx[i] for i in ids]);return .5*abs(np.dot(a[:,0],np.roll(a[:,1],-1))-np.dot(a[:,1],np.roll(a[:,0],-1)))
 for e,(typ,ns) in elements.items():
  oldarea+=area(ns,X);mids=[midpoint(a,b) for a,b in zip(ns,ns[1:]+ns[:1])]
  if len(ns)==3:
   a,b,c=ns;ab,bc,ca=mids;cs=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
  elif len(ns)==4:
   c=max(newX)+1;newX[c]=np.mean([X[i] for i in ns],axis=0);cs=[[ns[i],mids[i],c,mids[i-1]] for i in range(4)]
  else:raise ValueError(typ)
  kids[e]=[]
  for ns2 in cs:
   eid+=1;kids[e].append(eid);bytype.setdefault(typ,[]).append((eid,ns2));newarea+=area(ns2,newX)
 out=[];written=False
 for h,v in bb:
  lo=h.lower()
  if lo=='*node':v=[f'{i}, {xy[0]:.16g}, {xy[1]:.16g}' for i,xy in sorted(newX.items())]
  elif lo.startswith('*element,'):
   if written:continue
   for typ,es in bytype.items():out+=['*Element, type='+typ]+[str(e)+', '+', '.join(map(str,ns)) for e,ns in es]
   written=True;continue
  elif lo.startswith('*nset'):
   ids=set(vals(v,'generate' in lo));ids.update(k for edge,k in edgeids.items() if all(i in ids for i in edge));v=rows(sorted(ids));h=re.sub(r',\s*generate','',h,flags=re.I)
  elif lo.startswith('*elset'):
   ids=vals(v,'generate' in lo);v=rows(sorted(i for e in ids for i in kids[e]));h=re.sub(r',\s*generate','',h,flags=re.I)
  out+=[h]+v
 job=f'ENERGY_N2_{fam}_REF4_WINDOW';folder=RUN/job;folder.mkdir(exist_ok=True);dest=folder/(job+'.inp');dest.write_text(('\n'.join(out)+'\n').replace('0.0001, 30, 1.e-10, 0.02','0.0001, 14, 1.e-10, 0.02'),encoding='ascii')
 assert abs(newarea-oldarea)<1e-8
 record={'job':job,'family':fam,'input':str(dest),'directory':str(folder),'odb':str(folder/(job+'.odb')),'sta':str(folder/(job+'.sta')),'source_input':str(p),'source_sha256':sha(p),'input_sha256':sha(dest),'source_nodes':len(X),'nodes':len(newX),'source_elements':len(elements),'elements':eid,'area_old':oldarea,'area_refined':newarea,'uniform_subdivision':2,'fixed_polygon_geometry':True,'duration_s':14.,'purpose':'Third uniform mesh level; complete prescribed 14 s common-ramp window covers both RL events; no later states inferred','step':'SEQ_LOAD_HOLD','cpus':2}
 new.append(record)
(ROOT/'NEW_FEM_REGISTRATION.json').write_text(json.dumps(existing+new,indent=2),encoding='utf-8');print(json.dumps(new,indent=2))
