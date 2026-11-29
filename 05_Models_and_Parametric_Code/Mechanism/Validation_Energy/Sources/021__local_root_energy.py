"""Conservative effective root-energy enrichment, with no geometric fitting.

Wadd = sum_i b*k_i*w^2*z_i^4*exp(-z_i), z_i=max(theta_i,0)/w.
This is an IDENTIFIED effective local energy barrier, not a continuum-derived
material law. It vanishes through third order at zero and does not alter the
negative-angle closed branch. The positive quadratic baseline remains
coercive; the enrichment can have negative incremental tangent at finite
opening. No imposed-displacement or output-dependent switching is used.
"""
import search_corrected as s
from search_corrected import np, old
from flexible_port_model import FlexiblePortBeam
from scipy.linalg import null_space
from scipy.optimize import root, minimize

class LocalRootBeam(FlexiblePortBeam):
    def __init__(self,p,case='RL08',pr=2,b=0.,w=.03):
        base=old.model(p,case,pr)
        self.__dict__.update(base.__dict__)
        if b<0 or w<=0:raise ValueError('Require b>=0 and w>0.')
        self.barrier_b=float(b);self.barrier_w=float(w)
        self.root_k=np.array(self.opening_constants[:2])

    def energy_egh(self,q):
        E=float(.5*q@self.K@q);g=self.K@q;H=self.K.copy()
        b,w=self.barrier_b,self.barrier_w
        if b==0:return E,g,H
        for ii,k in enumerate(self.TIDX):
            z=max(0.,q[k])/w
            ex=np.exp(-z);a=b*self.root_k[ii]
            E+=a*w*w*z**4*ex
            g[k]+=a*w*z**3*(4-z)*ex
            H[k,k]+=a*z*z*(12-8*z+z*z)*ex
        return E,g,H

    def residual(self,y,ch,U):
        n=self.N;q=y[:n];J,_=self.derivatives(q);A,b=self.active(ch)
        return np.r_[self.energy_egh(q)[1]+J.T@y[n:n+2]+A.T@y[n+2:],self.closure(q,U),A@q-b]

    def jacobian(self,y,ch,U):
        n=self.N;A,_=self.active(ch);J,H=self.derivatives(y[:n]);M=np.zeros((len(y),len(y)))
        M[:n,:n]=self.energy_egh(y[:n])[2]+np.einsum('k,kij->ij',y[n:n+2],H)
        M[:n,n:n+2]=J.T;M[n:n+2,:n]=J;M[:n,n+2:]=A.T;M[n+2:,:n]=A
        return M

    def solve_chart(self,q,ch,U):
        n=self.N;A,_=self.active(ch);J,H=self.derivatives(q)
        lm=np.linalg.lstsq(np.vstack([J,A]).T,-self.energy_egh(q)[1],rcond=None)[0]
        rr=root(lambda y:self.residual(y,ch,U),np.r_[q,lm],jac=lambda y:self.jacobian(y,ch,U),tol=1e-10)
        y=rr.x;q=y[:n];err=np.linalg.norm(self.residual(y,ch,U),np.inf)
        bounds=np.array(self.bounds)
        good=bool(err<1e-8 and np.min(q[self.TIDX]-self.lb)>-1e-8 and np.all(y[n+2:]<1e-8)
            and np.all(q>=bounds[:,0]-1e-8) and np.all(q<=bounds[:,1]+1e-8))
        J,H=self.derivatives(q);Z=null_space(np.vstack([J,A]));HL=self.energy_egh(q)[2]+np.einsum('k,kij->ij',y[n:n+2],H)
        ev,V=np.linalg.eigh(Z.T@HL@Z)
        return y,ch,float(ev[0]),float(err),good,Z@V[:,0]

    def minimize(self,q,U):
        opt=minimize(lambda x:self.energy_egh(x)[0],q,jac=lambda x:self.energy_egh(x)[1],bounds=self.bounds,
            constraints=[dict(type='eq',fun=lambda x:self.closure(x,U),jac=lambda x:self.derivatives(x)[0])],
            method='SLSQP',options=dict(ftol=1e-12,maxiter=500))
        return self.polish(opt.x,U)

    def record(self,r,U):
        z=super().record(r,U);q=r[0][:self.N]
        z['energy']=self.energy_egh(q)[0]
        z['extra_root_energy']=z['energy']-.5*q@self.K@q
        return z

def derivative_qa():
    rng=np.random.default_rng(90823);p=s.anchors()[0]
    m=LocalRootBeam(p,b=10.,w=.025);checks=[]
    for th in [-.02,0.,.01,.05,.2]:
        q=rng.normal(0,.01,m.N);q[m.TIDX]=th;ee=np.eye(m.N);h=1e-6
        E,g,H=m.energy_egh(q)
        gfd=np.array([(m.energy_egh(q+h*v)[0]-m.energy_egh(q-h*v)[0])/(2*h) for v in ee])
        hfd=np.column_stack([(m.energy_egh(q+h*v)[1]-m.energy_egh(q-h*v)[1])/(2*h) for v in ee])
        checks.append(dict(theta=th,gradient_error=float(np.max(abs(g-gfd))),Hessian_error=float(np.max(abs(H-hfd)))))
    assert max(z['gradient_error'] for z in checks)<1e-7
    assert max(z['Hessian_error'] for z in checks)<1e-6
    return checks

if __name__=='__main__':print(derivative_qa())
