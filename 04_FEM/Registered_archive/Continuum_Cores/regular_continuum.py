"""Regular, constant-width slit strip; conservative plane-stress FE solver.

The outer envelope is straight. Every cavity is a horizontal kerf joined to
the SAME round head. Gap, head radius and cut depth are distinct parameters.
No local outer widening, fitted hinge, or artificial slit potential is used.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
import sys,json,time,hashlib
import numpy as np
import triangle
from scipy.sparse import coo_matrix,eye,diags
from scipy.sparse.linalg import spsolve,eigsh,splu
from scipy.linalg import cholesky
from scipy.linalg import eigh
from scipy.optimize import minimize
from shapely.geometry import Polygon,box
from continuum_energy_reference import ContinuumEnergy

def defaults(n=3):
    return dict(H=80.,W=8.,depth=1.,cut_ratio=.8,head_ratio=.075,
                gaps=[.24]*n,positions=np.linspace(1/(n+1),n/(n+1),n).tolist(),
                sides='R'*n,clamp_bottom=0.,clamp_top=0.,mesh_h=1.6,
                C10=.130872,D1=.153846,penalty=40.,max_strain=.12,contact_mode='closest',symmetric_mesh=True)

def geometry(p):
    H,W=p['H'],p['W'];D=p['cut_ratio']*W;r=p['head_ratio']*W
    # Polygon traced counterclockwise: bottom, right-side cavities ascending,
    # top, left-side cavities descending. A circular root joins the straight lips.
    pts=[[-W/2,0],[W/2,0]];mouths=[];lip_polylines=[]
    slots=[]
    for i,(z,g,s) in enumerate(zip(p['positions'],p['gaps'],p['sides'])):
        if not 0<g<2*r:raise ValueError('Kerf must lie in (0, 2 root radius)')
        y=z*H;cx=W/2-D+r;alpha=np.arcsin(g/(2*r))
        arc=np.linspace(-alpha,-2*np.pi+alpha,33)
        xx=cx+r*np.cos(arc);yy=y+r*np.sin(arc)
        path=np.vstack([[W/2,y-g/2],np.column_stack([xx,yy]),[W/2,y+g/2]])
        if s=='L':path[:,0]*=-1;path=path[::-1]
        slots.append((i,s,y,path))
    for i,s,y,path in sorted([s for s in slots if s[1]=='R'],key=lambda v:v[2]):pts.extend(path.tolist())
    pts.extend([[W/2,H],[-W/2,H]])
    for i,s,y,path in sorted([s for s in slots if s[1]=='L'],key=lambda v:v[2],reverse=True):pts.extend(path.tolist())
    vertices=[]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        a,b=np.array(a),np.array(b);length=np.linalg.norm(b-a)
        # Body boundary and straight lips sampled explicitly for contact tracking.
        hh=min(p['mesh_h'],.5) if abs(a[1]-b[1])<1e-9 and 0<a[1]<H else p['mesh_h']
        count=max(1,int(np.ceil(length/hh)))
        vertices.extend((a+(b-a)*np.arange(count)[:,None]/count).tolist())
    v=np.array(vertices);seg=np.column_stack([np.arange(len(v)),np.roll(np.arange(len(v)),-1)])
    symmetric=(p.get('symmetric_mesh',False) and p['sides']==p['sides'][::-1] and np.allclose(p['gaps'],p['gaps'][::-1]) and np.allclose(p['positions'],1-np.array(p['positions'][::-1])))
    if symmetric:
        half=Polygon(v).intersection(box(-W,-1,W,H/2))
        v=np.array(half.exterior.coords[:-1]);seg=np.column_stack([np.arange(len(v)),np.roll(np.arange(len(v)),-1)])
    tr=triangle.triangulate(dict(vertices=v,segments=seg),'pq28a'+str(p['mesh_h']**2/2))
    X,C=tr['vertices'],tr['triangles']
    if symmetric:
        keep=np.flatnonzero(abs(X[:,1]-H/2)>1e-8);mirror=X[keep].copy();mirror[:,1]=H-mirror[:,1]
        mapping=np.arange(len(X));mapping[keep]=np.arange(len(X),len(X)+len(keep))
        C=np.vstack([C,mapping[C][:,::-1]]);X=np.vstack([X,mirror])
    mouth=[];lips=[]
    for z,g,s in zip(p['positions'],p['gaps'],p['sides']):
        sig=1 if s=='R' else -1;y=z*H;xt=cx+np.sqrt(r*r-g*g/4)
        pair=[]
        for sign in [-1,1]:
            ids=np.flatnonzero((abs(X[:,1]-(y+sign*g/2))<1e-8)&(sig*X[:,0]>=xt-1e-8))
            ids=ids[np.argsort(X[ids,0])];pair.append(ids)
        if min(map(len,pair))<2:raise ValueError('Unregistered lip')
        lips.append(pair)
        mouth.append([int(np.argmin(np.linalg.norm(X-[sig*W/2,y-g/2],axis=1))),int(np.argmin(np.linalg.norm(X-[sig*W/2,y+g/2],axis=1)))])
    bottom=np.flatnonzero(X[:,1]<=p['clamp_bottom']*H+1e-9)
    top=np.flatnonzero(X[:,1]>=H*(1-p['clamp_top'])-1e-9)
    fixed=np.unique(np.r_[2*bottom,2*bottom+1,2*top,2*top+1])
    if p['clamp_bottom']+p['clamp_top']>=min(p['positions'])*2:raise ValueError('Invalid clamp registration')
    return X,C,lips,np.array(mouth),bottom,top,fixed

# t = b-a, r = point-a; coordinates ordered a,b,point.
T=np.zeros((4,6));T[:2,:2]=-np.eye(2);T[:2,2:4]=np.eye(2);T[2:,:2]=-np.eye(2);T[2:,4:]=np.eye(2)
R=np.array([[0.,-1.],[1.,0.]])

class Model:
    def __init__(self,p):
        self.p=p;self.X,self.C,self.lips,self.mouth,self.bottom,self.top,self.fixed=geometry(p)
        self.material=ContinuumEnergy(self.X,self.C,p['C10'],p['D1'],p['depth']);self.ndof=2*len(self.X)
        self.free=np.setdiff1d(np.arange(self.ndof),self.fixed)
        counts={};adj={}
        for c in self.C:
            for i in range(3):
                key=tuple(sorted((int(c[i]),int(c[(i+1)%3]))));counts[key]=counts.get(key,0)+1
        for (a,b),count in counts.items():
            if count==1:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
        self.contact_samples=[]
        for lower,upper in self.lips:
            for slave,master,sign in [(upper,lower,1),(lower,upper,-1)]:
                lens=np.linalg.norm(np.diff(self.X[slave],axis=0),axis=1)
                weight=(np.r_[lens,0]+np.r_[0,lens])/2
                if self.p.get('contact_mode')=='closest':
                    # Include the actual outer face adjoining the mouth. Without
                    # this face, a projected contact point passing the lip endpoint
                    # creates a discontinuous switch or a fictitious corner force.
                    side=1 if abs(self.X[master[-1],0]-p['W']/2)<1e-8 else -1
                    ym=self.X[master[0],1]
                    outer=np.flatnonzero((abs(self.X[:,0]-side*p['W']/2)<1e-8)&
                        ((self.X[:,1]-ym)*sign< -1e-8)&((self.X[:,1]-ym)*sign>=-3.))
                    outer=outer[np.argsort(-sign*self.X[outer,1])]
                    root=int(master[0] if side==1 else master[-1]);lipset=set(map(int,master));prev=root;cur=next(k for k in adj[root] if k not in lipset)
                    center_y=float((self.X[lower[0],1]+self.X[upper[0],1])/2);arc=[]
                    for _ in range(1000):
                        if sign*(self.X[cur,1]-center_y)>1e-8:break
                        arc.append(cur)
                        if abs(self.X[cur,1]-center_y)<1e-8:break
                        nxt=next(k for k in adj[cur] if k!=prev);prev,cur=cur,nxt
                    master=np.r_[arc[::-1],master,outer] if side==1 else np.r_[outer[::-1],master,arc]
                    # The neighbouring outer face is also a slave surface. Lip-only
                    # slaves let the two exterior faces pass through each other when
                    # a lip endpoint rounds the opposite mouth corner.
                    ys=self.X[slave[0],1]
                    slave_outer=np.flatnonzero((abs(self.X[:,0]-side*p['W']/2)<1e-8)&
                        ((self.X[:,1]-ys)*sign>1e-8)&((self.X[:,1]-ys)*sign<=3.))
                    slave_outer=slave_outer[np.argsort(sign*self.X[slave_outer,1])]
                    slave=np.r_[slave,slave_outer] if side==1 else np.r_[slave_outer[::-1],slave]
                    lens=np.linalg.norm(np.diff(self.X[slave],axis=0),axis=1)
                    weight=(np.r_[lens,0]+np.r_[0,lens])/2
                # Fixed reference pairing gives a continuous conservative contact
                # potential. Selected cases must be checked against finite-sliding
                # surface contact; this pairing is not silently called exact contact.
                xx=self.X[slave,0];mx=self.X[master,0]
                pairing=np.clip(np.searchsorted(mx,xx,side='right')-1,0,len(master)-2)
                self.contact_samples.append((slave,master,sign,weight*.5*p['penalty']*p['depth'],pairing))
    def boundary(self,u,U):
        v=u.copy().reshape(-1,2);v[self.bottom]=0.;v[self.top,0]=0.;v[self.top,1]=-U;return v.ravel()
    def contact(self,u,tangent):
        x=self.X+u.reshape(-1,2);ener=0.;grad=np.zeros(self.ndof);rows=[];cols=[];data=[];mingap=0.;active=0
        for slave,master,sign,weights,pairing in self.contact_samples:
            a=x[master[:-1]];b=x[master[1:]];t=b-a;ell=np.linalg.norm(t,axis=1)
            rel=x[slave,None,:]-a[None,:,:];ss=np.einsum('psd,sd->ps',rel,t)/(ell*ell)
            dist=np.linalg.norm(rel-np.clip(ss,0,1)[:,:,None]*t,axis=2)
            # End extension capped at half the adjacent reference lip spacing.
            j=pairing if self.p.get('contact_mode')=='paired' else np.argmin(dist,axis=1)
            exists=np.ones(len(slave),dtype=bool)
            for ii in np.flatnonzero(exists):
                k=j[ii];tv=t[k];rv=rel[ii,k];l=ell[k];A=R@tv;h=A@rv;g=sign*h/l;mingap=min(mingap,g)
                coeff=weights[ii];ids=np.array([master[k],master[k+1],slave[ii]]);dofs=(2*ids[:,None]+np.arange(2)).ravel()
                if self.p.get('contact_mode')!='paired' and (ss[ii,k]<0 or ss[ii,k]>1):
                    endpoint=0 if ss[ii,k]<0 else 1
                    if (endpoint==0 and k==0) or (endpoint==1 and k==len(master)-2):
                        continue
                    vertex=k+endpoint;prev=x[master[vertex]]-x[master[vertex-1]];nxt=x[master[vertex+1]]-x[master[vertex]]
                    turn=prev[0]*nxt[1]-prev[1]*nxt[0]
                    # A closest interior vertex is penetrating only at a reentrant
                    # material corner. Testing one facet normal here incorrectly
                    # flips the sign at a tangent extension with nonzero distance.
                    if sign*turn<=0:continue
                    active+=1
                    delta=x[slave[ii]]-x[ids[endpoint]]
                    J=np.zeros((2,6));J[:,4:]=np.eye(2);J[:,2*endpoint:2*endpoint+2]=-np.eye(2)
                    ener+=.5*coeff*(delta@delta);grad[dofs]+=coeff*(delta@J)
                    if tangent:
                        he=coeff*J.T@J;rows.extend(np.repeat(dofs,6));cols.extend(np.tile(dofs,6));data.extend(he.ravel())
                    continue
                if g>=0:continue
                active+=1
                bt=R.T@rv;dg=np.r_[bt/l-h*tv/l**3,A/l]*sign;vg=dg@T
                ener+=.5*coeff*g*g;grad[dofs]+=coeff*g*vg
                if tangent:
                    hg=np.zeros((4,4));hg[:2,:2]=-(np.outer(bt,tv)+np.outer(tv,bt)+h*np.eye(2))/l**3+3*h*np.outer(tv,tv)/l**5
                    hg[:2,2:]=R.T/l-np.outer(tv,A)/l**3;hg[2:,:2]=hg[:2,2:].T
                    hg=sign*T.T@hg@T;he=coeff*(np.outer(vg,vg)+g*hg)
                    rows.extend(np.repeat(dofs,6));cols.extend(np.tile(dofs,6));data.extend(he.ravel())
        out=dict(energy=ener,gradient=grad,min_contact_gap=mingap,active_contact_samples=active)
        if tangent:out['H']=coo_matrix((data,(rows,cols)),shape=(self.ndof,self.ndof)).tocsr()
        return out
    def evaluate(self,u,tangent=True):
        a=self.material.evaluate(u,tangent);b=self.contact(u,tangent)
        a['material_energy']=a['energy'];a['contact_energy']=b['energy'];a['energy']+=b['energy'];a['gradient']+=b['gradient']
        a['min_contact_gap']=b['min_contact_gap'];a['active_contact_samples']=b['active_contact_samples']
        if tangent:a['H']+=b['H']
        return a
    def solve(self,U,start=None,maxiter=100,tol=1e-5):
        u=np.zeros(self.ndof) if start is None else start.copy().ravel()
        old_U=-float(np.mean(u.reshape(-1,2)[self.top,1]))
        y0=self.p['clamp_bottom']*self.p['H']; y1=(1-self.p['clamp_top'])*self.p['H']
        u.reshape(-1,2)[:,1]-=(U-old_U)*np.clip((self.X[:,1]-y0)/(y1-y0),0,1)
        u=self.boundary(u,U)
        for it in range(maxiter):
            a=self.evaluate(u);g=a['gradient'][self.free];res=float(max(abs(g)))
            if res<tol:return u,a,dict(converged=True,iterations=it,residual=res)
            K=a['H'][self.free][:,self.free].tocsc();scale=max(abs(K.diagonal()))
            shift=0.;dx=None
            for k in range(12):
                du=spsolve(K+shift*eye(len(g),format='csc'),-g)
                if np.isfinite(du).all() and g@du<0 and max(abs(du))<5:dx=du;break
                shift=scale*1e-7 if shift==0 else shift*10
            if dx is None:dx=-g/max(scale,1)
            if max(abs(dx))>1:dx/=max(abs(dx))
            alpha=1.;accepted=False
            for ls in range(24):
                trial=u.copy();trial[self.free]+=alpha*dx
                try:b=self.evaluate(trial,False)
                except ValueError:alpha*=.5;continue
                if b['energy']<=a['energy']+1e-4*alpha*(g@dx)+1e-13:
                    u=trial;accepted=True;break
                alpha*=.5
            if not accepted:break
        def objective(z):
            trial=u.copy();trial[self.free]=z
            try:b=self.evaluate(trial,False)
            except ValueError:return 1.e20,np.zeros(len(z))
            return b['energy'],b['gradient'][self.free]
        opt=minimize(objective,u[self.free],jac=True,method='L-BFGS-B',options=dict(maxiter=2000,ftol=1e-15,gtol=tol*.1,maxls=40,maxcor=30))
        u[self.free]=opt.x;a=self.evaluate(u);res=float(max(abs(a['gradient'][self.free])))
        return u,a,dict(converged=res<tol,iterations=it+1,residual=res,lbfgs_iterations=int(opt.nit))
    def metrics(self,u,a,U):
        x=self.X+u.reshape(-1,2);mouth=self.mouth;g=np.linalg.norm(x[mouth[:,1]]-x[mouth[:,0]],axis=1)
        normal=[]
        for (lo,up),(lower,upper) in zip(mouth,self.lips):
            tangent=np.zeros(2)
            for lip in [lower,upper]:
                ends=x[lip[-1]]-x[lip[0]];tangent+=ends/np.linalg.norm(ends)
            n=R@tangent/np.linalg.norm(tangent);normal.append(float(n@(x[up]-x[lo])))
        return dict(U=U,strain=U/self.p['H'],force=-float(a['gradient'][2*self.top+1].sum()),energy=a['energy'],material_energy=a['material_energy'],contact_energy=a['contact_energy'],gaps=g.tolist(),normal_gaps=normal,x_slit=u.reshape(-1,2)[mouth,0].mean(axis=1).tolist(),min_detF=a['min_detF'],min_contact_gap=a['min_contact_gap'],active_contact_samples=a['active_contact_samples'])
    def stability(self,a,mode=False):
        K=a['H'][self.free][:,self.free].tocsc();K=(K+K.T)*.5
        try:
            lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True})
            d=lu.U.diagonal();error=lu.U-diags(d)@lu.L.T
            rel=float(np.linalg.norm(error.data)/max(np.linalg.norm(lu.U.data),1e-30))
            if np.array_equal(lu.perm_r,lu.perm_c) and np.all(d>0) and rel<1e-9:
                return dict(positive_definite=True,factorization_residual=rel),None
            if np.array_equal(lu.perm_r,lu.perm_c) and np.any(d<0) and rel<1e-9:
                w,v=eigsh(K,k=min(16,max(4,2*int(np.sum(d<0))+2)),sigma=0.,which='LM',tol=1e-8)
                j=int(np.argmin(w))
                if w[j]<0:
                    full=np.zeros(self.ndof);full[self.free]=v[:,j];full/=max(abs(full))
                    return dict(positive_definite=False,negative_directions=int(np.sum(d<0)),negative_eigenvalue=float(w[j]),factorization_residual=rel),full
        except RuntimeError:pass
        w,v=eigsh(K,k=1,which='SA',tol=1e-8,maxiter=30000)
        if w[0]>0:return dict(positive_definite=True,minimum_eigenvalue=float(w[0])),None
        full=np.zeros(self.ndof);full[self.free]=v[:,0];full/=max(abs(full))
        return dict(positive_definite=False,negative_eigenvalue=float(w[0])),full

def run_case(p,folder,steps=80):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);m=Model(p);np.savez_compressed(folder/'mesh.npz',X=m.X,C=m.C,mouth=m.mouth,bottom=m.bottom,top=m.top)
    p=dict(p,node_count=len(m.X),element_count=len(m.C));(folder/'registration.json').write_text(json.dumps(p,indent=2))
    u=np.zeros(m.ndof);records=[];states=[];t0=time.time()
    for U in np.linspace(0,p['max_strain']*p['H'],steps+1):
        u,a,info=m.solve(U,u,maxiter=160)
        stability,mode=m.stability(a) if info['converged'] else ({'positive_definite':False},None)
        escapes=[]
        if info['converged'] and mode is not None:
            for amplitude in [.002,.02,.1]:
                for sign in [-1,1]:
                    un,an,ni=m.solve(U,u+sign*amplitude*p['W']*mode,maxiter=260,tol=1e-7)
                    if ni['converged']:
                        st,_=m.stability(an)
                        if st['positive_definite']:escapes.append((un,an,ni,st))
                if escapes:break
            if escapes:
                source=dict(energy=a['energy'],gaps=m.metrics(u,a,U)['gaps'],negative_eigenvalue=stability['negative_eigenvalue'])
                u,a,info,stability=min(escapes,key=lambda z:z[1]['energy']);info['unstable_stationary_source']=source
                info['escape_candidates']=[dict(energy=e[1]['energy'],gaps=m.metrics(e[0],e[1],U)['gaps']) for e in escapes]
        row=m.metrics(u,a,U);row.update(info);row.update(stability);records.append(row);states.append(u.reshape(-1,2).copy())
        if len(records)%10==0 or not info['converged']:print(folder.name,len(records),U,info,row['gaps'],flush=True)
        (folder/'curve.json').write_text(json.dumps(records,indent=2))
        if not info['converged'] or not stability['positive_definite']:break
    np.savez_compressed(folder/'states.npz',U=np.array(states));status=dict(completed=len(records)==steps+1 and records[-1]['converged'] and records[-1]['positive_definite'],elapsed_s=time.time()-t0,frames=len(records),last_strain=records[-1]['strain'])
    (folder/'status.json').write_text(json.dumps(status,indent=2));print(folder.name,status,flush=True)
    return m,records,states

if __name__=='__main__':
    p=defaults();run_case(p,Path(__file__).parent/'Pilot'/'N3_RRR_V10',steps=60)
