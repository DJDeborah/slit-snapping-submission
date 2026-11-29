from regular_continuum import *
from shapely.ops import unary_union
from shapely.geometry import Polygon
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
ROOT=Path(__file__).resolve().parent
name=sys.argv[1] if len(sys.argv)>1 else 'N3_RRR_V10';folder=ROOT/'Pilot'/name
p=json.loads((folder/'registration.json').read_text());m=Model(p);states=np.load(folder/'states.npz')['U'];results=[]
fig,axes=plt.subplots(1,3,figsize=(10,6))
for ax,ii in zip(axes,[min(len(states)-1,k) for k in [10,40,60]]):
    x=m.X+states[ii];polys=[Polygon(x[c]) for c in m.C];area=sum(z.area for z in polys);union=unary_union(polys);overlap=area-union.area
    a=m.evaluate(states[ii]);row=dict(frame=ii,total_deformed_area=area,overlap_area=overlap,normal_gaps=m.metrics(states[ii],a,ii*.16)['normal_gaps']);results.append(row)
    ax.add_collection(PolyCollection(x[m.C],facecolor='#acbac1',edgecolor='none'));ax.autoscale();ax.set_aspect('equal');ax.set_title('Frame %d; overlap %.5g mm2'%(ii,overlap));ax.plot(x[m.mouth[:,0],0],x[m.mouth[:,0],1],'bo',ms=3);ax.plot(x[m.mouth[:,1],0],x[m.mouth[:,1],1],'ro',ms=3)
fig.savefig(folder/'overlap.png',dpi=200);(folder/'overlap.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
