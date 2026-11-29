"""One registered beam shape sequence per distinct resolved sequence class."""
from pathlib import Path
import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
from physical_carrier_adapter import build_model,ms
if len(sys.argv)>1:
    HERE=HERE/sys.argv[1]
    from geometry_scaled_root_adapter import build_scaled_model as build_model
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
COL=['#146b9d','#dc6b24','#258858'];FIG=HERE/'Figures';DATA=HERE/'Data'

def carrier(m,q):
    nodes=m.nodes(q);x=np.linspace(0,1,41);gx,gw=np.polynomial.legendre.leggauss(24);out=[]
    for e,(a,b) in enumerate(m.elastic):
        v=m.ref[b]-m.ref[a];L=np.linalg.norm(v);phi=np.arctan2(v[1],v[0]);ss=x[:,None]*(gx[None,:]+1)/2;ww=x[:,None]*gw[None,:]/2
        angle=phi+6*ss*(1-ss)*q[m.BIDX[e]]
        if a in m.DIDX:angle+=((1-ss)-3*ss*(1-ss))*q[m.DIDX[a]]
        if b in m.DIDX:angle+=(ss-3*ss*(1-ss))*q[m.DIDX[b]]
        delta=L*(1+q[e])*np.c_[np.sum(ww*np.cos(angle),axis=1),np.sum(ww*np.sin(angle),axis=1)]
        out.append((nodes[a]+delta)*m.scale_length_mm*.8)
    return out

def draw(m,d,indices,labels,ident,title):
    states=[];allxy=[]
    for i in indices:
        q=np.fromstring(d.iloc[i].q,sep=';');nd={k:v*m.scale_length_mm*.8 for k,v in m.nodes(q).items()};cv=carrier(m,q)
        states.append((nd,cv));allxy.extend(nd.values())
    allxy=np.array(allxy);xmin,xmax=allxy[:,0].min()-2,allxy[:,0].max()+2
    fig=plt.figure(figsize=(16,8));gs=fig.add_gridspec(2,6,height_ratios=[2,1],hspace=.55,wspace=.34,top=.82,bottom=.11)
    for j,(i,label,(nd,cv)) in enumerate(zip(indices,labels,states)):
        ax=fig.add_subplot(gs[0,j])
        for v in cv:ax.plot(v[:,0],v[:,1],color='#586878',lw=1.4)
        for s,c in enumerate(COL,1):
            for suffix in ['m','p']:
                xy=np.vstack([nd[f'R{s}{suffix}'],nd[f'S{s}{suffix}']]);ax.plot(xy[:,0],xy[:,1],color=c,lw=2.0)
            xy=np.vstack([nd[f'S{s}m'],nd[f'S{s}p']]);ax.plot(xy[:,0],xy[:,1],color=c,lw=1.4)
        ax.scatter([nd['PB'][0],nd['PT'][0]],[nd['PB'][1],nd['PT'][1]],s=12,marker='s',color='#25333d')
        ax.set(aspect='equal',xlim=(xmin,xmax),ylim=(-2,82),xlabel='x (mm)',title=f'{label}\nU={d.iloc[i].U_physical_mm:.3f} mm')
        if j==0:ax.set_ylabel('Core y (mm)')
        ax.tick_params(labelsize=11);ax.grid(alpha=.1)
    ax=fig.add_axes([.075,.14,.39,.20])
    for s,c in enumerate(COL,1):ax.plot(d.U_physical_mm,d[f'S{s}_mouth_increment_physical_mm'],color=c,lw=1.8,label=f'S{s}')
    ax.axhline(.1,color='.6',ls=':',lw=.7);ax.axhline(.5,color='.6',ls='--',lw=.7)
    for i in indices[1:-1]:ax.axvline(d.iloc[i].U_physical_mm,color='.55',ls=':',lw=.6)
    ax.set(xlabel='Grip compression U (mm)',ylabel='Mouth increment Δg (mm)',xlim=(0,10.3992777778));ax.legend(ncol=3,frameon=False);ax.grid(alpha=.1)
    af=fig.add_axes([.60,.14,.37,.20]);force=d.reaction_model.to_numpy();af.plot(d.U_physical_mm,force/max(abs(force)),color='#263b4b',lw=1.8)
    force_ylabel='Normalized force' if HERE.name=='Geometry_Scaled_Root_Law' else 'Force / path max |force|'
    af.set(xlabel='Grip compression U (mm)',ylabel=force_ylabel,xlim=(0,10.3992777778));af.grid(alpha=.1)
    fig.suptitle(title,fontsize=18,fontweight='bold')
    fig.text(.5,.025,'Finite-rotation ROM core centerlines and slit arms; same-U event states kept separately. Condensed fixture continuum deformation is not reconstructed.',ha='center',fontsize=12)
    for ext in ['png','pdf','svg']:fig.savefig(FIG/f'{ident}_Full_Shape_Sequence.{ext}',dpi=210,bbox_inches='tight',facecolor='white')
    plt.close(fig)
    return [dict(index=int(i),label=label,Uphysical_mm=float(d.iloc[i].U_physical_mm),q=d.iloc[i].q,
                 all_mouth_increments_physical_mm=[float(d.iloc[i][f'S{s}_mouth_increment_physical_mm']) for s in (1,2,3)]) for i,label in zip(indices,labels)]

def run():
    df=pd.read_csv(DATA/'N3_PHYSICAL_PARAMETER_MAP.csv',keep_default_na=False);df=df[(~df.source_control)&df.solved]
    reg=ms.read(HERE/'CAMPAIGN_REGISTRATION.json');lookup={r['case_id']:r for r in reg['cases']};records=[]
    # Include completeness in class so a truncated word cannot represent a
    # completed one. Prefer p=0 and middle W where that class is available.
    cols=['family','opening_word_0p10mm','opening_word_0p50mm','finite_event_word','visible_reclosed_sites','mouth_x_sign_reversal_sites','complete']
    df['selection_distance']=abs(df.position_physical_mm)+abs(df.W_physical_mm-10.)
    for key,group in df.groupby(cols,dropna=False):
        r=group.sort_values(['selection_distance','g0_physical_mm']).iloc[0];ident=r.case_id;rc=lookup[ident]
        z=ms.read(HERE/'Branches'/ident/'result.json');d=pd.read_csv(z['branch_path'])
        m,mreg=build_model(rc['target_slit'],rc['inp_path'],rc['boundary_json'],rc['source_CAD_head_centers_native_mm'],rc['W_native_mm'])
        cert=[c for c in z['certificates'] if c['mechanical_snap']];indices=[0];labels=['Initial']
        for c in cert:
            candidates=np.flatnonzero((abs(d.U-c['U_event_mm'])<1e-6)&(d.sample_role=='event_before'))
            if len(candidates):
                i=int(candidates[0]);indices.extend([i,i+1]);ev=c['event'].replace('release_','S').replace('lambda','λ');labels.extend([f'Before {ev}',f'After {ev}'])
        # Six figure frames maximum. Additional finite events retain their
        # event q records in CSV and every path curve, never discarded data.
        if len(indices)>5:indices=indices[:5];labels=labels[:5]
        while len(indices)<5:
            start=d.iloc[indices[-1]].U_physical_mm;target=start+(float(d.U_physical_mm.max())-start)/(6-len(indices))
            i=int(np.argmin(abs(d.U_physical_mm-target)));indices.append(i);labels.append('Later stable state')
        indices.append(len(d)-1);labels.append('Full endpoint' if r.complete else 'Last certified prefix')
        title=f'{r.family.replace("_"," ")} | W={r.W_physical_mm:g}, g₀={r.g0_physical_mm:g}, p={r.position_physical_mm:g} mm\nOpening: {r.opening_word_0p10mm}; finite events: {r.finite_event_word}'
        if HERE.name=='Geometry_Scaled_Root_Law':title+=' | W³ local-root assumption'
        state=draw(m,d,indices,labels,ident,title)
        records.append(dict(case_id=ident,sequence_class=dict(zip(cols,key)),represented_cells=group.case_id.tolist(),
            figure_png=str((FIG/f'{ident}_Full_Shape_Sequence.png').resolve()),states=state,
            all_finite_event_states_preserved_in_result=z['branch_path'],input_sha256=z['inp_sha256']))
    ms.dump(DATA/'N3_SHAPE_SEQUENCE_REGISTRATION.json',dict(representatives=records,
        criterion='One representative for each family + opening word at 0.10/0.50 mm Euclidean mouth increment + finite word + threshold reclosure + mouth-x return + completeness class.',
        representation='Full ROM core centerlines, all three slit arms and actual gaps; condensed fixture continuum shapes unavailable.'))
    print('SHAPE_CLASSES',len(records),flush=True)

if __name__=='__main__':run()
