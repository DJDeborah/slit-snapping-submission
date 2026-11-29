from __future__ import print_function
"""Abaqus Python 2/3: read completed registered core-only jobs, never running ODBs.

abaqus python fem_extract_completed_odb.py [--job JOB ...]
Writes fem_results/JOB/{frames.csv,fields.npz,energy_history.json,metadata.json}.
All fields are original stored solver data. No force/threshold fitting.
"""
import os, sys, json, hashlib, zipfile, csv, time
from io import BytesIO
import numpy as np
from odbAccess import openOdb

HERE=os.path.dirname(os.path.abspath(__file__))
REG=os.path.join(HERE,'fem_runs.json')
OUT=os.path.join(HERE,'fem_results')

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while True:
            b=f.read(1048576)
            if not b:break
            h.update(b)
    return h.hexdigest()

def nan_array(shape):
    a=np.empty(shape,dtype=float);a.fill(np.nan);return a

def clean(x):
    if isinstance(x,dict):return dict((k,clean(v)) for k,v in x.items())
    if isinstance(x,(list,tuple,np.ndarray)):return [clean(v) for v in x]
    if isinstance(x,np.generic):return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    return x

def dump(p,x):
    with open(p+'.pending','w') as f:json.dump(clean(x),f,indent=2)
    if os.path.exists(p):os.remove(p)
    os.rename(p+'.pending',p)

def savez(p,arrays):
    z=zipfile.ZipFile(p+'.pending','w',zipfile.ZIP_DEFLATED,allowZip64=True)
    try:
        for k in sorted(arrays):
            b=BytesIO();np.save(b,arrays[k]);z.writestr(k+'.npy',b.getvalue())
    finally:z.close()
    if os.path.exists(p):os.remove(p)
    os.rename(p+'.pending',p)

def input_mesh(p):
    X={};C={};mode=None;etype=None
    for raw in open(p,'r'):
        line=raw.strip()
        if not line or line.startswith('**'):continue
        if line.startswith('*'):
            lo=line.lower();mode=None
            if lo.startswith('*node') and not lo.startswith('*node output'):mode='node'
            if lo.startswith('*element,'):
                mode='element';etype=[s.split('=',1)[1].strip().upper() for s in lo.split(',') if s.strip().startswith('type=')][0]
            continue
        if mode=='node':
            z=[s.strip() for s in line.split(',') if s.strip()];X[int(z[0])]=[float(z[1]),float(z[2])]
        if mode=='element':
            z=[s.strip() for s in line.split(',') if s.strip()];C[int(z[0])]=(etype,[int(s) for s in z[1:]])
    return X,C

def set_labels(assembly,instance,name):
    if name in assembly.nodeSets:
        region=assembly.nodeSets[name]
        return sorted(int(n.label) for block in region.nodes for n in block)
    if name in instance.nodeSets:return sorted(int(n.label) for n in instance.nodeSets[name].nodes)
    raise ValueError('Missing registered node set '+name)

def nodal(field,instance,index,count):
    dest=np.empty((count,2),dtype=np.float64);dest.fill(np.nan)
    try:
        for b in field.bulkDataBlocks:
            if b.instance.name!=instance.name:continue
            ids=[index[int(label)] for label in b.nodeLabels]
            try:matrix=np.asarray(b.data,dtype=float)
            except Exception:matrix=np.asarray(b.dataDouble,dtype=float)
            dest[np.asarray(ids,dtype=np.int32)]=matrix[:,:2]
        if np.isfinite(dest).all():return dest,'bulkDataBlocks'
    except Exception:pass
    dest.fill(np.nan)
    for v in field.getSubset(region=instance).values:
        try:matrix=v.data
        except Exception:matrix=v.dataDouble
        dest[index[int(v.nodeLabel)]]=matrix[:2]
    return dest,'FieldValue fallback'

def section_kinematics(X,U):
    A=X-X.mean(axis=0);Y=X[None]+U;B=Y-Y.mean(axis=1)[:,None]
    cross=np.einsum('nc,tnc->t',A,B)
    sin=np.einsum('n,tn->t',A[:,0],B[:,:,1])-np.einsum('n,tn->t',A[:,1],B[:,:,0])
    theta=np.arctan2(sin,cross)
    nonuniform=np.max(np.sqrt(np.sum((U-U.mean(axis=1)[:,None])**2,axis=2)),axis=1)
    return theta,nonuniform,U.mean(axis=1)

def extract(case):
    started=time.time();job=case['job'];odbp=str(case['odb']);inpp=str(case['input']);stap=str(case['sta'])
    if not os.path.exists(stap):return dict(job=job,status='not_started_or_no_sta')
    sta_text=open(stap,'r').read()
    successful = 'COMPLETED SUCCESSFULLY' in sta_text.upper()
    window = bool(case.get('allow_intentional_window_termination'))
    if not successful and not window:return dict(job=job,status='not_successfully_completed')
    if os.path.exists(os.path.splitext(odbp)[0]+'.lck'):return dict(job=job,status='ODB_locked_skip')
    if not os.path.exists(odbp):return dict(job=job,status='completed_but_ODB_missing')
    ih=sha(inpp)
    if ih!=case['input_sha256']:raise ValueError('Input hash differs from frozen registration: '+job)
    digest=sha(odbp);dest=os.path.join(OUT,job)
    if not os.path.isdir(dest):os.makedirs(dest)
    meta_file=os.path.join(dest,'metadata.json')
    if os.path.exists(meta_file):
        old=json.load(open(meta_file,'r'))
        if old.get('done') and old.get('ODB_sha256')==digest and old.get('input_sha256')==ih and old.get('fields_npz_sha256')==sha(os.path.join(dest,'fields.npz')):
            print('ALREADY_DONE',job);sys.stdout.flush();return dict(job=job,status='already_extracted',metadata=meta_file)
    IX,IC=input_mesh(inpp);odb=openOdb(odbp,readOnly=True)
    try:
        instances=list(odb.rootAssembly.instances.values())
        if len(instances)!=1:raise ValueError('Expected exactly one registered continuum instance')
        inst=instances[0];nodes=sorted(list(inst.nodes),key=lambda n:n.label);labels=[int(n.label) for n in nodes];index=dict((n,i) for i,n in enumerate(labels))
        Xodb=np.asarray([n.coordinates[:2] for n in nodes]);X=np.asarray([IX[n] for n in labels]);coorderr=float(np.max(abs(X-Xodb)))
        if coorderr>2e-5:raise ValueError('ODB vs submitted-input reference coordinates differ '+str(coorderr))
        elems=sorted(list(inst.elements),key=lambda e:e.label);conn=np.empty((len(elems),4),dtype=np.int32);conn.fill(-1)
        for i,e in enumerate(elems):
            if list(e.connectivity)!=IC[int(e.label)][1] or e.type!=IC[int(e.label)][0]:raise ValueError('Element registration mismatch')
            conn[i,:len(e.connectivity)]=[index[int(n)] for n in e.connectivity]
        if len(nodes)!=case['core_node_count'] or len(elems)!=case['core_element_count']:raise ValueError('Core mesh counts mismatch')
        step=odb.steps[str(case['step_name'])];frames=list(step.frames);nf=len(frames);tm=np.asarray([f.frameValue for f in frames])
        if window:
            if tm[-1] < case['minimum_window_time_s']:raise ValueError('Control window too short')
        elif abs(tm[-1]-case['duration_s'])>1e-5:raise ValueError('Completed history ends before registered duration')
        grips={};setmeta={}
        for side in ['bottom','top']:
            name=str(case[side+'_clamp_set']);ids=set_labels(odb.rootAssembly,inst,name)
            if ids!=sorted(case['ends'][side]['node_labels']):raise ValueError('Full cut clamp node labels differ from registration')
            grips[side]=np.asarray([index[n] for n in ids],dtype=np.int32);setmeta[side]=dict(name=name,node_labels=ids)
        mouths=[]
        for site in range(1,int(case['ns'])+1):
            prefix='SLIT_'+str(site) if case['family']=='N3' else 'S'+str(site)
            lower=set_labels(odb.rootAssembly,inst,prefix+'_MOUTH_LOWER');upper=set_labels(odb.rootAssembly,inst,prefix+'_MOUTH_UPPER')
            if len(lower)!=1 or len(upper)!=1:raise ValueError('Mouth set must have exactly one registered marker')
            for name,ids in [(prefix+'_MOUTH_LOWER',lower),(prefix+'_MOUTH_UPPER',upper)]:
                if ids!=sorted(case['mouth_sets'][name]):raise ValueError('Mouth label mismatch '+name)
            mouths.append(dict(site=site,lower=lower[0],upper=upper[0],lower_index=index[lower[0]],upper_index=index[upper[0]]))
        U=np.empty((nf,len(nodes),2));U.fill(np.nan);RF={side:np.empty((nf,len(ids),2)) for side,ids in grips.items()}
        methods=set();allfields=sorted(set(k for f in frames for k in f.fieldOutputs.keys()));fieldpresence=dict((k,sum(k in f.fieldOutputs for f in frames)) for k in allfields)
        for fi,f in enumerate(frames):
            if 'U' not in f.fieldOutputs or 'RF' not in f.fieldOutputs:raise ValueError('Required original U or RF field absent')
            u,m=nodal(f.fieldOutputs['U'],inst,index,len(nodes));methods.add(m);U[fi]=u
            rf,m=nodal(f.fieldOutputs['RF'],inst,index,len(nodes));methods.add(m)
            for side,ids in grips.items():RF[side][fi]=rf[ids]
            if fi%200==0:print('EXTRACT',job,fi,'/',nf);sys.stdout.flush()
        if not np.isfinite(U).all() or any(not np.isfinite(v).all() for v in RF.values()):raise ValueError('Missing registered U/RF values')
        arr=dict(time_s=tm,frame_index=np.arange(nf,dtype=np.int32),node_labels=np.asarray(labels,dtype=np.int32),X0_native_mm=X,
            X0_ODB_native_mm=Xodb,element_labels=np.asarray([e.label for e in elems],dtype=np.int32),
            connectivity_node_index=conn,element_types=np.asarray([e.type for e in elems]),U_native_mm=U)
        rows=[dict(frame_index=i,time_s=float(tm[i])) for i in range(nf)];clampQA={}
        for side,ids in grips.items():
            theta,err,mean=section_kinematics(X[ids],U[:,ids]);forces=RF[side].sum(axis=1)
            origin=np.asarray(case['ends'][side]['origin_mm']);r=X[ids][None]+U[:,ids]-(origin[None]+mean)[:,None]
            moment=np.sum(r[:,:,0]*RF[side][:,:,1]-r[:,:,1]*RF[side][:,:,0],axis=1)
            arr[side+'_clamp_node_indices']=ids;arr[side+'_RF_native_N']=RF[side];arr[side+'_wrench_native_N_Nmm']=np.c_[forces,moment]
            arr[side+'_theta_rad']=theta;arr[side+'_clamp_U_nonuniformity_native_mm']=err;arr[side+'_clamp_U_mean_native_mm']=mean
            clampQA[side]=dict(max_abs_section_theta_rad=float(np.max(abs(theta))),max_U_nonuniformity_native_mm=float(err.max()),
                max_abs_U1_native_mm=float(np.max(abs(U[:,ids,0]))),max_abs_U2_native_mm=float(np.max(abs(U[:,ids,1]))),
                moment_origin='Current registered core-interface origin translated by mean cut-node displacement.',count=len(ids))
            for i,row in enumerate(rows):
                row[side+'_Fx_native_N']=float(forces[i,0]);row[side+'_Fy_native_N']=float(forces[i,1]);row[side+'_M_native_Nmm']=float(moment[i])
                row[side+'_theta_rad']=float(theta[i]);row[side+'_U_nonuniformity_native_mm']=float(err[i]);row[side+'_U1_mean_native_mm']=float(mean[i,0]);row[side+'_U2_mean_native_mm']=float(mean[i,1])
        compression=-(arr['top_clamp_U_mean_native_mm'][:,1]-arr['bottom_clamp_U_mean_native_mm'][:,1]);scale=float(case['length_scale'])
        force=-arr['top_wrench_native_N_Nmm'][:,1]
        arr['U_native_mm_imposed']=compression;arr['U_physical_mm']=scale*compression;arr['F_compressive_native_N']=force
        arr['epsilon_core']=compression/float(case['gauge_native_mm'])
        gap=[]
        for mouth in mouths:
            site=mouth['site'];li=mouth['lower_index'];ui=mouth['upper_index'];vec0=X[ui]-X[li];vec=X[ui][None]+U[:,ui]-X[li][None]-U[:,li]
            pair=np.sqrt(np.sum(vec*vec,axis=1));g0=float(np.linalg.norm(vec0));ngap=vec.dot(vec0/g0)
            arr['S'+str(site)+'_mouth_vector_native_mm']=vec;arr['S'+str(site)+'_pair_gap_native_mm']=pair;arr['S'+str(site)+'_pair_increment_native_mm']=pair-g0
            arr['S'+str(site)+'_initial_normal_gap_native_mm']=ngap;arr['S'+str(site)+'_mouth_pair_angle_rad']=np.arctan2(vec[:,1],vec[:,0]);gap.append(pair-g0)
            mouth['initial_pair_gap_native_mm']=g0;mouth['initial_pair_vector_native_mm']=vec0.tolist()
            for i,row in enumerate(rows):
                row['S'+str(site)+'_pair_gap_native_mm']=float(pair[i]);row['S'+str(site)+'_pair_increment_physical_mm']=float(scale*(pair[i]-g0))
                row['S'+str(site)+'_initial_normal_gap_native_mm']=float(ngap[i]);row['S'+str(site)+'_mouth_pair_angle_rad']=float(np.arctan2(vec[i,1],vec[i,0]))
        histories={};energy={};history_provenance={}
        for region_name,region in step.historyRegions.items():
            for key,h in region.historyOutputs.items():
                if key.startswith('ALL') or key=='ETOTAL':
                    data=np.asarray(h.data,dtype=float);histories.setdefault(region_name,{})[key]=dict(description=h.description,data=data.tolist())
                    if key in energy:
                        if energy[key].shape!=data.shape or np.max(abs(energy[key]-data))>1e-12:raise ValueError('Ambiguous distinct global energy histories '+key)
                    energy[key]=data;history_provenance[key]=region_name
        for key,data in energy.items():
            arr['energy_'+key+'_frame']=np.interp(tm,data[:,0],data[:,1])
        # Ratios are undefined at zero IE, and remain NaN rather than zero.
        ie=arr.get('energy_ALLIE_frame',nan_array(nf));ke=arr.get('energy_ALLKE_frame',nan_array(nf));ratio=nan_array(nf)
        meaningful=np.abs(ie)>max(1e-12,1e-4*np.nanmax(np.abs(ie)));ratio[meaningful]=np.abs(ke[meaningful]/ie[meaningful]);arr['KE_IE_meaningful_frame']=ratio
        for i,row in enumerate(rows):
            row['U_native_mm']=float(compression[i]);row['U_physical_mm']=float(scale*compression[i]);row['epsilon_core']=float(arr['epsilon_core'][i]);row['F_compressive_native_N']=float(force[i])
            row['KE_IE_meaningful']=float(ratio[i])
            for key in sorted(energy):row[key]=float(arr['energy_'+key+'_frame'][i])
        candidates=[]
        for site,g in enumerate(gap,1):
            jumps=np.abs(np.diff(g));picked=[]
            for k in np.argsort(jumps)[::-1]:
                k=int(k)
                if all(abs(compression[k]-compression[p])>0.15 for p in picked):
                    picked.append(k);candidates.append(dict(kind='largest_stored_mouth_increment',site=site,frame_before=k,frame_after=k+1,
                        pair_increment_change_native_mm=float(g[k+1]-g[k]),U_native_mm=float(compression[k+1])))
                if len(picked)==2:break
        candidates.append(dict(kind='largest_stored_force_change',frame_before=int(np.argmax(abs(np.diff(force)))),frame_after=int(np.argmax(abs(np.diff(force))))+1))
        if np.isfinite(ke).any():candidates.append(dict(kind='largest_field_time_kinetic_energy',frame_before=max(0,int(np.nanargmax(ke))-1),frame_after=int(np.nanargmax(ke))))
        selected={0,nf-1}
        for c in candidates:
            for i in range(max(0,c['frame_before']-1),min(nf,c['frame_after']+2)):selected.add(i)
        if len(selected)>30:selected=set(sorted(selected)[:29]+[nf-1])
        for target in np.linspace(compression.min(),compression.max(),15):
            if len(selected)>=30:break
            selected.add(int(np.argmin(abs(compression-target))))
        selected=sorted(selected)
        arr['snapshot_frame_index']=np.asarray(selected,dtype=np.int32);arr['snapshot_U_native_mm']=U[selected]
        arr['snapshot_compression_native_mm']=compression[selected];arr['snapshot_time_s']=tm[selected]
        csvp=os.path.join(dest,'frames.csv')
        mode='wb' if sys.version_info[0]<3 else 'w'
        with open(csvp,mode) as stream:
            writer=csv.DictWriter(stream,fieldnames=sorted(rows[0]));writer.writeheader();writer.writerows(rows)
        savez(os.path.join(dest,'fields.npz'),arr);dump(os.path.join(dest,'energy_history.json'),histories)
        all_ie=energy.get('ALLIE');all_ke=energy.get('ALLKE');history_ratio=None
        if all_ie is not None and all_ke is not None:
            iev=np.interp(all_ke[:,0],all_ie[:,0],all_ie[:,1]);valid=np.abs(iev)>max(1e-12,1e-4*np.max(abs(iev)))
            history_ratio=float(np.max(np.abs(all_ke[valid,1]/iev[valid]))) if valid.any() else None
        meta=dict(job=job,case_id=case['case_id'],family=case['family'],variant=case.get('variant'),done=True,
            input=inpp,input_sha256=ih,registered_core_input=case.get('core_inp'),registered_core_input_sha256=case.get('native_sha256'),
            ODB=odbp,ODB_sha256=digest,STA=stap,STA_sha256=sha(stap),successful_STA_completion=successful,intentionally_terminated_window=window,completion_scope=case.get('purpose'),instance=inst.name,step=step.name,
            frames=nf,nodes=len(nodes),elements=len(elems),element_types=sorted(set(e.type for e in elems)),
            final_time_s=float(tm[-1]),registered_duration_s=case['duration_s'],final_U_native_mm=float(compression[-1]),
            metadata_Umax_native_mm=case['Umax_native_mm'],length_scale=scale,gauge_native_mm=case['gauge_native_mm'],
            ODB_vs_input_coordinate_max_error_native_mm=coorderr,clamp_sets=setmeta,clamp_QA=clampQA,mouth_registration=mouths,
            field_names=allfields,field_present_frame_counts=fieldpresence,nodal_access_methods=sorted(methods),
            NFORC_available=any(k.startswith('NFORC') for k in allfields),contact_output_names=[k for k in allfields if k.startswith('C')],
            contact_force_warning='No slit contact reaction is synthesized. Mouth-node RF is not treated as contact force.',
            snapshot_selection='At most 30 stored states: endpoints, large stored mouth increments / force changes / KE peak and neighboring frames, then uniform-U coverage. These are event candidates, not snap certificates.',
            event_candidates=candidates,snapshot_frames=selected,energy_history_provenance=history_provenance,
            max_KE_IE_meaningful_frame=float(np.nanmax(ratio)),max_KE_IE_meaningful_full_history=history_ratio,
            ratio_denominator_policy='abs(ALLIE)>max(1e-12,1e-4*max(abs(ALLIE))); undefined values retained as NaN.',
            force_definition='F_compressive_native_N = -sum original RF2 over CORE_TOP. Raw top/bottom Fx,Fy,M are retained separately.',
            wrench_moment_definition='Sum (current node position - current registered end origin) cross original node RF; per original section depth.',
            pair_gap_definition='Euclidean distance of original registered mouth-node pair; initial-normal projection retained separately.',
            arrays=dict((k,list(v.shape)) for k,v in arr.items()),units=dict(length='native mm; physical mm = length_scale * native mm',
                reaction='original native N per submitted section depth, no physical force scaling inferred',energy='original solver energy units N mm',rotation='radian'),
            fields_npz_sha256=sha(os.path.join(dest,'fields.npz')),frames_csv_sha256=sha(csvp),energy_history_sha256=sha(os.path.join(dest,'energy_history.json')),
            extraction_script_sha256=sha(__file__),registration_path=REG,registration_sha256=sha(REG),read_only=True,new_solver_jobs_launched=False,original_input_duration_reached=successful,
            interpretation='Completed driven finite-deformation/contact analysis. Source threshold, mesh/rate convergence and static instability require separate evidence.',seconds=time.time()-started)
    finally:odb.close()
    meta['ODB_hash_unchanged_after_read']=sha(odbp)==digest;meta['input_hash_unchanged_after_read']=sha(inpp)==ih
    if not meta['ODB_hash_unchanged_after_read'] or not meta['input_hash_unchanged_after_read']:raise ValueError('Source changed during extraction')
    dump(meta_file,meta);print('DONE',job,nf);sys.stdout.flush();return dict(job=job,status='extracted',metadata=meta_file)

def main():
    registry=json.load(open(REG,'r'));jobs=registry['jobs'];superseded=set(j.get('supersedes_job') for j in jobs if j.get('supersedes_job'))
    wanted=[]
    for i,a in enumerate(sys.argv):
        if a=='--job':wanted.append(sys.argv[i+1])
    if not os.path.isdir(OUT):os.makedirs(OUT)
    results=[]
    for case in jobs:
        if wanted and case['job'] not in wanted:continue
        if case['job'] in superseded:results.append(dict(job=case['job'],status='superseded_skip'));continue
        try:results.append(extract(case))
        except Exception as error:
            results.append(dict(job=case['job'],status='extraction_failed',error=str(error)));print('FAILED',case['job'],str(error));sys.stdout.flush()
    dump(os.path.join(HERE,'fem_extract_status.json'),dict(registration_sha256=sha(REG),results=results,read_only=True))
    print(json.dumps(results));sys.stdout.flush()
    if any(r['status']=='extraction_failed' for r in results):sys.exit(1)

if __name__=='__main__':main()
