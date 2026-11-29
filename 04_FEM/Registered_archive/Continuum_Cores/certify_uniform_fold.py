from curved_geometry import *
from conditional_channel import Channel
ROOT=Path(__file__).resolve().parent
folder=ROOT/'Channels/UNIFORM_S2_U2p24';p=baseline();m=UniformModel(p)
state=np.load(folder/'root_3.npz')['U'].ravel();q=-.115;U=2.25;history=[]
def calc(q,U,start):return Channel(m,1,U).solve(q,start)
for it in range(15):
    state,r=calc(q,U,state);history.append(dict(iteration=it,**r));print(it,U,q,r['Q'],r['relaxed_curvature'],flush=True)
    if abs(r['Q'])<1e-9 and abs(r['relaxed_curvature'])<1e-7:break
    h=2e-4;_,rp=calc(q+h,U,state);_,rm=calc(q-h,U,state);_,up=calc(q,U+h,state);_,um=calc(q,U-h,state)
    jac=np.array([[r['relaxed_curvature'],(up['Q']-um['Q'])/(2*h)],[(rp['relaxed_curvature']-rm['relaxed_curvature'])/(2*h),(up['relaxed_curvature']-um['relaxed_curvature'])/(2*h)]])
    step=np.linalg.solve(jac,-np.array([r['Q'],r['relaxed_curvature']]));factor=min(1.,.08/max(abs(step)))
    q+=factor*step[0];U+=factor*step[1]
state,r=calc(q,U,state)
converged=abs(r['Q'])<1e-9 and abs(r['relaxed_curvature'])<1e-7 and r['conditional_positive_definite']
out=dict(converged=converged,interpretation='Smooth-fold search attempt; not assumed to be source escape. Contact changes can invalidate a smooth-fold condition.',compression=U,strain=U/p['H'],q=q,stationarity=r['Q'],curvature=r['relaxed_curvature'],conditional_residual=r['conditional_residual'],conditional_positive_definite=r['conditional_positive_definite'],history=history)
(folder/'SMOOTH_FOLD_ATTEMPT.json').write_text(json.dumps(out,indent=2))
print('SMOOTH FOLD ATTEMPT',converged,U,flush=True)
