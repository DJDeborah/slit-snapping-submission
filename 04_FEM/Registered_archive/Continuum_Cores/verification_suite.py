from regular_continuum import *
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parent
out={}
# Homogeneous uniaxial compression, independently solved lateral relaxation.
x=np.linspace(-4,4,9);y=np.linspace(0,80,21);X=np.array([[a,b] for b in y for a in x]);C=[]
for j in range(len(y)-1):
    for i in range(len(x)-1):
        n=j*len(x)+i;C.extend([[n,n+1,n+len(x)+1],[n,n+len(x)+1,n+len(x)]])
mat=ContinuumEnergy(X,np.array(C),.130872,.153846)
ly=.9
def analytic(t):
    J=t*t*ly;I=2*t*t+ly*ly;c=.130872;d=.153846
    return c*(2*t*J**(-2/3)-(2/3)*I*J**(-5/3)*t*ly)+2*(J-1)/d*t*ly
lx=brentq(analytic,1,1.2);u=X*np.array([lx-1,ly-1]);a=mat.evaluate(u)
J=lx*lx*ly;I=2*lx*lx+ly*ly;W=.130872*(J**(-2/3)*I-3)+(J-1)**2/.153846
P=.130872*(2*ly*J**(-2/3)-(2/3)*I*J**(-5/3)*lx*lx)+2*(J-1)/.153846*lx*lx
top=np.flatnonzero(X[:,1]==80);free=np.setdiff1d(np.arange(len(X)*2),np.r_[2*np.flatnonzero(X[:,1]==0)+1,2*top+1])
out['uniaxial']=dict(lateral_stretch=lx,energy_relative_error=abs(a['energy']/(640*W)-1),reaction_relative_error=abs(a['gradient'][2*top+1].sum()/(8*P)-1),free_residual=float(max(abs(a['gradient'][free]))))
# Flat frictionless contact under normal penetration and tangential translation.
m=Model(defaults());saved=[]
for angle in [0.,.4]:
    for slide in [0.,.7]:
        coords=np.array([[-5.,0],[5.,0],[-3.,.2],[0.,.2],[3.,.2]])
        mm=object.__new__(Model);mm.X=coords;mm.ndof=10;mm.p={'contact_mode':'closest'}
        mm.contact_samples=[(np.array([2,3,4]),np.array([0,1]),1,np.array([1.5,3.,1.5])*40,np.array([0,0,0]))]
        deformed=coords.copy();deformed[2:,0]+=slide;deformed[2:,1]=-.01
        rot=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]);deformed=deformed@rot.T
        z=(deformed-coords).ravel();b=mm.contact(z,True);normal=rot@np.array([0.,1.]);force=b['gradient'].reshape(-1,2)[2:].sum(axis=0)
        saved.append(dict(rotation=angle,sliding=slide,energy_error=abs(b['energy']-.5*40*6*.01**2),normal_force_error=abs(force@normal-40*6*(-.01)),tangential_force=abs(force@(rot@np.array([1.,0.])))))
out['contact_patch']=saved
# Full assembled gradient, tangent and objectivity at actual deformed states.
folder=ROOT/'Pilot/N3_RRR_V9';p=json.loads((folder/'registration.json').read_text());m=Model(p);states=np.load(folder/'states.npz')['U'];checks=[]
for k in [10,30,50,60]:
    u=states[k].ravel();a=m.evaluate(u);rng=np.random.default_rng(124+k);v=rng.normal(size=len(u));v[m.fixed]=0;v/=np.linalg.norm(v)
    h=1e-6;ap=m.evaluate(u+h*v,False);am=m.evaluate(u-h*v,False);hv=a['H']@v
    angle=.3;rot=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]);ur=((m.X+u.reshape(-1,2))@rot.T-m.X+[2.,-1.]).ravel()
    checks.append(dict(frame=k,gradient_abs_error=abs((ap['energy']-am['energy'])/(2*h)-a['gradient']@v),Hessian_relative_error=float(np.linalg.norm((ap['gradient']-am['gradient'])/(2*h)-hv)/np.linalg.norm(hv)),objectivity_abs_error=abs(m.evaluate(ur,False)['energy']-a['energy'])))
out['assembled_derivatives']=checks
out['pass']=max(c['Hessian_relative_error'] for c in checks)<1e-5 and max(c['energy_error'] for c in saved)<1e-10 and out['uniaxial']['energy_relative_error']<1e-10
(ROOT/'MODEL_VERIFICATION.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
