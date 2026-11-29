"""Incremental continuum observables. No solver, extractor or fitting changes.

Observed dynamic force drops are candidates, not tangent/fold certificates.
All100 registered map cells remain visible, including numerical/infrastructure
states. Source/pair controls are processed separately and excluded from grids.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import json,hashlib,csv,argparse,time,gc
from collections import Counter
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
CFG=dict(version='observed_continuum_candidates_v1',opening_thresholds_physical_mm=[.1,.25,.5],
         sustained_frames=3,force_detector_median_frames=3,force_peak_prominence_fraction=.05,
         force_drop_min_fraction_of_path_peak=.10,event_max_driven_U_physical_mm=.25,event_max_time_s=.30,
         coupled_aperture_change_physical_mm=.10,event_exclusion_padding_time_s=.05,
         meaningful_internal_energy_fraction=.01,kinetic_internal_max=.05,artificial_internal_max=.05,
         driven_increment_min_physical_mm=1e-6,near_initial_aperture_increment_physical_mm=.02,
         near_zero_mouth_gap_physical_mm=.02,negative_secant_tolerance_per_physical_mm=0.,
         classical_arclength_snapback='not_tested_under_prescribed_monotone_grip_compression')

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def clean(z):
    if isinstance(z,dict):return {str(k):clean(v) for k,v in z.items()}
    if isinstance(z,(tuple,list)):return [clean(v) for v in z]
    if isinstance(z,np.ndarray):return clean(z.tolist())
    if isinstance(z,np.generic):return clean(z.item())
    if isinstance(z,float) and not np.isfinite(z):return None
    return z
def dump(p,z):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(clean(z),indent=2,allow_nan=False),encoding='utf-8')
def word(groups):return 'none' if not groups else '→'.join('{'+','.join(g)+'}' if len(g)>1 else g[0] for g in groups)
def sustained_first(v,threshold):
    hit=v>=threshold;n=CFG['sustained_frames']
    if len(hit)<n:return None
    ix=np.flatnonzero(np.convolve(hit.astype(int),np.ones(n,dtype=int),'valid')==n)
    return None if len(ix)==0 else int(ix[0])
def ordered_hits(hits):
    have=sorted((k,s+1) for s,k in enumerate(hits) if k is not None)
    groups=[]
    for k,s in have:
        if not groups or groups[-1][0]!=k:groups.append((k,[]))
        groups[-1][1].append('S'+str(s))
    return word([g for _,g in groups])
def energy(z,name,T):
    key='energy_'+name
    if key not in z.files:return None
    t=z[key+'_time_s'];v=z[key]
    keep=np.r_[True,np.diff(t)>0]
    return np.interp(T,t[keep],v[keep])

def candidate_events(T,U,F,A,eps):
    peak=max(float(F.max()),0.)
    if peak<=0:return [],np.array(F)
    fm=median_filter(F,size=CFG['force_detector_median_frames'],mode='nearest')
    peaks,_=find_peaks(fm,prominence=CFG['force_peak_prominence_fraction']*peak)
    raw=[]
    for p in peaks:
        window=np.flatnonzero((np.arange(len(T))>p)&(T-T[p]<=CFG['event_max_time_s']+1e-10)&
                              (U-U[p]<=CFG['event_max_driven_U_physical_mm']+1e-10)&(U>=U[p]-1e-7))
        if not len(window):continue
        j=int(window[np.argmin(fm[window])]);drop=float(fm[p]-fm[j])
        if drop<CFG['force_drop_min_fraction_of_path_peak']*peak:continue
        da=A[j]-A[p]
        labels=['S'+str(s+1)+('+' if v>0 else '−') for s,v in enumerate(da) if abs(v)>=CFG['coupled_aperture_change_physical_mm']]
        raw.append(dict(peak_frame=int(p),landing_window_minimum_frame=j,time_start_s=float(T[p]),time_end_s=float(T[j]),
                        U_start_physical_mm=float(U[p]),U_end_physical_mm=float(U[j]),epsilon_core_start=float(eps[p]),
                        force_before_median_native_N=float(fm[p]),force_after_median_native_N=float(fm[j]),
                        force_drop_native_N=drop,force_drop_fraction_of_path_peak=drop/peak,
                        force_drop_fraction_of_before=drop/fm[p] if fm[p]>0 else None,
                        aperture_changes_physical_mm=da,response_participants=labels,
                        coupled_aperture_candidate=bool(labels),evidence='Observed force/aperture transient candidate; no static tangent or attractor certificate.'))
    # Overlapping observation windows describe one candidate; retain largestdrop.
    groups=[]
    for r in raw:
        if not groups or r['peak_frame']>max(x['landing_window_minimum_frame'] for x in groups[-1]):groups.append([r])
        else:groups[-1].append(r)
    return [max(g,key=lambda r:r['force_drop_native_N']) for g in groups],fm

def effective_geometry(meta):
    cid=meta['case_id'];g=meta['geometry_registration']
    if 'SOURCE_CTRL' in cid or 'PAIR_BACKEND_CONTROL' in cid or 'ARCHIVED_EXPLICIT' in cid:
        p=ROOT/'Geometry/SOURCE_CONTROL_PURE_REGISTRATIONS.json'
        if p.exists():g=next(r for r in read(p)['cases'] if r['family']==meta['family'])
    return g

def process(folder,plots=True):
    meta=read(folder/'metadata.json');p=folder/'fields.npz';cid=meta['case_id']
    if meta.get('status')!='completed_and_extracted':raise ValueError('Metadata doesnot authorize completed fields')
    assert sha(p)==meta['fields_npz_sha256'],'NPZ hash differsfrom completed extractor record'
    out=HERE/'Cases'/cid;out.mkdir(parents=True,exist_ok=True)
    cfgsha=hashlib.sha256(json.dumps(CFG,sort_keys=True).encode()).hexdigest();old=out/'metrics.json'
    if old.exists():
        r=read(old)
        if r.get('fields_npz_sha256')==meta['fields_npz_sha256'] and r.get('processor_sha256')==sha(__file__) and r.get('metadata_sha256')==sha(folder/'metadata.json') and (not plots or (out/'Actual_Continuum_Shape_Sequence.png').exists()):return r
    g=effective_geometry(meta);scale=float(meta['physical_scale'])
    with np.load(p) as z:
        T=z['time_s'];U=z['U_grip_physical_mm'];F=z['F_compressive_native_N'];eps=z['epsilon_core_actual'];A=z['mouth_increment_physical_mm'];G=z['mouth_gap_physical_mm'];X=z['xy_native_mm'];labels=z['node_labels'];ml=z['mouth_lower_index'];mu=z['mouth_upper_index'];cb=z['core_bottom_index'];ct=z['core_top_index'];gb=z['grip_bottom_index'];gt=z['grip_top_index'];disp=z['U_native_mm']
        assert all(np.all(np.isfinite(v)) for v in [T,U,F,eps,A,G,X,disp])
        assert np.all(np.diff(T)>0),'Frames must be strictlychronological'
        replay_gap=np.linalg.norm((X[mu]+disp[:,mu])-(X[ml]+disp[:,ml]),axis=2)*scale
        replay_eps=-(disp[:,ct,1].mean(1)-disp[:,cb,1].mean(1))/(float(g['core_planes_native_mm'][1])-float(g['core_planes_native_mm'][0]))
        replay_U=-(disp[:,gt,1].mean(1)-disp[:,gb,1].mean(1))*scale
        rf=z['RF_native_N'];replay_F=-rf[:,gt,1].sum(1);del rf
        qa=dict(max_gap_operator_error_mm=float(np.max(abs(replay_gap-G))),max_core_strain_operator_error=float(np.max(abs(replay_eps-eps))),
                max_grip_operator_error_mm=float(np.max(abs(replay_U-U))),max_force_operator_error_native_N=float(np.max(abs(replay_F-F))),
                allfinite=True,time_strictly_increasing=True,completed_metadata_hash_verified=True)
        assert max(qa['max_gap_operator_error_mm'],qa['max_core_strain_operator_error'],qa['max_grip_operator_error_mm'],qa['max_force_operator_error_native_N'])<1e-9
        IE=energy(z,'ALLIE',T);KE=energy(z,'ALLKE',T);AE=energy(z,'ALLAE',T);VD=energy(z,'ALLVD',T)
        meaningful=np.zeros(len(T),bool) if IE is None else (IE>=CFG['meaningful_internal_energy_fraction']*max(float(IE.max()),1e-30))
        ke=np.full(len(T),np.nan) if IE is None or KE is None else KE/np.maximum(abs(IE),1e-30)
        ae=np.full(len(T),np.nan) if IE is None or AE is None else AE/np.maximum(abs(IE),1e-30)
        vd=np.full(len(T),np.nan) if IE is None or VD is None else VD/np.maximum(abs(IE),1e-30)
        qualified=meaningful&(ke<=CFG['kinetic_internal_max'])
        if AE is not None:qualified &= ae<=CFG['artificial_internal_max']
        events,fm=candidate_events(T,U,F,A,eps);joint=[r for r in events if r['coupled_aperture_candidate']]
        excluded=np.zeros(len(T),bool)
        for r in events:excluded|=(T>=r['time_start_s']-CFG['event_exclusion_padding_time_s'])&(T<=r['time_end_s']+CFG['event_exclusion_padding_time_s'])
        du=np.diff(U);peak=max(float(F.max()),1e-30);slope=np.full(len(du),np.nan)
        driven=du>CFG['driven_increment_min_physical_mm'];slope[driven]=np.diff(F)[driven]/peak/du[driven]
        regular=driven&qualified[:-1]&qualified[1:]&(~excluded[:-1])&(~excluded[1:])
        negative=regular&(slope<-CFG['negative_secant_tolerance_per_physical_mm'])
        total=float(du[driven].sum());qualifiedspan=float(du[regular].sum());negspan=float(du[negative].sum())
        thresholds=[]
        for th in CFG['opening_thresholds_physical_mm']:
            hits=[sustained_first(A[:,s],th) for s in range(A.shape[1])]
            first=None if all(k is None for k in hits) else min(k for k in hits if k is not None)
            thresholds.append(dict(threshold_physical_mm=th,opening_word=ordered_hits(hits),first_sustained_frame_by_slit=hits,
                first_crossing_U_physical_mm_by_slit=[None if k is None else float(U[k]) for k in hits],
                first_crossing_actual_core_strain_by_slit=[None if k is None else float(eps[k]) for k in hits],
                first_frame=first,first_actual_core_strain=None if first is None else float(eps[first]),
                first_U_physical_mm=None if first is None else float(U[first]),
                bracket_by_slit=[None if k is None else dict(previous_frame=max(0,k-1),hit_frame=k,
                     U_lower_physical_mm=float(U[max(0,k-1)]),U_upper_physical_mm=float(U[k]),
                     epsilon_lower=float(eps[max(0,k-1)]),epsilon_upper=float(eps[k])) for k in hits]))
        return_initial=[];nearzero=[];loss=[];lateral=[];idx={int(n):i for i,n in enumerate(labels)}
        for s in range(A.shape[1]):
            k=thresholds[0]['first_sustained_frame_by_slit'][s]
            later=np.arange(len(T))>k if k is not None else np.zeros(len(T),bool)
            return_initial.append(bool(k is not None and sustained_first(np.where(later,CFG['near_initial_aperture_increment_physical_mm']-A[:,s],-1),0.) is not None))
            nearzero.append(bool(k is not None and sustained_first(np.where(later,CFG['near_zero_mouth_gap_physical_mm']-G[:,s],-1),0.) is not None))
            loss.append(float(np.max(np.maximum.accumulate(A[:,s])-A[:,s])))
            ids=g['mouth_registration'][s]['tip_node_labels'];tipindex=[idx[int(n)] for n in ids]
            dx=(X[ml[s],0]+X[mu[s],0]+disp[:,ml[s],0]+disp[:,mu[s],0])/2-(X[tipindex,0]+disp[:,tipindex,0]).mean(1)
            sign=1 if dx[0]>=0 else -1
            lateral.append(bool(sustained_first(-sign*dx,1e-5) is not None))
        firstjoint=joint[0] if joint else None
        r=dict(case_id=cid,family=meta['family'],status='completed_observables',parameters={k:g.get(k) for k in ['W_physical_mm','W_native_mm','g0_physical_mm','g0_native_mm','position_physical_mm','position_slit','group_membership']},
               fields_npz_sha256=meta['fields_npz_sha256'],metadata_sha256=sha(folder/'metadata.json'),input_sha256=meta['input_sha256'],
               processor_sha256=sha(__file__),detector_config_sha256=cfgsha,frames=len(T),physical_scale=scale,
               actual_final_U_physical_mm=float(U[-1]),actual_final_core_strain=float(eps[-1]),native_peak_compressive_force_N=float(F.max()),
               opening_thresholds=thresholds,opening_word_0p10=thresholds[0]['opening_word'],opening_word_0p25=thresholds[1]['opening_word'],opening_word_0p50=thresholds[2]['opening_word'],
               first_opening_actual_core_strain=thresholds[0]['first_actual_core_strain'],
               force_drop_candidates=events,coupled_aperture_candidates=joint,force_drop_candidate_count=len(events),coupled_aperture_candidate_count=len(joint),
               candidate_response_word=word([e['response_participants'] for e in joint]),
               first_candidate_actual_core_strain=None if firstjoint is None else firstjoint['epsilon_core_start'],
               max_candidate_force_drop_fraction_of_path_peak=max([e['force_drop_fraction_of_path_peak'] for e in joint],default=None),
               regular_negative_driven_span_fraction=negspan/total if total>0 else None,
               energy_qualified_driven_span_fraction=qualifiedspan/total if total>0 else None,
               regular_negative_fraction_within_qualified_domain=negspan/qualifiedspan if qualifiedspan>0 else None,
               minimum_energy_qualified_regular_force_secant_per_physical_mm=float(np.min(slope[regular])) if np.any(regular) else None,
               energy_meaningful_frame_count=int(meaningful.sum()),kinetic_internal_meaningful_max=float(np.nanmax(ke[meaningful])) if meaningful.any() else None,
               artificial_energy_output_available=AE is not None,viscous_internal_final=None if VD is None else float(vd[-1]),
               near_initial_aperture_return_by_slit=return_initial,near_zero_mouth_gap_after_visible_by_slit=nearzero,
               maximum_aperture_reduction_physical_mm_by_slit=loss,lateral_mouth_tip_horizontal_reference_crossing_by_slit=lateral,
               classical_arclength_snapback='not_tested',static_fold_or_bifurcation_certificate=False,
               contact_reclosure_proof='not_available_without_contact-field audit; near-zero mouth gap is only a geometric observation',
               force_units='Native plane-stress solver N atsourceunitout-of-plane section; N3retainsS43stiffness. Cross-familyabsolutephysicalNrequiresregistered material/depthconversion.',
               backend=meta['backend_registration'],QA=qa)
        dump(out/'metrics.json',r);dump(out/'candidate_events.json',dict(operator=CFG,candidates=events))
        with (out/'response.csv').open('w',newline='',encoding='utf-8-sig') as f:
            names=['frame','time_s','U_grip_physical_mm','epsilon_core_actual','F_native_N','F_detector_median_native_N','KE_IE','AE_IE','VD_IE','energy_qualified','candidate_excluded']+[f'S{s+1}_aperture_increment_mm' for s in range(A.shape[1])]
            wr=csv.writer(f);wr.writerow(names)
            for k in range(len(T)):wr.writerow([k,T[k],U[k],eps[k],F[k],fm[k],ke[k],ae[k],vd[k],int(qualified[k]),int(excluded[k])]+list(A[k]))
        if plots:plot_case(out,r,T,U,F,fm,A,eps,ke,qualified,X,disp,z['connectivity_index'],scale)
    return r

def exterior_edges(conn):
    c=Counter()
    for row in conn:
        ns=[int(n) for n in row if n>=0]
        for a,b in zip(ns,ns[1:]+ns[:1]):c[tuple(sorted((a,b)))]+=1
    return np.array([e for e,n in c.items() if n==1],int)

def latest_launched_attempts():
    p=ROOT/'FEM_Backend/ATTEMPT_AUDIT.json';latest={}
    if not p.exists():return latest
    for a in read(p).get('attempts',[]):
        log=Path(a['log'])
        # Prepared folders without actual launcher output are not failures.
        if not log.exists() or log.stat().st_size==0:continue
        stamp=log.stat().st_mtime;cid=a['case_id']
        if cid not in latest or stamp>latest[cid]['launcher_log_modified_epoch']:
            latest[cid]=dict(a,launcher_log_modified_epoch=stamp,launcher_log_bytes=log.stat().st_size)
    return latest

def categorical_code(v):
    if v=='none':return 0
    # Stable category color underincrementalupdates; exactwordremainsincell.
    return 1+int(hashlib.sha256(v.encode()).hexdigest()[:8],16)%20

def plot_case(out,r,T,U,F,fm,A,eps,ke,qualified,X,disp,conn,scale,energy_ratios=None,meaningful=None):
    # Both deformation/force paths and time histories are retained: a hold is
    # visible in time rather than being collapsed onto a vertical F/U segment.
    fig=plt.figure(figsize=(12.,6.2),layout='constrained');gs=fig.add_gridspec(2,6)
    ax=[fig.add_subplot(gs[0,:3]),fig.add_subplot(gs[0,3:]),
        fig.add_subplot(gs[1,:2]),fig.add_subplot(gs[1,2:4]),fig.add_subplot(gs[1,4:])]
    peak=max(float(F.max()),1e-30);phase_colors={'increasing_grip':'#b34b32','fixed_grip_hold':'#825c9c','mixed_load_to_hold':'#9a7a1e'}
    ax[0].plot(U,F/peak,color='#aab0b4',lw=.75,label='Raw reaction');ax[0].plot(U,fm/peak,color='#214e72',lw=1,label='3-frame median detector')
    ax[2].plot(T,F/peak,color='#aab0b4',lw=.75,label='Raw reaction');ax[2].plot(T,fm/peak,color='#214e72',lw=1,label='Detector median')
    for n,e in enumerate(r['coupled_aperture_candidates'],1):
        p,j=e['peak_frame'],e['landing_window_minimum_frame'];color=phase_colors.get(e.get('protocol_phase'),'#b34b32')
        ax[0].plot(U[[p,j]],fm[[p,j]]/peak,'o-',color=color,ms=3,lw=.8)
        ax[2].plot(T[[p,j]],fm[[p,j]]/peak,'o-',color=color,ms=3,lw=.8)
        ax[2].annotate('C'+str(n),(T[p],fm[p]/peak),xytext=(0,4),textcoords='offset points',fontsize=6,ha='center',color=color)
        for s in range(A.shape[1]):ax[3].plot(T[[p,j]],A[[p,j],s],'o',color=color,ms=2)
    ax[0].set(xlabel='Grip compression (physical mm)',ylabel='F / own path peak',title='(a) Force–displacement path');ax[0].legend(fontsize=7)
    for s in range(A.shape[1]):
        ax[1].plot(100*eps,A[:,s],lw=1,label='S'+str(s+1));ax[3].plot(T,A[:,s],lw=1,label='S'+str(s+1))
    for a in [ax[1],ax[3]]:
        for th,style in zip(CFG['opening_thresholds_physical_mm'],[':', '--', '-.']):a.axhline(th,c='#888888',lw=.55,ls=style)
    ax[1].set(xlabel='Actual core-gauge compression (%)',ylabel='Euclidean mouth increment (mm)',title='(b) Opening–core-strain path');ax[1].legend(fontsize=8)
    ax[2].set(xlabel='Time (s)',ylabel='F / own path peak',title='(c) Whole protocol force')
    ax[3].set(xlabel='Time (s)',ylabel='Mouth increment (mm)',title='(d) Whole protocol opening');ax[3].legend(fontsize=7)
    energy_ratios=energy_ratios or {'KE_IE':ke};meaningful=np.isfinite(ke) if meaningful is None else meaningful
    for name,color in [('KE_IE','#bb563e'),('AE_IE','#825c9c'),('VD_IE','#6c8b54')]:
        v=energy_ratios.get(name)
        if v is not None and np.any(np.isfinite(v)):
            ax[4].plot(T,np.where(meaningful,v,np.nan),lw=.85,color=color,label=name.replace('_','/'))
    ax[4].axhline(.05,c='#888888',ls=':',lw=.7);ax[4].set(xlabel='Time (s)',ylabel='Energy / ALLIE',title='(e) Energy diagnostics',yscale='symlog');ax[4].set_yscale('symlog',linthresh=.01);ax[4].legend(fontsize=6)
    fixed=np.diff(U)<=CFG['driven_increment_min_physical_mm']
    starts=np.flatnonzero(fixed&np.r_[True,~fixed[:-1]]);ends=np.flatnonzero(fixed&np.r_[~fixed[1:],True])+1
    for a in ax[2:]:
        for i,j in zip(starts,ends):a.axvspan(T[i],T[j],color='#dddddd',alpha=.45,zorder=-5)
        a.set_xlim(float(T[0]),float(T[-1]))
    for a in ax:
        a.tick_params(labelsize=8);a.title.set_fontsize(9);a.xaxis.label.set_size(8);a.yaxis.label.set_size(8)
    fig.suptitle(r['case_id']+' | threshold opening '+r['opening_word_0p10']+' | '+str(len(r['coupled_aperture_candidates']))+' coupled candidates',fontsize=10)
    fig.supxlabel('C1, C2, … identify saved coupled-candidate windows; red: loading, purple: hold, ochre: mixed. Grey time bands: fixed grip.\nEnergy ratios retain peaks where ALLIE ≥ 1% of its path maximum; no static instability certificate.',fontsize=8)
    for ext in ['png','pdf','svg']:fig.savefig(out/('Continuum_Response.'+ext),dpi=200)
    plt.close(fig)
    hits=[t['first_frame'] for t in r['opening_thresholds'] if t['first_frame'] is not None]
    ix={0,len(T)-1,int(np.argmax(F))}
    if hits:ix.update([max(0,min(hits)-1),min(hits)])
    for e in r['coupled_aperture_candidates']:ix.update([e['peak_frame'],e['landing_window_minimum_frame']])
    for th in r['opening_thresholds']:
        for k in th['first_sustained_frame_by_slit']:
            if k is not None:ix.update([max(0,k-1),k])
    ix=sorted(ix);edges=exterior_edges(conn)
    frame_labels={k:[] for k in ix};frame_labels[0].append('initial');frame_labels[len(T)-1].append('final');frame_labels[int(np.argmax(F))].append('force peak')
    for n,e in enumerate(r['coupled_aperture_candidates'],1):
        frame_labels[e['peak_frame']].append('C'+str(n)+' pre');frame_labels[e['landing_window_minimum_frame']].append('C'+str(n)+' post')
    for th in r['opening_thresholds']:
        for s,k in enumerate(th['first_sustained_frame_by_slit'],1):
            if k is not None:
                label=f'S{s} {th["threshold_physical_mm"]:.2f}'
                frame_labels[max(0,k-1)].append(label+' before');frame_labels[k].append(label+' hit')
    columns=min(6,len(ix));rows=int(np.ceil(len(ix)/columns))
    fig,axes=plt.subplots(rows,columns,figsize=(max(8.,1.95*columns),5.4*rows),layout='constrained',squeeze=False)
    selected=np.array([(X+disp[k])*scale for k in ix]);lo=selected.min((0,1));hi=selected.max((0,1))
    for ax in axes.ravel()[len(ix):]:ax.set_visible(False)
    for ax,k,xy in zip(axes.ravel(),ix,selected):
        ax.add_collection(LineCollection((X*scale)[edges],colors='#c9c9c9',lw=.45));ax.add_collection(LineCollection(xy[edges],colors='#214e72',lw=.7))
        labels='; '.join(frame_labels[k]);labels=labels.replace('; ','\n')
        ax.set_xlim(lo[0]-2,hi[0]+2);ax.set_ylim(lo[1]-2,hi[1]+2);ax.set_aspect('equal');ax.set_title(f'frame {k} | t={T[k]:.3f} s\nU={U[k]:.3f} mm | εcore={100*eps[k]:.2f}%\n'+labels,fontsize=7);ax.set_xlabel('x (mm)',fontsize=8);ax.tick_params(labelsize=7)
    axes[0,0].set_ylabel('y (printed physical mm)',fontsize=8)
    fig.suptitle(r['case_id']+' | actual saved continuum outlines, 1× displacement',fontsize=10)
    for ext in ['png','pdf','svg']:fig.savefig(out/('Actual_Continuum_Shape_Sequence.'+ext),dpi=200)
    plt.close(fig);dump(out/'SHAPE_STATES.json',dict(case_id=r['case_id'],fields_npz_sha256=r['fields_npz_sha256'],metadata_sha256=r['metadata_sha256'],actual_frame_indices=ix,frame_event_labels=frame_labels,coupled_candidate_protocol_phases=[e.get('protocol_phase') for e in r['coupled_aperture_candidates']],displacement_magnification=1.,reference_and_current_coordinates='Actual native X + saved U, times registered print scale; no ROM skin or invented shape.',selection='Initial, all slit opening threshold brackets (.10/.25/.50), every coupled candidate before/after, peak force and final; chronological deduplication, no event or final-state truncation.'))

def maps(rows):
    words=sorted({r['candidate_response_word'] for r in rows if r['status']=='completed_observables' and r['candidate_response_word']!='none'})
    class_ids={w:f'C{i:02d}' for i,w in enumerate(words,1)}
    lookup=[]
    for w,code in class_ids.items():
        members=[r for r in rows if r.get('candidate_response_word')==w and r['status']=='completed_observables']
        lookup.append(dict(candidate_word_id=code,exact_observed_candidate_word=w,
            coupled_candidate_count=members[0]['coupled_aperture_candidate_count'],
            cases=[dict(case_id=r['case_id'],candidate_protocol_phases=[e.get('protocol_phase') for e in r['coupled_aperture_candidates']],
                phase_counts=r.get('candidate_protocol_phase_counts')) for r in members]))
    dump(HERE/'Data/CANDIDATE_WORD_LOOKUP.json',dict(completed_grid_cells=sum(r['status']=='completed_observables' for r in rows),
        basis='Compact IDs encode the exact full-protocol coupled force/aperture observation word; not a local mode, static fold or slit-trigger assignment.',
        words=lookup))
    with (HERE/'Data/CANDIDATE_WORD_LOOKUP.csv').open('w',newline='',encoding='utf-8-sig') as f:
        wr=csv.DictWriter(f,fieldnames=['candidate_word_id','exact_observed_candidate_word','coupled_candidate_count','case_ids']);wr.writeheader()
        for x in lookup:wr.writerow({**{k:x[k] for k in ['candidate_word_id','exact_observed_candidate_word','coupled_candidate_count']},'case_ids':';'.join(c['case_id'] for c in x['cases'])})
    for family in sorted(set(r['family'] for r in rows)):
        for plane,xname,xs in [('Width_Gap','W_physical_mm',[8.,10.,12.]),('Position_Gap','position_physical_mm',[-10.,0.,10.] if family.startswith('N2') else [-8.,0.,8.])]:
            sel=[r for r in rows if r['family']==family and (r['position_physical_mm']==0 if plane=='Width_Gap' else r['W_physical_mm']==10)]
            ys=[.03,.06,.12,.24];fig,axes=plt.subplots(2,3,figsize=(11.5,7.5),layout='constrained')
            panels=[('Opening at Δg≥0.10 mm','opening_word_0p10',1.),('Full candidate word ID and count','candidate_response_word',1.),('First opening, actual core strain (%)','first_opening_actual_core_strain',100.),('First coupled candidate: pre-event core strain (%)','first_candidate_actual_core_strain',100.),('Largest observed force loss / path peak (%)','max_candidate_force_drop_fraction_of_path_peak',100.),('Energy-filtered negative driven span (%)','regular_negative_driven_span_fraction',100.)]
            for ax,(title,key,mul) in zip(axes.ravel(),panels):
                vals=np.full((4,3),np.nan);labels={}
                for r in sel:
                    i=ys.index(r['g0_physical_mm']);j=xs.index(r[xname]);v=r.get(key)
                    labels[i,j]=str(v) if isinstance(v,str) else ('—' if v is None else f'{v*mul:.2f}')
                    if r['status']!='completed_observables':labels[i,j]={'queued':'Q','running':'R','waiting_resources':'R','extracting':'E','solver_failed':'UF','unresolved_solver_failure':'UF','infrastructure_license_failure':'IL','infrastructure_memory_failure':'IM','infrastructure_runtime_exception':'IE','infrastructure_launcher_failure':'IE','extraction_failed':'EF'}.get(r['status'],r['status'][:8]);continue
                    if key=='candidate_response_word' and v!='none':labels[i,j]=class_ids[v]+'\n'+str(r['coupled_aperture_candidate_count'])+' cand.'
                    vals[i,j]=categorical_code(v) if isinstance(v,str) else (np.nan if v is None else v*mul)
                categorical=key in ['opening_word_0p10','candidate_response_word']
                cmap=ListedColormap(['#fafafa']+list(plt.get_cmap('tab20').colors)) if categorical else plt.get_cmap('viridis').copy()
                cmap.set_bad('#eeeeee')
                # Twelve native vector rectangles avoid imshow resampling and
                # SVG raster-compositing allocations on a commit-limited host.
                image=ax.pcolormesh(np.arange(4)-.5,np.arange(5)-.5,vals,cmap=cmap,shading='flat',vmin=0,
                    vmax=20 if categorical else (100 if key in ['max_candidate_force_drop_fraction_of_path_peak','regular_negative_driven_span_fraction'] else None))
                ax.set_xlim(-.5,2.5);ax.set_ylim(-.5,3.5)
                if not categorical and np.any(np.isfinite(vals)):fig.colorbar(image,ax=ax,shrink=.8,pad=.02)
                for i in range(4):
                    for j in range(3):
                        label=labels.get((i,j),'Q');label=label.replace('→','\n→') if len(label)>8 else label
                        light=np.isfinite(vals[i,j]) and not categorical and vals[i,j]<.45*(100 if key in ['max_candidate_force_drop_fraction_of_path_peak','regular_negative_driven_span_fraction'] else max(float(np.nanmax(vals)),1e-9))
                        ax.text(j,i,label,ha='center',va='center',fontsize=8,color='white' if light else '#172c3a')
                ax.set_xticks(range(3),[f'{v:g}' for v in xs]);ax.set_yticks(range(4),[f'{v:g}' for v in ys]);ax.set_xlabel('Nominal W (physical mm)' if plane=='Width_Gap' else 'Slit translation (physical mm)');ax.set_ylabel('Nominal vertical g₀ (physical mm)');ax.set_title(title,fontsize=9)
            n=sum(r['status']=='completed_observables' for r in sel)
            fig.suptitle(f'{family} {plane.replace("_"," × ")} | {n}/12 completed observed paths',fontsize=12)
            coverage=[r['energy_qualified_driven_span_fraction'] for r in sel if r['status']=='completed_observables' and r.get('energy_qualified_driven_span_fraction') is not None]
            coverage_label='not available' if not coverage else f'{100*min(coverage):.1f}–{100*max(coverage):.1f}%'
            fig.supxlabel('C IDs preserve exact whole-protocol candidate words in CANDIDATE_WORD_LOOKUP.csv; counts are observed windows, not independent static folds.\nNegative span / whole driven span; eligible energy-filtered coverage: '+coverage_label+'. No interpolation or static stability certificate.\nQ queued; R active/resources; IL license; IM memory; IE infrastructure/runtime; UF unresolved solver; EF extraction. — absent observation.',fontsize=7.3)
            for ext in ['png','pdf','svg']:fig.savefig(HERE/'Figures'/f'{family}_{plane}_Continuum_Observed_Maps.{ext}',dpi=220)
            plt.close(fig)
            del fig,axes,ax,image,cmap
            gc.collect()

def run(plots=True):
    for d in ['Cases','Data','Figures']: (HERE/d).mkdir(parents=True,exist_ok=True)
    dump(HERE/'REGISTERED_OBSERVABLE_OPERATOR.json',CFG)
    gm=read(ROOT/'Geometry/GRID_MANIFEST.json');progresspath=ROOT/'FEM_Backend/QUEUE_SAFE_PROGRESS.json'
    queue=read(progresspath).get('jobs',{}) if progresspath.exists() else {};computed={};errors={};attempts=latest_launched_attempts()
    for folder in sorted((ROOT/'FEM_Results').iterdir()):
        if not (folder/'metadata.json').exists() or not (folder/'fields.npz').exists():continue
        try:r=process(folder,plots);computed[r['case_id']]=r
        except Exception as e:errors[folder.name]=str(e)
    rows=[]
    for g in gm['cases']:
        cid=g['case_id'];base={k:g[k] for k in ['case_id','family','W_physical_mm','g0_physical_mm','position_physical_mm']};base['group_membership']=g['group_membership']
        if cid in computed:base.update({k:v for k,v in computed[cid].items() if k not in ['parameters']})
        elif cid in errors:base.update(status='postprocess_validation_failed',validation_error=errors[cid])
        else:
            qr=queue.get(cid,{})
            status=qr.get('status','queued');a=attempts.get(cid)
            fc=qr.get('failure_class') or (None if a is None else a.get('failure_class'))
            if status in ['solver_failed','failed']:
                status=fc or 'unresolved_solver_failure'
            base.update(status=status,queue_record=qr,failure_class=fc,
                        failure_class_source='current_queue_record' if qr.get('failure_class') else ('latest_launched_attempt_audit' if fc else None),latest_launched_attempt=a)
        rows.append(base)
    controls=[r for cid,r in computed.items() if cid not in {g['case_id'] for g in gm['cases']}]
    summary=dict(updated_unix=time.time(),registered_grid_cells=100,status_counts=dict(Counter(r['status'] for r in rows)),
                 completed_grid_observable_count=sum(r['status']=='completed_observables' for r in rows),
                 completed_controls=len(controls),controls=controls,grid_cells=rows,validation_errors=errors,
                 geometry_manifest_sha256=sha(ROOT/'Geometry/GRID_MANIFEST.json'),queue_sha256=sha(progresspath) if progresspath.exists() else None,
                 processor_sha256=sha(__file__),operator=CFG,qualification='Completed metadata/NPZ hashes are authoritative; queue states are placeholders only. Infrastructure/numerical failures remain statuses, never no-event classifications.')
    dump(HERE/'Data/FEM_OBSERVABLES_ALL_100.json',summary)
    with (HERE/'Data/FEM_OBSERVABLES_ALL_100.csv').open('w',newline='',encoding='utf-8-sig') as f:
        names=['case_id','family','W_physical_mm','g0_physical_mm','position_physical_mm','status','opening_word_0p10','candidate_response_word','first_opening_actual_core_strain','first_candidate_actual_core_strain','max_candidate_force_drop_fraction_of_path_peak','regular_negative_driven_span_fraction','energy_qualified_driven_span_fraction']
        wr=csv.DictWriter(f,fieldnames=names);wr.writeheader();wr.writerows({k:r.get(k) for k in names} for r in rows)
    if plots:maps(rows)
    print('GRID',summary['status_counts'],'CONTROLS',len(controls),'VALIDATION_ERRORS',errors,flush=True)
    print('CONTROL_METRICS',json.dumps([(r['case_id'],r['opening_word_0p10'],r['candidate_response_word'],r['first_opening_actual_core_strain'],r['energy_qualified_driven_span_fraction']) for r in controls],ensure_ascii=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--no-plots',action='store_true');a=p.parse_args();run(not a.no_plots)
