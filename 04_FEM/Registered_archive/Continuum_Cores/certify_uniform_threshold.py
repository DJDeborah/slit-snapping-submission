from curved_geometry import *
from conditional_channel import Channel
from scipy.optimize import minimize_scalar,brentq
ROOT=Path(__file__).resolve().parent;folder=ROOT/'Channels/UNIFORM_S2_U2p24'
p=baseline();m=UniformModel(p);start=np.load(folder/'root_2.npz')['U'].ravel();records=[]
def peak(U):
    channel=Channel(m,1,U)
    def obj(q):
        u,r=channel.solve(q,start)
        if r['conditional_residual']>2e-7 or not r['conditional_positive_definite']:raise ValueError('Conditional solve failed')
        return -r['Q']
    opt=minimize_scalar(obj,bounds=(-.20,.015),method='bounded',options={'xatol':2e-7})
    u,r=channel.solve(opt.x,start);records.append(dict(U=U,q=opt.x,Qmax=r['Q'],curvature=r['relaxed_curvature']));print(records[-1],flush=True)
    return r['Q']
Uc=brentq(peak,2.24,2.40,xtol=2e-6);last=records[-1];q=last['q'];channel=Channel(m,1,Uc);checks=[]
for dq in [-1e-4,-1e-5,0,1e-5,1e-4]:
    u,r=channel.solve(q+dq,start);checks.append(r)
out=dict(compression=Uc,strain=Uc/p['H'],peak_history=records,one_sided_checks=checks,criterion='Maximum relaxed mouth reaction between source and saddle crosses zero; accommodates a contact-induced tangent change.')
(folder/'CRITICAL_THRESHOLD.json').write_text(json.dumps(out,indent=2));print('THRESHOLD',Uc,flush=True)
