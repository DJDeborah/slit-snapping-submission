"""Export sampled physical maps, full paths and an explicit failure ledger."""
from pathlib import Path
import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
from physical_carrier_adapter import ms
if len(sys.argv)>1:HERE=HERE/sys.argv[1]
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
FIG=HERE/'Figures';DATA=HERE/'Data'
for p in [FIG,DATA]:p.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':15,'axes.titlesize':16,
    'axes.labelsize':16,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})

def word(hits):
    good=sorted((float(u),i+1) for i,u in enumerate(hits) if u is not None);groups=[]
    for u,i in good:
        if groups and abs(u-groups[-1][0])<1e-6:groups[-1][1].append(i)
        else:groups.append([u,[i]])
    return '→'.join('S'+str(v[0]) if len(v)==1 else '('+','.join('S'+str(i) for i in v)+')' for _,v in groups) or 'None'

def collect():
    reg=ms.read(HERE/'CAMPAIGN_REGISTRATION.json');rows=[];paths=[];events=[];secants=[];failures=[]
    for rc in reg['cases']:
        p=HERE/'Branches'/rc['case_id']/'result.json'
        if not p.exists():continue
        z=ms.read(p);r={k:z[k] for k in ['case_id','family','W_physical_mm','g0_physical_mm','position_physical_mm','solved','complete','outcome']}
        r['source_control']='source_control' in z['group_membership'];r['width_gap']='width_gap' in z['group_membership'];r['position_gap']='position_gap' in z['group_membership']
        if not z['solved']:
            r.update(resolved_final_Uphysical_mm=0.,failure_reason=z['error']);failures.append(dict(r,source_inp=z['inp_path'],error=z['error']))
            rows.append(r);continue
        d=pd.read_csv(z['branch_path']);d['case_id']=r['case_id'];d['family']=r['family'];paths.append(d)
        U=d.U_physical_mm.to_numpy();F=d.reaction_model.to_numpy();fn=F/max(np.max(abs(F)),1e-14);du=np.diff(U)
        mask=(du>1e-7)&(d.chart.to_numpy()[1:]==d.chart.to_numpy()[:-1])&(d.sample_role.to_numpy()[1:]=='regular')&(d.sample_role.to_numpy()[:-1]=='regular')
        k=np.full(len(du),np.nan);k[mask]=np.diff(fn)[mask]/du[mask];neg=mask&(k<-1e-5)
        th={a['threshold_physical_mm']:a for a in z['metrics']['threshold_competition']}
        cc=[c for c in z['certificates'] if c['mechanical_snap']];ev=cc[0] if cc else None
        inc=d[[f'S{i}_mouth_increment_physical_mm' for i in (1,2,3)]].to_numpy();running=np.maximum.accumulate(inc,axis=0)
        reclosed=[i+1 for i in range(3) if np.any((running[:,i]>=.1)&(inc[:,i]<.1)&np.array([ch[i]=='C' for ch in d.chart]))]
        failure=next((a['reason'] for a in reversed(z['audit']['audit']) if a['action']=='failure'),'')
        r.update(installed_architecture=z['installed_architecture'],resolved_final_Uphysical_mm=float(U[-1]),requested_final_Uphysical_mm=.8*z['audit']['target_Umax'],
            opening_word_0p10mm=word(th[.1]['first_crossing_Uphysical_mm']),opening_word_0p25mm=word(th[.25]['first_crossing_Uphysical_mm']),
            opening_word_0p50mm=word(th[.5]['first_crossing_Uphysical_mm']),
            finite_event_word='→'.join('S'+c['event'].rsplit('_',1)[-1] if c['event']!='lambda' else 'λ' for c in cc) or 'None',
            finite_event_count=len(cc),strict_target_first_isolated=z['metrics']['strict_single_first_pass'],
            first_finite_Uphysical_mm=None if ev is None else .8*ev['U_event_mm'],
            first_finite_actual_core_strain_percent=None if ev is None else 100*ev['before']['strain_core_actual'],
            first_finite_force_drop_percent=None if ev is None else 100*ev['force_drop_fraction'],
            negative_regular_U_fraction_percent=None if du[mask].sum()==0 else 100*float(du[neg].sum()/du[mask].sum()),
            negative_regular_U_length_mm=float(du[neg].sum()),regular_secant_covered_U_length_mm=float(du[mask].sum()),
            minimum_regular_normalized_secant_per_mm=None if not mask.any() else float(np.nanmin(k)),
            visible_reclosed_sites=','.join(f'S{i}' for i in reclosed) or 'None',
            mouth_x_sign_reversal_sites=','.join(f'S{i}' for i in sorted(set(i for c in cc for i in c['mechanical_snap_back_mouth_slits']))) or 'None',
            maximum_KKT=z['audit']['max_kkt'],maximum_RS_length_error_native_mm=z['audit']['max_RS_length_error_mm'],
            failure_reason=failure,local_law_sha256=z['registration']['local_law_parameters_sha256'],
            complete_K_sha256=z['registration']['complete_K_sha256'],input_sha256=z['inp_sha256'])
        if not r['complete']:failures.append(dict(r,source_inp=z['inp_path'],error=failure))
        rows.append(r)
        for c in cc:
            events.append(dict(case_id=r['case_id'],family=r['family'],W_physical_mm=r['W_physical_mm'],g0_physical_mm=r['g0_physical_mm'],position_physical_mm=r['position_physical_mm'],
                event=c['event'],Uphysical_mm=.8*c['U_event_mm'],actual_core_strain_before_percent=100*c['before']['strain_core_actual'],
                force_drop_percent=100*c['force_drop_fraction'],released_eigen=c['released_eigen'],landing_eigen=c['landing_eigen'],
                finite_q_norm=c['delta_q_norm'],mouth_x_sign_reversal_sites=','.join(map(str,c['mechanical_snap_back_mouth_slits'])),
                path_complete=r['complete']))
        for i in np.flatnonzero(mask):secants.append(dict(case_id=r['case_id'],U_before_mm=U[i],U_after_mm=U[i+1],normalized_force_secant_per_mm=k[i],negative=bool(neg[i]),chart=d.chart.iloc[i]))
    df=pd.DataFrame(rows).sort_values(['family','W_physical_mm','position_physical_mm','g0_physical_mm'])
    df.to_csv(DATA/'N3_PHYSICAL_PARAMETER_MAP.csv',index=False,encoding='utf-8-sig')
    pd.concat(paths,ignore_index=True).to_csv(DATA/'N3_ALL_RESOLVED_PATHS.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(events).to_csv(DATA/'N3_FINITE_EVENTS.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(secants).to_csv(DATA/'N3_REGULAR_FORCE_SECANTS.csv',index=False,encoding='utf-8-sig')
    ms.dump(DATA/'N3_BEAM_FAILURE_LEDGER.json',dict(failures=failures,scope='Certified local beam continuation prefix retained; failure is not absence of physical instability. No fit or unbracketed transition allowed.'))
    return df

def save(fig,name):
    for ext in ['png','pdf','svg']:fig.savefig(FIG/(name+'.'+ext),dpi=210,bbox_inches='tight',facecolor='white')
    plt.close(fig)

def decorate(ax,title,plane):
    labels=['8','10','12'] if plane=='width_gap' else ['−8','0','+8']
    yl='Nominal carrier $W$ (mm)' if plane=='width_gap' else 'Middle slit shift $p$ (mm)'
    ax.set(xticks=range(4),xticklabels=['0.03','0.06','0.12','0.24'],yticks=range(3),yticklabels=labels,xlabel='Initial vertical gap $g_0$ (mm)',ylabel=yl,title=title)
    ax.set_xticks(np.arange(-.5,4,1),minor=True);ax.set_yticks(np.arange(-.5,3,1),minor=True);ax.grid(which='minor',color='white',lw=1.5);ax.tick_params(which='minor',bottom=False,left=False)

def panel(ax,dd,col,title,plane,numeric=False):
    ys=[8.,10.,12.] if plane=='width_gap' else [-8.,0.,8.];gaps=[.03,.06,.12,.24]
    coord='W_physical_mm' if plane=='width_gap' else 'position_physical_mm'
    vals=[];complete=[]
    for y in ys:
        vv=[];cc=[]
        for g in gaps:
            r=dd[(dd[coord]==y)&(dd.g0_physical_mm==g)].iloc[0];v=r.get(col,np.nan)
            vv.append(v if r.solved else np.nan if numeric else 'Unresolved');cc.append(bool(r.complete))
        vals.append(vv);complete.append(cc)
    if numeric:
        arr=np.array(vals,float);cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#dbdfe2')
        bounds=dict(vmin=0.,vmax=100.) if col in ['negative_regular_U_fraction_percent','first_finite_force_drop_percent'] else {}
        im=ax.imshow(arr,origin='lower',cmap=cmap,aspect='auto',**bounds)
        if np.isfinite(arr).any():plt.colorbar(im,ax=ax,pad=.025,shrink=.85)
    else:
        words=sorted(set(str(v) for row in vals for v in row));cmap=ListedColormap(plt.get_cmap('Pastel1')(np.linspace(0,.95,len(words))));ix={w:i for i,w in enumerate(words)}
        im=ax.imshow([[ix[str(v)] for v in row] for row in vals],origin='lower',cmap=cmap,norm=BoundaryNorm(np.arange(len(words)+1)-.5,len(words)),aspect='auto')
    for j in range(3):
        for i in range(4):
            v=vals[j][i];s=('—' if pd.isna(v) else f'{v:.2f}') if numeric else str(v).replace('→','\n→ ')
            if not complete[j][i]:s+='\n†'
            color='white' if numeric and pd.notna(v) and np.dot(im.cmap(im.norm(v))[:3],[.2126,.7152,.0722])<.45 else '#17232c'
            size=13 if (not numeric and '(' in s) else 15
            ax.text(i,j,s,ha='center',va='center',fontsize=size,color=color)
    decorate(ax,title,plane)

def plots(df,only_opening=False,write_numbers=True,families=None):
    for family in (families or ['N3_S2','N3_S1','N3_S3']):
        allf=df[(df.family==family)&(~df.source_control)]
        for plane in ['width_gap','position_gap']:
            dd=allf[allf[plane]];ps='Width_Gap' if plane=='width_gap' else 'Position_Gap'
            fig,axs=plt.subplots(1,3,figsize=(14.2,5.4))
            panel(axs[0],dd,'opening_word_0p10mm','a  Opening at\nΔg ≥ 0.10 mm',plane)
            panel(axs[1],dd,'opening_word_0p50mm','b  Larger opening\nΔg ≥ 0.50 mm',plane)
            panel(axs[2],dd,'finite_event_word','c  Certified finite-event word',plane)
            title=f'{family.replace("_"," ")} | {ps.replace("_"," × ").lower()} | full source loading window'
            if HERE.name=='Geometry_Scaled_Root_Law':title+='\nW³ geometry-scaled local-root assumption'
            fig.suptitle(title,fontsize=19,fontweight='bold',y=1.02)
            fig.text(.5,-.025,'† = retained incomplete beam prefix; its word is unresolved beyond the saved endpoint. No interpolation between cells.',ha='center',fontsize=12)
            fig.tight_layout(w_pad=1.6);save(fig,f'{family}_{ps}_Opening_and_Finite_Sequence_Map')
            if only_opening:continue
            fig,axs=plt.subplots(1,3,figsize=(14.4,5.4))
            panel(axs[0],dd,'first_finite_actual_core_strain_percent','a  First finite event\nactual core strain (%)',plane,True)
            panel(axs[1],dd,'first_finite_force_drop_percent','b  First finite event\nforce drop (%)',plane,True)
            panel(axs[2],dd,'negative_regular_U_fraction_percent','c  Negative force secants\neligible regular U (%)',plane,True)
            title=f'{family.replace("_"," ")} | conditional beam strain and force response'
            if HERE.name=='Geometry_Scaled_Root_Law':title+='\nW³ geometry-scaled local-root assumption'
            fig.suptitle(title,fontsize=19,fontweight='bold',y=1.02)
            fig.text(.5,-.025,'Force normalized within each resolved path. † denotes an incomplete prefix; — means no certified finite event in the resolved prefix.',ha='center',fontsize=12)
            fig.tight_layout(w_pad=1.6);save(fig,f'{family}_{ps}_Critical_Strain_and_Force_Map')
    if not write_numbers:return
    grid=df[~df.source_control]
    ms.dump(HERE/'KEY_NUMBERS.json',dict(grid_cells=len(grid),completed_grid_paths=int(grid.complete.sum()),
        resolved_grid_prefixes=int(grid.solved.sum()),family_counts={f:dict(cells=len(d),complete=int(d.complete.sum()),resolved=int(d.solved.sum())) for f,d in grid.groupby('family')},
        failure_count=int((~grid.complete).sum()),requested_final_Uphysical_mm=float(df.requested_final_Uphysical_mm.max()),
        first_finite_actual_core_strain_percent_range=[float(grid.first_finite_actual_core_strain_percent.min()),float(grid.first_finite_actual_core_strain_percent.max())],
        finite_words=grid.finite_event_word.value_counts().to_dict(),opening_words_0p10mm=grid.opening_word_0p10mm.value_counts().to_dict(),
        note='Full-prefix categorical words and path completeness must be read together; source controls excluded from grid counts.'))

if __name__=='__main__':plots(collect())
