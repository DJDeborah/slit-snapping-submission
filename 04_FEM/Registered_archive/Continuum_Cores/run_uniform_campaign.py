from regular_continuum import *
import regular_continuum as rc
from curved_geometry import UniformModel,baseline
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parent
rc.Model=UniformModel
cases={};axes=[]
def add(p,axis,value):
    key=json.dumps(p,sort_keys=True);cid='UNI_'+hashlib.sha256(key.encode()).hexdigest()[:10]
    cases[cid]=p;axes.append(dict(case_id=cid,axis=axis,value=value));return cid
base=baseline();add(base,'baseline',0)
for g in [.12,.18,.24,.36,.48]:
    p=deepcopy(base);p['gaps']=[g]*3;add(p,'common_gap',g/p['W'])
for site in range(3):
    for g in [.12,.24,.48]:
        p=deepcopy(base);p['gaps'][site]=g;add(p,'gap_S'+str(site+1),g/p['W'])
for cb in [0,.0125,.025,.0375,.05]:
    p=deepcopy(base);p['clamp_bottom']=cb;p['clamp_top']=.05-cb;add(p,'clamp_asymmetry',p['clamp_top']-cb)
for z in [.4,.45,.5,.55,.6]:
    p=deepcopy(base);p['positions'][1]=z;add(p,'middle_position',z)
for n in [2,3,4]:
    words=[''.join(w) for w in product('LR',repeat=n)] if n<4 else ['LLLL','LRLR','LLRR','RLLR']
    for word in words:
        p=baseline(n);p['sides']=word;add(p,'orientation_N'+str(n),word)
manifest=dict(cases=cases,axes=axes,geometry='Constant normal width around one fixed smooth centreline, registered in CENTERLINE_REGISTRATION.json. Identical horizontal cavities; no local thickening.',normalization='g_i/W; z_i=y_i/H; clamp fractions c_B/H,c_T/H; compression U/H; force F/(mu*W*b); energy E/(mu*W*H*b)',scope='2- and 3-slit orientation words exhaustive; four selected 4-slit words. Fixed-centreline words are not collapsed by left/right reflection.',contact='Conservative frictionless two-pass current closest projection penalty; rounded roots and adjacent outer faces included.',opening_measure='Normal mouth aperture; Euclidean mouth distance also retained but not used alone to identify opening.',steps=60)
(ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').write_text(json.dumps(manifest,indent=2))
state={}
for cid,p in cases.items():
    folder=ROOT/'Uniform_Campaign'/cid
    try:
        if not (folder/'status.json').exists():rc.run_case(p,folder,steps=60)
        state[cid]=json.loads((folder/'status.json').read_text())
    except Exception as exc:state[cid]=dict(completed=False,error=repr(exc));print(cid,'ERROR',repr(exc),flush=True)
    (ROOT/'UNIFORM_CAMPAIGN_STATUS.json').write_text(json.dumps(state,indent=2))
print('FINISHED',len(cases),sum(v.get('completed',False) for v in state.values()),flush=True)
