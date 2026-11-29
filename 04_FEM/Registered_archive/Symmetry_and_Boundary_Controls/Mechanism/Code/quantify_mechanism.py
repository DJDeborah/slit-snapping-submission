"""Reuse completed native fields: reflection-parity transverse output and energies.

No response fit, new FEM solve, stationary branch claim or event interpolation.
"""
from pathlib import Path
import json, hashlib, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OLD=Path('F:/CodexOutputs/五样件对称性与破缺/PaperLogic')
SUMMARY=json.loads((OLD/'Data/Uniform_vs_Staggered_Reuse_Summary.json').read_text('utf8'))
COLOURS={'uniform15':'#28678b','staggered6':'#d16b25'}
LABEL={'uniform15':'Uniform parent, delta=0','staggered6':'Shifted inner cuts, delta=5.4 mm'}

def clean(v):
    if isinstance(v,dict):return {str(k):clean(z) for k,z in v.items()}
    if isinstance(v,(list,tuple,np.ndarray)):return [clean(z) for z in v]
    if isinstance(v,np.generic):return clean(v.item())
    if isinstance(v,Path):return str(v)
    if isinstance(v,float) and not np.isfinite(v):return None
    return v

def dump(path,v):
    path.write_text(json.dumps(clean(v),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')

def save_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(clean(rows))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def analyse(name):
    s=SUMMARY[name];src=Path(s['source_folder']);npz=OLD/'Data'/f'{name}_native_canonical_printed60.npz'
    d=dict(np.load(npz));meta=json.loads((src/'metadata.json').read_text('utf8'))
    hh={key:np.array(a,float) for key,a in meta['energy_histories'].items()}
    t=d['time_s'];g=d['mouth_distance_mm'];idx=d['mouth_node_indices'];ux=d['displacement_mm'][:,idx,0]
    # Lower/upper and S1..S5 are fixed reference-material identities.
    q=ux[:,0,0];qm=ux[:,4,1];centre=ux.mean(axis=2)
    plus=(centre+centre[:,::-1])/2;minus=(centre-centre[:,::-1])/2
    rows=[];dt=[]
    for k,time in enumerate(t):
        e={}
        for key,a in hh.items():
            z=int(np.argmin(abs(a[:,0]-time)));dt.append(float(abs(a[z,0]-time)))
            if abs(a[z,0]-time)>1e-5:raise RuntimeError('History/field time mismatch')
            e[key]=float(a[z,1])
        row=dict(case=name,frame=k,time_s=time,source_U_mm=d['core_shortening_mm'][k]/.6,
            printed_geometry_U_mm=d['core_shortening_mm'][k],source_P_N_depth1=d['source_reaction_N_at_depth1'][k],
            conditional_printed_P_N_depth12=7.2*d['source_reaction_N_at_depth1'][k],
            Q_S1lower_x_mm=q[k],Qmirror_S5upper_x_mm=qm[k],
            Q_even_x_mm=(q[k]+qm[k])/2,Q_odd_x_mm=(q[k]-qm[k])/2,
            central_mouth_centroid_x_mm=centre[k,2],mouth_centroid_mean_x_mm=centre[k].mean(),
            mouth_centroid_pair24_odd_x_mm=(centre[k,1]-centre[k,3])/2,
            mouth_centroid_even_L2_mm=np.linalg.norm(plus[k]),mouth_centroid_odd_L2_mm=np.linalg.norm(minus[k]),
            aperture_odd15_mm=g[k,0]-g[k,4],aperture_odd24_mm=g[k,1]-g[k,3],
            d24_nonadjacent_corner_mm=d['d24_S2upper_to_S4lower_mm'][k],
            proper_nonlocal_boundary_crossing_count=int(d['nonlocal_boundary_crossing_count'][k]),
            source_min_COPEN_mm=d['source_min_COPEN_mm'][k])
        row.update({f'g{i+1}_mm':g[k,i] for i in range(5)})
        for key,val in e.items():row['source_'+key+'_Nmm_depth1']=val
        row['source_work_minus_SE_KE_AE_VD_Nmm']=e['ALLWK']-e['ALLSE']-e['ALLKE']-e['ALLAE']-e['ALLVD']
        # Stored constitutive energy / work similarity only. Kinetic energy
        # under unchanged elapsed time would scale differently with velocity;
        # no conditional printed ALLKE is manufactured here.
        for key in ['ALLSE','ALLWK','ALLIE']:
            row['conditional_printed_'+key+'_Nmm_depth12']=4.32*e[key]
        row['KE_over_IE']=e['ALLKE']/e['ALLIE'] if e['ALLIE']>1e-12 else None
        rows.append(row)
    ev=s['events'][0];a=ev['before_frame'];b=ev['last_change_frame'];c=ev['display_after_frame']
    def delta(key):return rows[b][key]-rows[a][key]
    dg=g[b]-g[a];positive=np.maximum(dg,0);weights=positive**2/(positive@positive)
    odd=(dg-dg[::-1])/2
    h=hh['ALLKE'];window=(h[:,0]>=t[a])&(h[:,0]<=t[c]);ind=np.flatnonzero(window);j=ind[np.argmax(h[ind,1])]
    ie=hh['ALLIE'];jj=int(np.argmin(abs(ie[:,0]-h[j,0])))
    event=dict(case=name,before_frame=a,end_rapid_frame=b,display_after_frame=c,
        before=rows[a],end_rapid=rows[b],display_after=rows[c],
        delta_g_mm=dg,positive_increment_squared_weights=weights,
        finite_aperture_increment_Neff=1/(weights@weights),
        finite_aperture_increment_odd_power_fraction=(odd@odd)/(dg@dg),
        delta_Q_S1lower_x_mm=delta('Q_S1lower_x_mm'),
        delta_Qmirror_S5upper_x_mm=delta('Qmirror_S5upper_x_mm'),
        delta_Q_even_x_mm=delta('Q_even_x_mm'),delta_Q_odd_x_mm=delta('Q_odd_x_mm'),
        delta_central_mouth_centroid_x_mm=delta('central_mouth_centroid_x_mm'),
        source_delta_P_N_depth1=delta('source_P_N_depth1'),
        source_reaction_drop_fraction=1-rows[b]['source_P_N_depth1']/rows[a]['source_P_N_depth1'],
        source_delta_SE_Nmm=delta('source_ALLSE_Nmm_depth1'),
        source_delta_WK_Nmm=delta('source_ALLWK_Nmm_depth1'),
        source_delta_KE_Nmm=delta('source_ALLKE_Nmm_depth1'),
        source_work_minus_delta_SE_delta_KE_Nmm=delta('source_work_minus_SE_KE_AE_VD_Nmm'),
        source_peak_KE_before_to_displayafter_Nmm=h[j,1],source_time_at_peak_KE_s=h[j,0],
        KE_over_IE_at_peak_KE=h[j,1]/ie[jj,1],
        input_moved_during_rapid_interval_mm=delta('printed_geometry_U_mm'),
        meaning='Saved dynamic finite interval; moving prescribed displacement. Not an equilibrium critical point, fixed-U barrier or certified landing.')
    common=[dict(requested_U_mm=x['requested_printed_Ucore_mm'],selection='Nearest native frame, no interpolation',**rows[x['native_frame']]) for x in s['same_input_safe_comparisons']]
    exact=[]
    # Optional derived equal-input table. Only interpolation INSIDE smooth saved
    # post-event intervals, never between pre/post event or flagged crossings.
    for u in [5.5,6.0]:
        U=d['core_shortening_mm'];b2=int(np.searchsorted(U,u));a2=b2-1
        if a2<=c or max(d['nonlocal_boundary_crossing_count'][[a2,b2]]) or U[b2]-U[a2]>.08:
            raise RuntimeError('Not a registered smooth, screened interpolation interval')
        w=(u-U[a2])/(U[b2]-U[a2]);out={}
        for key in rows[a2]:
            aa,bb=rows[a2][key],rows[b2][key]
            if isinstance(aa,(float,int,np.floating,np.integer)) and isinstance(bb,(float,int,np.floating,np.integer)):
                out[key]=(1-w)*aa+w*bb
        out.update(case=name,requested_U_mm=u,printed_geometry_U_mm=u,
            selection='DERIVED smooth segment linear interpolation, not native saved frame',
            bracket_frames=[a2,b2],bracket_U_mm=U[[a2,b2]],weight=w,
            no_cross_snap_interpolation=True,bracket_nonlocal_crossing_counts=d['nonlocal_boundary_crossing_count'][[a2,b2]])
        exact.append(out)
    return dict(rows=rows,event=event,common_native=common,common_derived=exact,d=d,h=hh,
        history_field_max_time_mismatch_s=max(dt),sources={str(p):sha(p) for p in [npz,src/'metadata.json',src/'curve.json',src/'fields.npz']})

def figures(result):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axs=plt.subplots(2,3,figsize=(14.8,8.5))
    ax=axs[0,0];i=np.arange(5)
    for j,(n,r) in enumerate(result.items()):
        ax.bar(i+(j-.5)*.35,r['event']['delta_g_mm'],width=.35,label=LABEL[n],color=COLOURS[n])
    ax.set(xticks=i,xticklabels=['S1','S2','S3','S4','S5'],ylabel='Mouth-distance increment (mm)',title='a  Aperture recruitment in the first interval')
    ax.axhline(0,color='.7',lw=.6);ax.legend(fontsize=8,loc='upper left')
    ax=axs[0,1]
    names=['Q\nS1 lower','Mirror mate\nS5 upper','Even pair\noutput','Odd pair\noutput']
    for j,(n,r) in enumerate(result.items()):
        e=r['event'];vals=[e['delta_Q_S1lower_x_mm'],e['delta_Qmirror_S5upper_x_mm'],e['delta_Q_even_x_mm'],e['delta_Q_odd_x_mm']]
        ax.bar(np.arange(4)+(j-.5)*.35,vals,width=.35,color=COLOURS[n])
    ax.axhline(0,color='.7',lw=.6);ax.set(xticks=range(4),xticklabels=names,ylabel='Transverse increment (mm)',title='b  Signed transverse material output');ax.tick_params(axis='x',labelsize=9)
    ax=axs[0,2]
    for n,r in result.items():
        a=np.array([x['printed_geometry_U_mm'] for x in r['rows']]);p=np.array([x['source_P_N_depth1'] for x in r['rows']]);mask=(a>=3.7)&(a<=4.35)
        ax.plot(a[mask],p[mask],'-o',ms=2.7,color=COLOURS[n]);e=r['event'];k=[e['before_frame'],e['end_rapid_frame']];ax.scatter(a[k],p[k],s=34,facecolors='white',edgecolors=COLOURS[n],zorder=5)
    ax.set(xlabel='Core shortening, mapped 60% geometry (mm)',ylabel='Source reaction (N, depth 1 mm)',title='c  Nearly equal onset; different force drop')
    for n,r in result.items():
        rows=r['rows'];u=np.array([x['printed_geometry_U_mm'] for x in rows]);mask=u<=6.3
        axs[1,0].plot(u[mask],[x['Q_S1lower_x_mm'] for x in rows if x['printed_geometry_U_mm']<=6.3],color=COLOURS[n],label=LABEL[n])
        axs[1,1].plot(u[mask],[x['source_ALLSE_Nmm_depth1'] for x in rows if x['printed_geometry_U_mm']<=6.3],color=COLOURS[n])
        h=r['h'];e=r['event'];t0=e['before']['time_s'];t1=e['display_after']['time_s'];z=(h['ALLKE'][:,0]>=t0-.08)&(h['ALLKE'][:,0]<=t1+.15)
        axs[1,2].plot(h['ALLKE'][z,0]-t0,h['ALLKE'][z,1],'-o',ms=2.5,color=COLOURS[n])
    axs[1,0].axhline(0,color='.7',lw=.6);axs[1,0].set(xlabel='Core shortening, mapped 60% geometry (mm)',ylabel='Q transverse displacement (mm)',title='d  Single-point output after release')
    axs[1,1].set(xlabel='Core shortening, mapped 60% geometry (mm)',ylabel='Source ALLSE (N mm, depth 1 mm)',title='e  Stored energy along recorded paths')
    axs[1,2].set(xlabel='Time from own pre-interval frame (s)',ylabel='Source ALLKE (N mm, depth 1 mm)',title='f  Kinetic transient during release')
    fig.suptitle('Axial-reflection breaking changes recruitment and signed material output',fontsize=16)
    fig.text(.5,.015,'Canonical RLRLR, geometry mapped by 0.6; Q is the fixed S1 lower-lip material node. Event increments use each own before/end native frames.\nForces and energies retain original 100-mm, depth-1-mm source units. All displayed U<6.3 mm precede the first proper nonlocal boundary crossing; this is a screen, not convergence.',ha='center',fontsize=8.5)
    fig.subplots_adjust(top=.9,bottom=.14,left=.065,right=.99,hspace=.40,wspace=.30)
    for ext in ['png','pdf','svg']:fig.savefig(ROOT/'Figures'/f'01_First_Interval_Recruitment_Output_Energy.{ext}',dpi=210)
    plt.close(fig)
    fig,axs=plt.subplots(2,2,figsize=(12.2,8))
    for n,r in result.items():
        rows=[x for x in r['rows'] if x['printed_geometry_U_mm']<=6.3];u=[x['printed_geometry_U_mm'] for x in rows];co=COLOURS[n]
        axs[0,0].plot(u,[x['Q_even_x_mm'] for x in rows],color=co,label=LABEL[n]);axs[0,1].plot(u,[x['Q_odd_x_mm'] for x in rows],color=co)
        axs[1,0].plot(u,[x['central_mouth_centroid_x_mm'] for x in rows],color=co)
        axs[1,1].plot(u,[x['mouth_centroid_pair24_odd_x_mm'] for x in rows],color=co)
    for a in axs.flat:a.axhline(0,color='.7',lw=.6);a.set_xlabel('Core shortening, mapped 60% geometry (mm)')
    axs[0,0].set(ylabel='(uQx + uQmirror,x)/2 (mm)',title='a  My-even transverse pair output');axs[0,0].legend(fontsize=9)
    axs[0,1].set(ylabel='(uQx - uQmirror,x)/2 (mm)',title='b  My-odd transverse pair output')
    axs[1,0].set(ylabel='Central mouth-centroid displacement (mm)',title='c  My-even central output remains strongly transverse')
    axs[1,1].set(ylabel='(uS2-centre,x - uS4-centre,x)/2 (mm)',title='d  Odd spatial distribution of transverse motion')
    fig.suptitle('My means top-bottom reflection; it does not prohibit lateral bending',fontsize=16)
    fig.text(.5,.02,'My: (x,y) -> (x,60-U-y); fixed material correspondence S1 lower <-> S5 upper.\nFor the asymmetric child, reversal labels define comparable outputs across the +/-delta geometry family; they do not assert a self-symmetry of that geometry.',ha='center',fontsize=9)
    fig.subplots_adjust(top=.89,bottom=.15,left=.09,right=.98,hspace=.38,wspace=.27)
    for ext in ['png','pdf','svg']:fig.savefig(ROOT/'Figures'/f'02_Transverse_Output_Parity.{ext}',dpi=210)
    plt.close(fig)
    # Compact Word panel at actual insertion width about 17cm. Never shrink
    # the full six-panel figure until its labels become unreadable.
    with plt.rc_context({'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,'xtick.labelsize':8.5,'ytick.labelsize':8.5,'legend.fontsize':8}):
        fig,axs=plt.subplots(2,2,figsize=(6.6,4.8))
        for j,(n,r) in enumerate(result.items()):
            co=COLOURS[n];e=r['event'];axs[0,0].bar(np.arange(5)+(j-.5)*.34,e['delta_g_mm'],width=.34,color=co,label='Uniform' if j==0 else 'Shifted')
            vals=[e['delta_Q_S1lower_x_mm'],e['delta_Qmirror_S5upper_x_mm'],e['delta_Q_even_x_mm'],e['delta_Q_odd_x_mm']]
            axs[0,1].bar(np.arange(4)+(j-.5)*.34,vals,width=.34,color=co)
            rows=r['rows'];u=np.array([x['printed_geometry_U_mm'] for x in rows]);mask=(u>=3.75)&(u<=4.3)
            p=np.array([x['source_P_N_depth1'] for x in rows]);se=np.array([x['source_ALLSE_Nmm_depth1'] for x in rows]);k=[e['before_frame'],e['end_rapid_frame']]
            axs[1,0].plot(u[mask],p[mask],'-o',ms=2,color=co,lw=1.1);axs[1,0].scatter(u[k],p[k],s=14,facecolors='white',edgecolors=co,zorder=5)
            axs[1,1].plot(u[mask],se[mask],'-o',ms=2,color=co,lw=1.1);axs[1,1].scatter(u[k],se[k],s=14,facecolors='white',edgecolors=co,zorder=5)
        axs[0,0].set(xticks=range(5),xticklabels=['S1','S2','S3','S4','S5'],ylabel='Mouth increment (mm)',title='a  Aperture recruitment');axs[0,0].legend(loc='upper left',frameon=False)
        axs[0,1].set(xticks=range(4),xticklabels=['Q','Q*','X+','X−'],ylabel='Transverse increment (mm)',title='b  Material-output increment')
        for a in axs[0]:a.axhline(0,color='.7',lw=.5)
        axs[1,0].set(xlabel='Core shortening, 60% map (mm)',ylabel='Reaction (N; source)',title='c  First recorded reaction drop')
        axs[1,1].set(xlabel='Core shortening, 60% map (mm)',ylabel='ALLSE (N mm; source)',title='d  Recorded stored energy')
        fig.text(.5,.025,'Q: S1 lower lip; Q*: S5 upper lip; X±=(uQx±uQ*x)/2.\nSource force/energy: original 100-mm geometry, depth 1 mm.\nFinite dynamic intervals: stored-energy loss is not an escape barrier.',ha='center',fontsize=8.5,linespacing=1.25)
        fig.subplots_adjust(left=.105,right=.985,top=.93,bottom=.22,wspace=.37,hspace=.48)
        for ext in ['png','pdf','svg']:fig.savefig(ROOT/'Figures'/f'Word_Mechanism.{ext}',dpi=300)
        plt.close(fig)

def main():
    results={n:analyse(n) for n in ['uniform15','staggered6']}
    rows=sum([r['rows'] for r in results.values()],[]);save_csv(ROOT/'Data/Native_Transverse_Energy_States.csv',rows)
    dump(ROOT/'Data/First_Interval_Quantitative_Comparison.json',{n:r['event'] for n,r in results.items()})
    common=sum([r['common_native'] for r in results.values()],[]);save_csv(ROOT/'Data/Near_Common_Input_Native_Frames.csv',common);dump(ROOT/'Data/Near_Common_Input_Native_Frames.json',common)
    derived=sum([r['common_derived'] for r in results.values()],[]);dump(ROOT/'Data/Equal_Input_Smooth_Interpolation_DERIVED.json',derived)
    figures(results)
    dump(ROOT/'QA/Native_Mechanism_Registration.json',dict(
        geometry=dict(source_H_mm=100,source_W_mm=12.5,source_depth_mm=1,spatial_scale=.6,printed_H_mm=60,printed_W_mm=7.5,conditional_printed_depth_mm=12,
            source_gaps_uniform_mm=[15,15,15,15],source_gaps_child_mm=[6,24,6,24],mapped_delta_mm=5.4,
            canonical_slit_code='RLRLR',mirror='Axial y reflection, x unchanged; not left-right reflection',
            actual_IMG4070='Photograph installation is a complete half-turn of this canonical export. No direct printed video equivalence claimed.'),
        material=dict(C10_MPa=.130872,D1_inverse_MPa=.153846,model='compressible neo-Hookean, CPS3 plane stress'),
        boundary='BOTTOM U1=U2=0; TOP U1=0, U2=-14 source mm via smooth12s, then3s hold; all-exterior frictionless HARD contact',
        procedure='Abaqus Standard implicit Dynamic, application QUASI-STATIC; existing completed source jobs',
        energy=dict(recorded=list(results['uniform15']['h']),force_units='Original source cohort N at depth1mm',energy_units='Original source cohort Nmm at depth1mm',
            conditional_spatial_force_scale=7.2,conditional_spatial_energy_scale=4.32,
            conditional_scaling_scope='Homogeneous 2D constitutive field similarity at same strain field; no new 60%-size dynamics or printed TPU validation. Inertia under same time need not scale as static forces.',
            work_balance_remainder='ALLWK-ALLSE-ALLKE-ALLAE-ALLVD; unreported channels / numerical dissipation not resolved. Do not relabel as a measured barrier or intrinsic dissipation.'),
        transverse_registration=dict(Q='S1 lower mouth reference-material node',Qmirror='S5 upper mouth reference-material node',even='(uQx+uQmirror,x)/2',odd='(uQx-uQmirror,x)/2',central='mean of S3 lower/upper mouth material x displacements'),
        sources={n:r['sources'] for n,r in results.items()},history_field_max_time_mismatch_s={n:r['history_field_max_time_mismatch_s'] for n,r in results.items()},
        no_new_solve=True,no_fit=True,no_cross_snap_interpolation=True,
        finite_U_stability_scope='Native fields retain X,U,V,connectivity and mouths, only minimum COPEN. Full active pairs/multipliers, consistent tangent and equilibrium residual absent; no native critical-cone odd-mode stability certificate reconstructed.',
        screened_window='Main path figures stopU6.3mm, before uniform first proper nonlocal crossing atU6.742508mm. Zero crossings only screens topology; local contact overclosures and mesh/rate convergence remain unestablished.'))
    print(json.dumps({n:{key:r['event'][key] for key in ['delta_Q_S1lower_x_mm','delta_Q_odd_x_mm','source_reaction_drop_fraction','source_delta_SE_Nmm','KE_over_IE_at_peak_KE']} for n,r in results.items()},indent=2))

if __name__=='__main__':main()
