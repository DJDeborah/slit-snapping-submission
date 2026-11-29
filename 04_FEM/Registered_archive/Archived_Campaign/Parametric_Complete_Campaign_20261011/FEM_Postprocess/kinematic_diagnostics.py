"""Independent raw-V/mouth separation-rate and transient-energy diagnostics.

No force-candidate operator, metrics or solver inputs are modified.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import json,hashlib,time
import numpy as np

H=Path(__file__).resolve().parent;ROOT=H.parent
CONTRACT=dict(version='raw_mouth_velocity_diagnostics_v1',
    separation_rate='ahat_dot=Rhat dot(Vupper−Vlower)*physical_scale; R=(Xupper+Uupper)−(Xlower+Ulower)',
    positive_grip_rate='−(mean(Vtop_y)−mean(Vbottom_y))*physical_scale',
    driven_grip_rate_fraction_of_path_max=.01,meaningful_internal_energy_fraction_of_path_max=.01,
    kinetic_internal_transient_threshold=.05,coincidence='Peak rate frame lieswithin a contiguous meaningfuldriven KE/IE>5% savedframe window.',
    interpretation='Kinematic and source-frame energy observations only; no new static snap, tangent or bifurcation conclusion; existing force-candidatev1 is unchanged.')

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def clean(x):
    if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    if isinstance(x,np.ndarray):return clean(x.tolist())
    if isinstance(x,np.generic):return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    return x
def dump(p,x):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(clean(x),indent=2,allow_nan=False),encoding='utf-8')
def energy(z,key,T):
    k='energy_'+key
    if k not in z.files:return None
    t,v=z[k+'_time_s'],z[k];keep=np.r_[True,np.diff(t)>0]
    return np.interp(T,t[keep],v[keep])
def contiguous(mask):
    ix=np.flatnonzero(mask)
    return [] if not len(ix) else np.split(ix,np.flatnonzero(np.diff(ix)>1)+1)

def process(folder):
    meta=read(folder/'metadata.json');p=folder/'fields.npz';out=H/'Cases'/meta['case_id']/'kinematic_diagnostics.json'
    assert meta.get('status')=='completed_and_extracted'
    current=sha(p)
    if current!=meta['fields_npz_sha256']:return dict(case_id=meta['case_id'],status='extraction_update_in_progress')
    if out.exists():
        old=read(out)
        if old.get('fields_npz_sha256')==current and old.get('metadata_sha256')==sha(folder/'metadata.json') and old.get('diagnostic_script_sha256')==sha(__file__):return old
    with np.load(p) as z:
        T=z['time_s'];Ugrip=z['U_grip_physical_mm'];scale=float(meta['physical_scale']);X=z['xy_native_mm'];u=z['U_native_mm'];v=z['V_native_mm_s'];ml=z['mouth_lower_index'];mu=z['mouth_upper_index'];gt=z['grip_top_index'];gb=z['grip_bottom_index'];eps=z['epsilon_core_actual']
        R=X[mu]+u[:,mu]-X[ml]-u[:,ml];nr=np.linalg.norm(R,axis=2);unit=R/np.maximum(nr[:,:,None],1e-30)
        adot=(unit*(v[:,mu]-v[:,ml])).sum(2)*scale
        vgrip=-(v[:,gt,1].mean(1)-v[:,gb,1].mean(1))*scale
        IE=energy(z,'ALLIE',T);KE=energy(z,'ALLKE',T)
        if IE is None or KE is None:
            r=dict(case_id=meta['case_id'],status='required_energy_output_missing',fields_npz_sha256=current,metadata_sha256=sha(folder/'metadata.json'),diagnostic_script_sha256=sha(__file__))
            dump(out,r);return r
        maxv=max(float(vgrip.max()),0.)
        meaningful=IE>=CONTRACT['meaningful_internal_energy_fraction_of_path_max']*max(float(IE.max()),1e-30)
        window=meaningful&(vgrip>=CONTRACT['driven_grip_rate_fraction_of_path_max']*maxv)&(vgrip>1e-12)
        kie=KE/np.maximum(abs(IE),1e-30);high=window&(kie>CONTRACT['kinetic_internal_transient_threshold'])
        windows=[]
        for k,ix in enumerate(contiguous(high)):
            i,j=int(ix[0]),int(ix[-1]);windows.append(dict(window_id=k,start_frame=i,end_frame=j,start_time_s=float(T[i]),end_time_s=float(T[j]),
                start_U_physical_mm=float(Ugrip[i]),end_U_physical_mm=float(Ugrip[j]),maximum_KE_IE=float(kie[ix].max()),
                maximum_abs_mouth_separation_rate_physical_mm_s_by_slit=abs(adot[ix]).max(0)))
        ratio=np.full_like(adot,np.nan);ratio[window]=abs(adot[window])/vgrip[window,None]
        slits=[]
        for s in range(adot.shape[1]):
            if not np.any(window):slits.append(dict(slit=s+1,status='no_meaningful_driven_velocity_window'));continue
            ir=int(np.nanargmax(ratio[:,s]));iv=int(np.argmax(np.where(window,abs(adot[:,s]),-np.inf)))
            slits.append(dict(slit=s+1,maximum_abs_separation_rate_over_grip_rate=float(ratio[ir,s]),rate_ratio_peak_frame=ir,
                rate_ratio_peak_time_s=float(T[ir]),rate_ratio_peak_U_physical_mm=float(Ugrip[ir]),rate_ratio_peak_core_strain=float(eps[ir]),
                peak_ratio_KE_IE=float(kie[ir]),ratio_peak_in_high_KE_window=bool(high[ir]),
                maximum_abs_separation_rate_physical_mm_s=float(abs(adot[iv,s])),separation_rate_peak_frame=iv,
                separation_rate_peak_time_s=float(T[iv]),separation_rate_peak_U_physical_mm=float(Ugrip[iv]),
                separation_rate_peak_KE_IE=float(kie[iv]),separation_rate_peak_in_high_KE_window=bool(high[iv]),
                coincident_energy_window_ids=[w['window_id'] for w in windows if w['start_frame']<=iv<=w['end_frame']]))
        r=dict(case_id=meta['case_id'],family=meta['family'],status='completed_kinematic_diagnostics' if maxv>1e-12 else 'zero_or_unavailable_saved_velocity',
               fields_npz_sha256=current,metadata_sha256=sha(folder/'metadata.json'),diagnostic_script_sha256=sha(__file__),operator=CONTRACT,
               frames=len(T),meaningful_driven_frames=int(window.sum()),maximum_positive_grip_rate_physical_mm_s=maxv,
               source_frame_energy_qualification='ArchivedExplicit source-frame KE retained; installedrelativevelocity rates are rigid-translation invariant. Differentdriver/inertialframeis not an identical-backend certificate.' if 'ARCHIVED_EXPLICIT' in meta['case_id'] else 'Actual submittedbackend energy andsavedvelocities.',
               slits=slits,high_KE_transient_windows=windows,high_KE_meaningful_driven_frame_fraction=float(high.sum()/window.sum()) if window.any() else None,
               force_candidate_v1_unchanged=True,static_instability_claim=False)
        dump(out,r)
        # Small CSV contains only thederived mouth/grip/energy signals, notfullnodalfields.
        names=['frame','time_s','U_grip_physical_mm','grip_rate_physical_mm_s','KE_IE','meaningful_driven','high_KE']+[f'S{s+1}_separation_rate_physical_mm_s' for s in range(adot.shape[1])]+[f'S{s+1}_abs_rate_ratio' for s in range(adot.shape[1])]
        arr=np.column_stack([np.arange(len(T)),T,Ugrip,vgrip,kie,window.astype(int),high.astype(int),adot,ratio])
        np.savetxt(out.with_name('kinematic_signals.csv'),arr,delimiter=',',header=','.join(names),comments='')
    return r

def run():
    results=[];errors={}
    for folder in sorted((ROOT/'FEM_Results').iterdir()):
        if not (folder/'metadata.json').exists() or not (folder/'fields.npz').exists():continue
        try:results.append(process(folder))
        except Exception as e:errors[folder.name]=str(e)
    dump(H/'Data/FEM_KINEMATIC_DIAGNOSTICS.json',dict(updated_unix=time.time(),operator=CONTRACT,cases=results,diagnostic_errors=errors,
        qualification='Independentraw-motion/energy diagnostics; no change to forcecandidatev1. No forcecandidate doesnot imply no motion or no instability.'))
    print('KINEMATIC',len(results),'cases; errors',json.dumps(errors),flush=True)
    print(json.dumps([(r['case_id'],[s.get('maximum_abs_separation_rate_over_grip_rate') for s in r.get('slits',[])]) for r in results],ensure_ascii=True),flush=True)

if __name__=='__main__':run()
