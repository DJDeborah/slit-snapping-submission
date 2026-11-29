from regular_continuum import *
from scipy.linalg import eigvalsh
ROOT=Path(__file__).resolve().parent
p=defaults();m=Model(p);f=np.load(ROOT/'Pilot/N3_RRR_V2/states.npz');checks=[]
for k in [0,10,30,60]:
    u=f['U'][k].ravel();a=m.evaluate(u);rng=np.random.default_rng(900+k);v=rng.normal(size=u.shape);v[m.fixed]=0;v/=np.linalg.norm(v)
    fd=[]
    for h in [1e-4,1e-5,1e-6]:
        ap=m.evaluate(u+h*v,False);am=m.evaluate(u-h*v,False)
        fd.append(dict(h=h,gradient_error=abs((ap['energy']-am['energy'])/(2*h)-a['gradient']@v),Hessian_relative=float(np.linalg.norm((ap['gradient']-am['gradient'])/(2*h)-a['H']@v)/np.linalg.norm(a['H']@v))))
    th=.4;rot=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]]);ur=((m.X+u.reshape(-1,2))@rot.T-m.X+np.array([2.,-1.])).ravel();b=m.evaluate(ur,False)
    checks.append(dict(frame=k,fd=fd,objectivity_absolute=abs(b['energy']-a['energy'])))
    print(checks[-1],flush=True)
(ROOT/'DERIVATIVE_VERIFICATION.json').write_text(json.dumps(checks,indent=2))
