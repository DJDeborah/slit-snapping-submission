from regular_continuum import *
from itertools import product
from copy import deepcopy
ROOT=Path(__file__).resolve().parent
cases={};axes=[]
def add(p,axis,value):
    key=json.dumps(p,sort_keys=True);cid='REG_'+hashlib.sha256(key.encode()).hexdigest()[:10]
    cases[cid]=p;axes.append(dict(case_id=cid,axis=axis,value=value));return cid
base=defaults()
add(base,'baseline',0)
# Four independently controlled families around one physical baseline.
for g in [.08,.16,.24,.36,.48]:
    p=deepcopy(base);p['gaps']=[g]*3;add(p,'common_gap',g/p['W'])
    for site in range(3):
        p=deepcopy(base);p['gaps'][site]=g;add(p,'gap_S'+str(site+1),g/p['W'])
for cb,ct in [(0,0),(.025,0),(.05,0),(0,.025),(0,.05)]:
    p=deepcopy(base);p['clamp_bottom']=cb;p['clamp_top']=ct;add(p,'clamp_asymmetry',ct-cb)
for dz in [-.1,-.05,0,.05,.1]:
    p=deepcopy(base);p['positions'][1]=.5+dz;add(p,'middle_position',.5+dz)
for n in [2,3,4]:
    for word in product('RL',repeat=n-1):
        p=defaults(n);p['sides']='R'+''.join(word);add(p,'orientation_N'+str(n),p['sides'])
(ROOT/'CAMPAIGN_DESIGN.json').write_text(json.dumps(dict(cases=cases,axes=axes,geometry='Straight envelope of constant W; identical circular heads; no terminal necks or local thickening',normalization='g_i/W, z_i=y_i/H, c_B/H, c_T/H; strain U/H; force F/(mu*W*depth); energy/(mu*W*H*depth)',contact='Frictionless two-pass nodal quadrature with current closest projection to opposing lip and adjacent outer face; penalty energy and full consistent Hessian',observation_threshold='Developed mouth distance increase >= 0.05*D, reported independently from finite jump and stability'),indent=2))
state={}
for cid,p in cases.items():
    folder=ROOT/'Campaign_v3'/cid
    try:
        if not (folder/'status.json').exists():run_case(p,folder,steps=60)
        state[cid]=json.loads((folder/'status.json').read_text())
    except Exception as exc:
        state[cid]=dict(completed=False,error=repr(exc));print(cid,'ERROR',repr(exc),flush=True)
    (ROOT/'CAMPAIGN_STATUS.json').write_text(json.dumps(state,indent=2))
print('FINISHED',len(cases),sum(v.get('completed',False) for v in state.values()),flush=True)
