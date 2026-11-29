from curved_geometry import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection,LineCollection
from matplotlib.colors import ListedColormap,BoundaryNorm,TwoSlopeNorm
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parent;FIG=ROOT/'Figures';FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':14,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':220})
COL=['#246ba8','#df7832','#32926f','#9166ad']
def save(fig,name):
    for ext in ['png','pdf','svg']:fig.savefig(FIG/(name+'.'+ext),bbox_inches='tight')
    plt.close(fig)
def stationary_triplet(roots):
    unique=[]
    for i,r in enumerate(roots):
        hit=next((k for k,(j,s) in enumerate(unique) if abs(s['q']-r['q'])<1e-5),None)
        if hit is None:unique.append((i,r))
        elif abs(r['Q'])+r['conditional_residual']<abs(unique[hit][1]['Q'])+unique[hit][1]['conditional_residual']:unique[hit]=(i,r)
    unique.sort(key=lambda a:a[1]['q']);a=next(t for t in unique if t[1]['index']==0);s=next(t for t in unique if t[1]['index']==1 and t[1]['q']>a[1]['q']);b=next(t for t in unique if t[1]['index']==0 and t[1]['q']>s[1]['q']);return [a,s,b]
def boundary(X,C):
    cnt={}
    for c in C:
        for i in range(3):
            key=tuple(sorted((int(c[i]),int(c[(i+1)%3]))));cnt[key]=cnt.get(key,0)+1
    return [X[list(e)] for e,k in cnt.items() if k==1]
def classify(p,rows):
    good=[]
    for r in rows:
        if not r.get('converged',False) or not r.get('positive_definite',False):break
        good.append(r)
    ap=np.array([r['normal_gaps'] for r in good]);strain=np.array([r['strain'] for r in good]);force=np.array([r['force'] for r in good])
    opened=ap>np.array(p['gaps'])+.05*p['W'];bits=np.sum(opened*(2**np.arange(len(p['gaps']))),axis=1)
    persistent=opened.copy()
    for k in range(len(good)):
        persistent[k]=np.all(opened[k:k+3],axis=0) if k+3<=len(good) else False
    events=[]
    for i in range(ap.shape[1]):
        ids=np.flatnonzero(persistent[:,i])
        if len(ids):
            k=int(ids[0]);events.append(dict(site=i+1,frame=k,lower_strain=float(strain[max(k-1,0)]),upper_strain=float(strain[k])))
    events.sort(key=lambda a:(a['frame'],a['site']))
    jumps=[]
    for k in range(1,len(good)):
        da=ap[k]-ap[k-1];opening=np.flatnonzero(da>.1*p['W'])+1
        if len(opening) and force[k]<.98*force[k-1]:jumps.append(dict(frame=k,sites=opening.tolist(),newly_developed_sites=(np.flatnonzero(opened[k]&~opened[k-1])+1).tolist(),strain_lo=float(strain[k-1]),strain_hi=float(strain[k]),delta_aperture=da.tolist(),force_drop=float(force[k-1]-force[k])))
    transitions=[dict(frame=k,strain=float(strain[k]),from_bits=int(bits[k-1]),to_bits=int(bits[k])) for k in range(1,len(good)) if bits[k]!=bits[k-1]]
    return dict(frames=len(good),last_strain=float(strain[-1]),developed_opening_events=events,jump_candidates=jumps,state_transitions=transitions,final_apertures=ap[-1].tolist(),bit_states=bits.tolist())

def collect():
    manifest=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text());data={}
    for cid,p in manifest['cases'].items():
        folder=ROOT/'Uniform_Campaign'/cid
        retry=ROOT/'Uniform_Campaign_Retry'/cid
        if (retry/'status.json').exists() and json.loads((retry/'status.json').read_text()).get('completed'):folder=retry
        if not (folder/'curve.json').exists():continue
        rows=json.loads((folder/'curve.json').read_text());summary=classify(p,rows)
        summary['completed']=json.loads((folder/'status.json').read_text()).get('completed',False) if (folder/'status.json').exists() else False
        data[cid]=dict(parameters=p,summary=summary,curve=rows,source_directory=str(folder.relative_to(ROOT)))
    (ROOT/'UNIFORM_RESULTS.json').write_text(json.dumps(dict(manifest=manifest,cases=data),indent=2));return manifest,data

def baseline_figure():
    folder=ROOT/'Pilot/UNIFORM_REGISTERED_V1';p=json.loads((folder/'registration.json').read_text());m=UniformModel(p);rows=json.loads((folder/'curve.json').read_text());states=np.load(folder/'states.npz')['U']
    fig=plt.figure(figsize=(11.2,7.1));gs=fig.add_gridspec(2,4,height_ratios=[1,1.15],hspace=.45,wspace=.5)
    e=np.array([r['strain'] for r in rows]);f=np.array([r['force'] for r in rows]);mu=2*p['C10'];ap=np.array([r['normal_gaps'] for r in rows]);x=np.array([r['x_slit'] for r in rows]);ax=fig.add_subplot(gs[0,:2])
    for i in range(3):ax.plot(100*e,ap[:,i]/p['W'],color=COL[i],label=f'S{i+1}')
    ax.set(xlabel='Compression U/H (%)',ylabel='Normal aperture / W',title='a   Slit opening');ax.legend(frameon=False,ncol=3);ax.axvspan(2.8,3.,color='.8',alpha=.4)
    ax=fig.add_subplot(gs[0,2:]);
    for i in range(3):ax.plot(x[:,i]/p['W'],f/(mu*p['W']*p['depth']),color=COL[i],label=f'S{i+1}')
    ax.set(xlabel='Lateral slit displacement / W',ylabel='Top reaction / (μ b W)',title='b   Coupled displacement and force');ax.legend(frameon=False,ncol=3)
    for j,k in enumerate([0,14,15,40]):
        ax=fig.add_subplot(gs[1,j]);xx=m.X+states[k];ax.add_collection(PolyCollection(xx[m.C],facecolor='#cad6dc',edgecolor='none',rasterized=True));ax.add_collection(LineCollection(boundary(xx,m.C),colors='#41545d',linewidths=.5));ax.autoscale();ax.set_aspect('equal');ax.set_title(f'{chr(99+j)}   U/H = {100*e[k]:.1f}%',fontsize=13);ax.set_xlabel('x (mm)');
        ax.set_xlim(-25,5);ax.set_ylim(0,82);ax.set_xticks([-20,0])
        if j==0:ax.set_ylabel('y (mm)')
        for i,pair in enumerate(m.mouth):ax.plot(xx[pair,0],xx[pair,1],color=COL[i],lw=2)
    save(fig,'Figure_U2_Uniform_Opening')

def landscape_figure():
    folder=ROOT/'Channels/UNIFORM_S2_U2p24';p=baseline();m=UniformModel(p);rows=json.loads((folder/'curve.json').read_text());roots=json.loads((folder/'roots.json').read_text());ids=[i for i,r in stationary_triplet(roots)]
    roots=[roots[i] for i in ids];states=[np.load(folder/f'root_{i+1}.npz')['U'] for i in ids];ea=roots[0]['energy'];fig=plt.figure(figsize=(11.4,7.8));gs=fig.add_gridspec(2,5,height_ratios=[1,1.2],wspace=.8,hspace=.5)
    ax=fig.add_subplot(gs[0,:3]);x=np.array([r['normal_gaps'][1] for r in rows])/p['W'];y=np.array([r['energy']-ea for r in rows])*1000;ax.plot(x,y,color='#263943');ax.set(xlabel='S2 normal aperture / W',ylabel='Energy relative to A (μJ)',title='a   Relaxed energy at U/H = 2.8%')
    for label,r in zip('ASB',roots):ax.plot(r['normal_gaps'][1]/p['W'],(r['energy']-ea)*1000,'o',color=COL[1]);ax.annotate(label,(r['normal_gaps'][1]/p['W'],(r['energy']-ea)*1000),xytext=((-12,-15) if label=='A' else ((5,-15) if label=='S' else (5,8))),textcoords='offset points')
    ax=fig.add_subplot(gs[0,3:]);zoom=json.loads((folder/'barrier_zoom.json').read_text()) if (folder/'barrier_zoom.json').exists() else rows;zx=np.array([r['normal_gaps'][1] for r in zoom])/p['W'];zy=np.array([r['energy']-ea for r in zoom])*1e6;sel=zx<.03;ax.plot(zx[sel],zy[sel],color='#263943');ax.set(xlabel='S2 normal aperture / W',ylabel='Energy relative to A (nJ)',title='b   Escape barrier');ax.set_ylim(-2,9)
    for label,r in zip('AS',roots[:2]):ax.plot(r['normal_gaps'][1]/p['W'],(r['energy']-ea)*1e6,'o',color=COL[1]);ax.annotate(label,(r['normal_gaps'][1]/p['W'],(r['energy']-ea)*1e6),xytext=(5,8),textcoords='offset points')
    for j,(label,r,u) in enumerate(zip('ASB',roots,states)):
        ax=fig.add_subplot(gs[1,j]);xx=m.X+u;ax.add_collection(PolyCollection(xx[m.C],facecolor='#cedae0',edgecolor='none',rasterized=True));ax.add_collection(LineCollection(boundary(xx,m.C),colors='#40535c',linewidths=.4));ax.autoscale();ax.set_aspect('equal');ax.set_title(f'{label}   index {r["index"]}\na₂ = {r["normal_gaps"][1]:.3f} mm',fontsize=12);ax.set_xticks([])
        if j==0:ax.set_ylabel('y (mm)')
    evaluations=[m.material.evaluate(u) for u in states];ener=[v['element_energy'] if 'element_energy' in v else v.get('element_energies') for v in evaluations]
    # ContinuumEnergy stores element energies in N mm.
    if ener[0] is None:raise KeyError(str(evaluations[0].keys()))
    area=np.abs(np.cross(m.X[m.C[:,1]]-m.X[m.C[:,0]],m.X[m.C[:,2]]-m.X[m.C[:,0]]))*.5*p['depth'];delta=(ener[2]-ener[0])/area;limit=np.quantile(abs(delta),.985)
    ax=fig.add_subplot(gs[1,3]);pc=PolyCollection(m.X[m.C],array=delta,cmap='RdBu_r',norm=TwoSlopeNorm(0,-limit,limit),edgecolor='none',rasterized=True);ax.add_collection(pc);ax.autoscale();ax.set_aspect('equal');ax.set_title('c   ΔW = W(B) − W(A)',fontsize=12);ax.set_xticks([])
    az=fig.add_subplot(gs[1,4]);pz=PolyCollection(m.X[m.C],array=delta,cmap='RdBu_r',norm=TwoSlopeNorm(0,-limit,limit),edgecolor='none',rasterized=True);az.add_collection(pz);az.add_collection(LineCollection(boundary(m.X,m.C),colors='.4',linewidths=.5));cx=frame(p,.5)[0][0]+1.6;az.set(xlim=(cx-.8*p['W']*.1,cx+2.7*p['W']*.1),ylim=(40-2.5*p['W']*.1,40+2.5*p['W']*.1),aspect='equal');az.set_xticks([]);az.set_yticks([]);az.set_title('Root',fontsize=11);fig.colorbar(pz,ax=az,fraction=.15,pad=.15,label='ΔW (N/mm²)',extend='both')
    save(fig,'Figure_U3_Uniform_Landscape')
    certificate=[]
    for label,r,u in zip('ASB',roots,states):
        a=m.evaluate(u);K=a['H'][m.free][:,m.free].tocsc();lu=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True});d=lu.U.diagonal();er=lu.U-diags(d)@lu.L.T
        certificate.append(dict(state=label,index_by_full_LDL=int(np.sum(d<0)),same_permutations=bool(np.array_equal(lu.perm_r,lu.perm_c)),LDL_residual=float(np.linalg.norm(er.data)/np.linalg.norm(lu.U.data)),full_free_residual=float(max(abs(a['gradient'][m.free]))),energy=a['energy'],apertures=r['normal_gaps'],min_detF=a['min_detF']))
    (ROOT/'UNIFORM_STATIONARY_CERTIFICATE.json').write_text(json.dumps(dict(compression=2.24,barrier_Nmm=roots[1]['energy']-ea,release_Nmm=ea-roots[2]['energy'],states=certificate),indent=2))

def maps(manifest,data):
    colors=['#eeeeee',COL[0],COL[1],'#bfac92',COL[2],'#86b6c2','#aab87a','#a68aa5'];cmap=ListedColormap(colors);norm=BoundaryNorm(np.arange(-.5,8.5),8)
    fig,axs=plt.subplots(2,3,figsize=(12.4,7.6));axes=['common_gap','clamp_asymmetry','middle_position','orientation_N3','selector_S1_position','selector_S3_position'];labels=['Common gap g/W','Clamp asymmetry (cT − cB)/H','Middle slit position y2/H','Opening direction from bottom to top','LRR: lower slit position y1/H','RRL: upper slit position y3/H']
    for ax,axis,label,panel in zip(axs.flat,axes,labels,'abcdef'):
        entries=[a for a in manifest['axes'] if a['axis']==axis];entries.sort(key=lambda a:a['value']);mat=np.full((len(entries),61),np.nan)
        for j,a in enumerate(entries):
            if a['case_id'] in data:
                item=data[a['case_id']];bits=item['summary']['bit_states'];eps=np.array([r['strain'] for r in item['curve'][:len(bits)]])
                grid=np.linspace(0,.12,61);ids=np.searchsorted(eps,grid,side='right')-1;valid=grid<=eps[-1]+1e-9;mat[j,valid]=np.array(bits)[np.maximum(ids[valid],0)]
        masked=np.ma.masked_invalid(mat);ax.imshow(masked,origin='lower',aspect='auto',extent=[-.1,12.1,-.5,len(entries)-.5],cmap=cmap,norm=norm,interpolation='none');ax.set_yticks(range(len(entries)),[str(a['value']) if isinstance(a['value'],str) else f'{a["value"]:.4g}' for a in entries]);ax.set(xlabel='Compression U/H (%)',ylabel=label,title=f'{panel}   {axis.replace("_"," ")}');ax.set_xlim(0,12)
    handles=[Line2D([],[],marker='s',ls='',color=c,label=label,markersize=8) for c,label in zip(colors,['None','S1','S2','S1+S2','S3','S1+S3','S2+S3','All'])];fig.legend(handles=handles,loc='lower center',ncol=8,frameon=False,bbox_to_anchor=(.5,-.07));fig.tight_layout();save(fig,'Figure_U4_Parameter_Maps')
    fig,axs=plt.subplots(1,3,figsize=(11,6.6),gridspec_kw={'width_ratios':[1,1.35,1.3]})
    for ax,n,panel in zip(axs,[2,3,4],'abc'):
        entries=[a for a in manifest['axes'] if a['axis']==f'orientation_N{n}'];entries.sort(key=lambda a:a['value']);yt=[];yl=[]
        for j,a in enumerate(entries):
            yy=j*(n+1);yt.append(yy+(n-1)/2);yl.append(a['value'])
            if a['case_id'] not in data:continue
            d=data[a['case_id']];rows=d['curve'][:d['summary']['frames']];eps=np.array([r['strain'] for r in rows])*100;ap=np.array([r['normal_gaps'] for r in rows]);p=d['parameters']
            for i in range(n):
                ax.fill_between(eps,yy+i,yy+i+np.clip((ap[:,i]-p['gaps'][i])/p['W'],0,.9),color=COL[i],lw=0);ax.axhline(yy+i,color='.87',lw=.4,zorder=0)
        ax.set_yticks(yt,yl);ax.set(xlim=(0,12),xlabel='Compression U/H (%)',title=f'{panel}   {n} slits'+(' selected words' if n==4 else ' all words'));ax.invert_yaxis()
    fig.legend([Line2D([],[],color=COL[i],lw=4) for i in range(4)],[f'S{i+1}' for i in range(4)],loc='lower center',ncol=4,frameon=False,bbox_to_anchor=(.5,-.07));fig.tight_layout();save(fig,'Figure_U5_Opening_Sequences')

if __name__=='__main__':
    man,data=collect();baseline_figure();landscape_figure();maps(man,data)
    print('Postprocessed',len(data),'of',len(man['cases']))
