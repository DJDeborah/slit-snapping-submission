from postprocess_uniform import *
CHANNELS=[('UNIFORM_S1_POSITION_U4p32',0,'UNI_13fda645b1'),('UNIFORM_S2_U2p24',1,'UNI_a8c6acdef5'),('UNIFORM_S3_POSITION_U3p20',2,'UNI_b4c5c52bac')]
out=[];fig,axs=plt.subplots(2,3,figsize=(11.2,8.6),gridspec_kw={'height_ratios':[1.4,1]});manifest=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text())
for col,(name,site,cid) in enumerate(CHANNELS):
    folder=ROOT/'Channels'/name;reg=json.loads((folder/'registration.json').read_text());p=reg['parameters'];m=UniformModel(p);raw=json.loads((folder/'roots.json').read_text());dedup=[]
    for i,r in enumerate(raw):
        if all(abs(r['q']-r0['q'])>1e-5 for j,r0 in dedup):dedup.append((i,r))
    a,s,b=stationary_triplet(raw);selected=[a,s,b];cert=[];states=[]
    for label,(i,r) in zip('ASB',selected):
        u=np.load(folder/f'root_{i+1}.npz')['U'];states.append(u);aa=m.evaluate(u);K=aa['H'][m.free][:,m.free].tocsc();lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True});d=lu.U.diagonal();err=lu.U-diags(d)@lu.L.T;ind=int(np.sum(d<0));res=float(max(abs(aa['gradient'][m.free])))
        cert.append(dict(state=label,index=ind,full_residual=res,energy=aa['energy'],apertures=r['normal_gaps'],factor_residual=float(np.linalg.norm(err.data)/np.linalg.norm(lu.U.data)),same_permutation=bool(np.array_equal(lu.perm_r,lu.perm_c))))
    if [c['index'] for c in cert]!=[0,1,0] or max(c['full_residual'] for c in cert)>1e-7:raise ValueError('Uncertified selector '+name)
    barrier=cert[1]['energy']-cert[0]['energy'];release=cert[0]['energy']-cert[2]['energy'];record=dict(case_id=cid,site=site+1,compression=reg['compression'],parameters=p,barrier_Nmm=barrier,release_Nmm=release,stationary_states=cert,channel_directory=str(folder.relative_to(ROOT)));out.append(record)
    ax=axs[0,col];xb=m.X+states[2];ax.add_collection(LineCollection(boundary(m.X,m.C),colors='.65',linewidths=.65,linestyles='--'));ax.add_collection(PolyCollection(xb[m.C],facecolor='#d4dfe4',edgecolor='none',rasterized=True));ax.add_collection(LineCollection(boundary(xb,m.C),colors='#344e5a',linewidths=.65));pair=m.mouth[site];ax.plot(xb[pair,0],xb[pair,1],color=COL[site],lw=3);ax.set(xlim=(-25,6),ylim=(0,81),aspect='equal',xlabel='x (mm)',ylabel='y (mm)' if col==0 else '',title=f'S{site+1} first  |  {p["sides"]}\n'+f'z = {p["positions"]}\nU/H = {100*reg["compression"]/p["H"]:.1f}%');ax.set_xticks([-20,0])
    rows=json.loads((folder/'curve.json').read_text());ax=axs[1,col];xs=np.array([r['normal_gaps'][site] for r in rows])/p['W'];ys=np.array([r['energy']-a[1]['energy'] for r in rows])*1000;xmax=b[1]['normal_gaps'][site]/p['W']+.1;keep=xs<=xmax;ax.plot(xs[keep],ys[keep],color=COL[site]);ax.set(xlim=(0,xmax),xlabel=f'S{site+1} normal aperture / W',ylabel='Energy relative to A (μJ)' if col==0 else '',title=f'Barrier {barrier*1e6:.2f} nJ\nRelease {release*1000:.2f} μJ')
    for label,(i,r) in zip('ASB',selected):
        xx=r['normal_gaps'][site]/p['W'];yy=(r['energy']-a[1]['energy'])*1000;ax.plot(xx,yy,'o',color=COL[site],ms=4);ax.annotate(label,(xx,yy),xytext=((-10,6) if label=='A' else (3,6)),textcoords='offset points',fontsize=9)
fig.tight_layout(h_pad=2.6);save(fig,'Figure_U6_Position_Selectors');(ROOT/'ALL_SELECTOR_CERTIFICATES.json').write_text(json.dumps(out,indent=2));print([(x['site'],x['barrier_Nmm'],x['release_Nmm']) for x in out])
