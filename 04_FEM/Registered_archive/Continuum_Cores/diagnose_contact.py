from regular_continuum import *
ROOT=Path(__file__).resolve().parent;p=defaults();m=Model(p)
u=np.load(ROOT/'Pilot/N3_RRR_V7/states.npz')['U'][-1].ravel();a=m.evaluate(u)
v=-a['gradient'];v[m.fixed]=0;v/=np.linalg.norm(v)
out=[]
for h in [1e-3,1e-4,1e-5,1e-6,1e-7,1e-8]:
    ap=m.evaluate(u+h*v,False);am=m.evaluate(u-h*v,False)
    out.append(dict(h=h,expected=float(a['gradient']@v),actual=(ap['energy']-am['energy'])/(2*h),forward=ap['energy']-a['energy'],backward=am['energy']-a['energy']))
print(json.dumps(out,indent=2))
(ROOT/'CONTACT_DEBUG.json').write_text(json.dumps(out,indent=2))
def trace(z):
    x=m.X+z.reshape(-1,2);res=[]
    for si,(slave,master,sign,weight,pair) in enumerate(m.contact_samples):
        a=x[master[:-1]];b=x[master[1:]];t=b-a;ell=np.linalg.norm(t,axis=1);rel=x[slave,None,:]-a[None,:,:]
        ss=np.einsum('psd,sd->ps',rel,t)/ell**2;dist=np.linalg.norm(rel-np.clip(ss,0,1)[:,:,None]*t,axis=2);jj=np.argmin(dist,axis=1)
        for ii,k in enumerate(jj):
            g=sign*(R@t[k])@rel[ii,k]/ell[k];s=ss[ii,k];e=.5*weight[ii]*g*g if g<0 else 0
            if s<0 or s>1:
                endpoint=0 if s<0 else 1;vertex=k+endpoint
                if vertex in [0,len(master)-1]:e=0
                else:
                    prev=x[master[vertex]]-x[master[vertex-1]];nxt=x[master[vertex+1]]-x[master[vertex]];turn=prev[0]*nxt[1]-prev[1]*nxt[0]
                    e=.5*weight[ii]*dist[ii,k]**2 if sign*turn>0 else 0
            res.append(dict(sample=si,point=int(slave[ii]),pair=int(k),energy=float(e),g=float(g),s=float(s),xy=x[slave[ii]].tolist(),master_a=x[master[k]].tolist(),master_b=x[master[k+1]].tolist()))
    return res
before=trace(u);after=trace(u+1e-7*v)
print(json.dumps([(b,a) for b,a in zip(before,after) if abs(b['energy']-a['energy'])>1e-7],indent=2))
