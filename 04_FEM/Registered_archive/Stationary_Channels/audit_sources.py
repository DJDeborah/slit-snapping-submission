from source_geometry import *
from postprocess_uniform import classify
from shapely.ops import unary_union
out=[]
for n in [2,3,4]:
 folder=ROOT/f'Loading/N{n}';p=json.loads((folder/'registration.json').read_text());rr=json.loads((folder/'curve.json').read_text());m=SourceModel(p);st=np.load(folder/'states.npz')['U'];s=classify(p,rr)
 ii={0,len(st)-1}
 for j in s['jump_candidates']:ii.update([j['frame']-1,j['frame']])
 overlaps=[]
 for k in sorted(ii):
  polygons=[Polygon((m.X+st[k])[c]) for c in m.C];area=sum(v.area for v in polygons);overlap=max(0,area-unary_union(polygons).area);overlaps.append(dict(frame=k,overlap_fraction=overlap/area))
 out.append(dict(n=n,complete=json.loads((folder/'status.json').read_text())['completed'],all_retained_states_positive_definite=all(v['positive_definite'] for v in rr),max_free_residual=max(v['residual'] for v in rr),min_detF=min(v['min_detF'] for v in rr),sampled_overlap=overlaps))
dump(ROOT/'NUMERICAL_QA.json',out);print(out)
