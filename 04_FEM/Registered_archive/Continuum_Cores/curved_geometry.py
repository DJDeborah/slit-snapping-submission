"""Constant NORMAL width around a prescribed smooth stress-free centreline.

Slits are rigid physical cavities (identical circular heads), with horizontal
cut axes. Moving a slit changes its position, not its shape.
"""
from regular_continuum import *
from shapely.geometry import Point
from shapely.affinity import affine_transform

def frame(p,z):
    H=p['H'];co=np.asarray(p.get('centerline_coefficients_mm',[p.get('bow_ratio',.02)*H]));k=np.arange(len(co))
    xx=np.sum(co*np.sin(np.pi*z)**2*np.cos(k*np.pi*z))
    slope=np.sum(co*(np.pi*np.sin(2*np.pi*z)*np.cos(k*np.pi*z)-k*np.pi*np.sin(np.pi*z)**2*np.sin(k*np.pi*z)))/H
    center=np.array([xx,z*H])
    t=np.array([slope,1.]);t/=np.linalg.norm(t);n=np.array([t[1],-t[0]])
    return center,n,t

def mesh(p):
    H,W=p['H'],p['W'];r=p['head_ratio']*W;D=p['cut_ratio']*W
    zs=np.linspace(0,1,101);frames=[frame(p,z) for z in zs]
    right=np.array([c+W/2*n for c,n,t in frames]);left=np.array([c-W/2*n for c,n,t in frames])
    domain=Polygon(np.vstack([right,left[::-1]]));sf=[]
    for z,g,side in zip(p['positions'],p['gaps'],p['sides']):
        center,n,t=frame(p,z);n=np.array([1.,0.]);t=np.array([0.,1.]);sign=1 if side=='R' else -1;cx=W/2-D+r
        cavity=Point(cx,0).buffer(r,resolution=24).union(box(cx,-g/2,W,g/2))
        nn=sign*n
        cavity=affine_transform(cavity,[nn[0],t[0],nn[1],t[1],center[0],center[1]])
        domain=domain.difference(cavity);sf.append((center,n,t,sign,g))
    if domain.geom_type!='Polygon' or not domain.is_valid:raise ValueError('Invalid cavity union')
    symmetric=(p.get('symmetric_mesh',False) and all(abs(v)<1e-10 for v in p.get('centerline_coefficients_mm',[0,0])[1::2]) and p['sides']==p['sides'][::-1] and np.allclose(p['gaps'],p['gaps'][::-1]) and np.allclose(p['positions'],1-np.array(p['positions'][::-1])))
    if symmetric:domain=domain.intersection(box(-2*W,-1,2*W+abs(p.get('bow_ratio',.02)*H),H/2))
    old=np.array(domain.exterior.coords[:-1]);vv=[]
    for a,b in zip(old,np.roll(old,-1,axis=0)):
        count=max(1,int(np.ceil(np.linalg.norm(b-a)/min(.8,p['mesh_h']))));vv.extend(a+(b-a)*np.arange(count)[:,None]/count)
    v=np.array(vv);seg=np.column_stack([np.arange(len(v)),np.roll(np.arange(len(v)),-1)])
    tr=triangle.triangulate(dict(vertices=v,segments=seg),'pq28a'+str(p['mesh_h']**2/2));X,C=tr['vertices'],tr['triangles']
    if symmetric:
        keep=np.flatnonzero(abs(X[:,1]-H/2)>1e-8);xr=X[keep].copy();xr[:,1]=H-xr[:,1];mapping=np.arange(len(X));mapping[keep]=np.arange(len(X),len(X)+len(keep));C=np.vstack([C,mapping[C][:,::-1]]);X=np.vstack([X,xr])
    lips=[];mouth=[]
    for center,n,t,sign,g in sf:
        local=np.column_stack([(X-center)@n,(X-center)@t]);pair=[]
        cx=W/2-D+r;join=cx+np.sqrt(r*r-g*g/4)
        for face in [-1,1]:
            ids=np.flatnonzero((abs(local[:,1]-face*g/2)<2e-8)&(sign*local[:,0]>=join-.025))
            # The head's polygon intercept is slightly different from the exact circle.
            ids=ids[np.argsort(local[ids,0])];pair.append(ids)
        if min(map(len,pair))<3:raise ValueError('Missing straight physical lip')
        lips.append(pair);mouth.append([int(q[np.argmax(sign*local[q,0])]) for q in pair])
    bottom=np.flatnonzero(X[:,1]<=p['clamp_bottom']*H+1e-8);top=np.flatnonzero(X[:,1]>=H*(1-p['clamp_top'])-1e-8)
    fixed=np.unique(np.r_[2*bottom,2*bottom+1,2*top,2*top+1])
    return X,C,lips,np.array(mouth),bottom,top,fixed,sf

class UniformModel(Model):
    def __init__(self,p):
        self.p=p;self.X,self.C,self.lips,self.mouth,self.bottom,self.top,self.fixed,sf=mesh(p)
        self.ndof=2*len(self.X);self.free=np.setdiff1d(np.arange(self.ndof),self.fixed);self.material=ContinuumEnergy(self.X,self.C,p['C10'],p['D1'],p['depth'])
        counts={};adj={}
        for c in self.C:
            for i in range(3):
                e=tuple(sorted((int(c[i]),int(c[(i+1)%3]))));counts[e]=counts.get(e,0)+1
        for (a,b),k in counts.items():
            if k==1:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
        self.contact_samples=[]
        for (lower,upper),(center,n,t,side,g) in zip(self.lips,sf):
            full=[];slaves=[]
            for lip,sign in [(lower,1),(upper,-1)]:
                root=int(lip[0] if side==1 else lip[-1]);mouth=int(lip[-1] if side==1 else lip[0]);lipset=set(map(int,lip))
                def walk(start,limit,head):
                    prev=start;cur=next(k for k in adj[start] if k not in lipset);arr=[];length=0.
                    for _ in range(2000):
                        yy=float((self.X[cur]-center)@t)
                        if head and sign*yy>1e-7:break
                        length+=np.linalg.norm(self.X[cur]-self.X[prev]);arr.append(cur)
                        if (head and abs(yy)<1e-7) or (not head and length>=limit):break
                        nxt=next(k for k in adj[cur] if k!=prev);prev,cur=cur,nxt
                    return arr
                arc=walk(root,0,True);outer=walk(mouth,3.,False)
                full.append(np.array(arc[::-1]+list(lip)+outer if side==1 else outer[::-1]+list(lip)+arc))
                # Retain the actual head and outer faces as slave quadrature too;
                # omit the shared deepest-head endpoint and its immediate neighbour.
                sarc=arc[:-2] if len(arc)>2 else []
                slaves.append(np.array(sarc[::-1]+list(lip)+outer if side==1 else outer[::-1]+list(lip)+sarc))
            for slave,master,sign in [(slaves[1],full[0],1),(slaves[0],full[1],-1)]:
                lengths=np.linalg.norm(np.diff(self.X[slave],axis=0),axis=1);w=(np.r_[lengths,0]+np.r_[0,lengths])/2
                self.contact_samples.append((slave,master,sign,.5*w*p['penalty']*p['depth'],np.zeros(len(slave),int)))

def baseline(n=3):
    p=defaults(n);reg=json.loads((Path(__file__).parent/'CENTERLINE_REGISTRATION.json').read_text())
    p.update(W=6.4,cut_ratio=.85,head_ratio=.1,sides='L'*n,centerline_coefficients_mm=reg['coefficients_mm'],symmetric_mesh=False,mesh_h=1.6)
    return p

if __name__=='__main__':
    import regular_continuum as rc
    rc.Model=UniformModel
    p=baseline();rc.run_case(p,Path(__file__).parent/'Pilot'/'UNIFORM_REGISTERED_V1',steps=60)
