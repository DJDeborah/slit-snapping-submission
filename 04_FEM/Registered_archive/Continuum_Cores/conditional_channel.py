from regular_continuum import *
from scipy.sparse import csr_matrix
ROOT=Path(__file__).resolve().parent

class Channel:
    def __init__(self,m,site,U):
        self.m=m;self.site=site;self.U=U;lo,up=m.mouth[site];self.lo=2*lo+1;self.up=2*up+1
        self.free=np.array([i for i in m.free if i!=self.up]);rows=list(self.free)+[self.up];cols=list(range(len(self.free)))+[int(np.flatnonzero(self.free==self.lo)[0])]
        self.P=coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(m.ndof,len(self.free))).tocsr()
        self.base=m.boundary(np.zeros(m.ndof),U)
    def assemble(self,z,q):
        u=self.base+self.P@z;u[self.up]+=q;return u
    def solve(self,q,start,maxiter=160):
        z=start[self.free].copy();P=self.P
        for it in range(maxiter):
            u=self.assemble(z,q);a=self.m.evaluate(u);g=P.T@a['gradient'];K=(P.T@a['H']@P).tocsc();res=float(max(abs(g)))
            if res<2e-7:break
            shift=0;scale=max(K.diagonal());dz=None
            for k in range(12):
                v=spsolve(K+shift*eye(len(g),format='csc'),-g)
                if g@v<0 and max(abs(v))<4:dz=v;break
                shift=scale*1e-7 if shift==0 else shift*10
            if dz is None:dz=-g/max(scale,1.)
            alpha=1.;accepted=False
            for ls in range(25):
                try:b=self.m.evaluate(self.assemble(z+alpha*dz,q),False)
                except ValueError:alpha*=.5;continue
                if b['energy']<=a['energy']+1e-4*alpha*(g@dz)+1e-14:z+=alpha*dz;accepted=True;break
                alpha*=.5
            if not accepted:break
        u=self.assemble(z,q);a=self.m.evaluate(u);K=(P.T@a['H']@P).tocsc();g=P.T@a['gradient'];res=float(max(abs(g)))
        try:
            lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True})
            d=lu.U.diagonal();er=lu.U-diags(d)@lu.L.T
            pd=bool(np.array_equal(lu.perm_r,lu.perm_c) and np.all(d>0) and np.linalg.norm(er.data)/np.linalg.norm(lu.U.data)<1e-9)
        except RuntimeError:pd=False
        v=np.asarray((P.T@a['H'][:,self.up]).toarray()).ravel();curv=float(a['H'][self.up,self.up]-v@spsolve(K,v))
        row=self.m.metrics(u,a,self.U);row.update(q=float(q),Q=float(a['gradient'][self.up]),conditional_residual=res,conditional_positive_definite=pd,relaxed_curvature=curv,iterations=it+1)
        return u,row

def run(p,site,U,name,qend=1.8,steps=100):
    folder=ROOT/'Channels'/name;folder.mkdir(parents=True,exist_ok=True);m=Model(p);u=np.zeros(m.ndof)
    for v in np.linspace(0,U,41):u,a,info=m.solve(v,u)
    if not info['converged']:raise ValueError('Preload failed')
    u,a,info=m.solve(U,u,maxiter=220,tol=1e-9)
    if not info['converged']:raise ValueError('Source refinement failed')
    channel=Channel(m,site,U);q0=u[channel.up]-u[channel.lo];rows=[];states=[]
    qgrid=np.unique(np.r_[np.linspace(q0,qend,steps+1),np.linspace(q0,min(qend,q0+.3),61)])
    for j,q in enumerate(qgrid):
        u,row=channel.solve(q,u);rows.append(row);states.append(u.reshape(-1,2).copy())
        if j%10==0:print(name,j,'Q',row['Q'],'k',row['relaxed_curvature'],'res',row['conditional_residual'],'gaps',row['normal_gaps'],flush=True)
        (folder/'curve.json').write_text(json.dumps(rows,indent=2))
        if row['conditional_residual']>2e-7 or not row['conditional_positive_definite']:break
    np.savez_compressed(folder/'states.npz',U=np.array(states),X=m.X,C=m.C,mouth=m.mouth)
    (folder/'registration.json').write_text(json.dumps(dict(parameters=p,site=site+1,compression=U,q_definition='u_y upper mouth minus u_y lower mouth; all other free coordinates equilibrated',full_scan=len(rows)==len(qgrid)),indent=2))
    roots=[]
    if rows and abs(rows[0]['Q'])<1e-7 and rows[0]['conditional_residual']<2e-7 and rows[0]['conditional_positive_definite']:
        r=dict(rows[0],index=0 if rows[0]['relaxed_curvature']>0 else 1);roots.append(r)
        np.savez_compressed(folder/'root_1.npz',U=states[0],X=m.X,C=m.C,mouth=m.mouth)
    for k in range(1,len(rows)):
        if rows[k-1]['Q']*rows[k]['Q']>=0:continue
        if k==1 and abs(rows[k-1]['Q'])<1e-8:continue
        q=(rows[k-1]['q']+rows[k]['q'])/2;u=states[k-1].ravel()
        for it in range(12):
            u,r=channel.solve(q,u)
            if abs(r['Q'])<1e-9 and r['conditional_residual']<2e-7:break
            q-=np.clip(r['Q']/r['relaxed_curvature'],-.05,.05)
        if abs(r['Q'])<1e-7 and r['conditional_residual']<2e-7:
            r['index']=0 if r['relaxed_curvature']>0 else 1;roots.append(r);np.savez_compressed(folder/('root_%d.npz'%len(roots)),U=u.reshape(-1,2),X=m.X,C=m.C,mouth=m.mouth)
    (folder/'roots.json').write_text(json.dumps(roots,indent=2));print('ROOTS',name,[(r['index'],r['Q'],r['normal_gaps']) for r in roots],flush=True)

if __name__=='__main__':run(defaults(),0,6.4,'N3_RRR_S1_U6p4')
