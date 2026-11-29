from __future__ import print_function
"""Read-only Abaqus ODB extraction; SENER is current-volume density.
Element elastic energy = sum_ip SENER * IVOL, not SENER * reference area.
"""
import os,sys,json,time,hashlib
import numpy as np
from odbAccess import openOdb
HERE=os.path.dirname(os.path.abspath(__file__))
OLD=os.path.join(os.path.dirname(HERE),'Ideal_Clamp_Core_20261010')
sys.path.insert(0,OLD)
import fem_extract_completed_odb as common
OUT=os.path.join(HERE,'Data');common.OUT=OUT
if not os.path.isdir(OUT):os.makedirs(OUT)

def dump(p,x):common.dump(p,x)
def sha(p):return common.sha(p)
def scalar_blocks(field,inst):
    labels=[];ips=[];data=[]
    for b in field.bulkDataBlocks:
        if b.instance.name!=inst:continue
        labels.extend(b.elementLabels);ips.extend(b.integrationPoints)
        try:d=np.asarray(b.data,dtype=float)
        except Exception:d=np.asarray(b.dataDouble,dtype=float)
        data.extend(d.reshape(-1))
    return np.asarray(labels,dtype=np.int32),np.asarray(ips,dtype=np.int32),np.asarray(data)

def spatial(case):
    job=case['job'];out=os.path.join(OUT,job)
    if not os.path.isdir(out):os.makedirs(out)
    done=os.path.join(out,'spatial_energy.json')
    if os.path.exists(done):print('CACHED',job);return json.load(open(done))
    odbp=case['odb'];sta=open(case['sta']).read()
    if 'COMPLETED SUCCESSFULLY' not in sta.upper() or os.path.exists(os.path.splitext(odbp)[0]+'.lck'):
        return dict(job=job,status='not_complete')
    assert sha(case['input'])==case['input_sha256']
    odb=openOdb(str(odbp),readOnly=True)
    try:
        inst=list(odb.rootAssembly.instances.values())[0];step=odb.steps[str(case.get('step_name',case.get('step')))];fs=list(step.frames)
        els=sorted(list(inst.elements),key=lambda e:e.label);labs=np.asarray([e.label for e in els]);ix=dict((int(v),i) for i,v in enumerate(labs))
        energy=np.empty((len(fs),len(labs)));energy.fill(np.nan);volume=energy.copy();tm=np.array([f.frameValue for f in fs]);missing=[]
        for fi,f in enumerate(fs):
            if 'SENER' not in f.fieldOutputs or 'IVOL' not in f.fieldOutputs:missing.append(fi);continue
            le,pe,se=scalar_blocks(f.fieldOutputs['SENER'],inst.name);lv,pv,vol=scalar_blocks(f.fieldOutputs['IVOL'],inst.name)
            if len(le)==0:missing.append(fi);continue
            if not (np.array_equal(le,lv) and np.array_equal(pe,pv)):
                vm=dict(((int(a),int(b)),v) for a,b,v in zip(lv,pv,vol));vol=np.array([vm[(int(a),int(b))] for a,b in zip(le,pe)])
            ids=np.array([ix[int(a)] for a in le]);energy[fi]=np.bincount(ids,weights=se*vol,minlength=len(labs));volume[fi]=np.bincount(ids,weights=vol,minlength=len(labs))
            if fi%300==0:print('SPATIAL',job,fi,len(fs));sys.stdout.flush()
        histories={}
        for reg in step.historyRegions.values():
            for key,h in reg.historyOutputs.items():
                if key.startswith('ALL') or key=='ETOTAL':histories[key]=np.asarray(h.data)
        allse=np.interp(tm,histories['ALLSE'][:,0],histories['ALLSE'][:,1]);ss=energy.sum(axis=1)
        valid=np.isfinite(ss);den=max(float(np.max(abs(allse))),1e-12)
        X,C=common.input_mesh(case['input']);v0=[]
        for e in els:
            p=np.array([X[n] for n in e.connectivity]);v0.append(.5*abs(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1))))
        arrays=dict(time_s=tm,element_labels=labs,elastic_energy_Nmm=energy,current_volume_mm3=volume,reference_volume_mm3=np.array(v0),ALLSE_frame_Nmm=allse)
        for k,d in histories.items():arrays[k+'_history']=d
        common.savez(os.path.join(out,'spatial_energy.npz'),arrays)
        result=dict(job=job,status='complete',frames=len(fs),elements=len(els),missing_frames=missing,unit_depth_mm=1.,
          integration='Element energy = sum_ip SENER(current-volume density) * IVOL(current integration-point volume). Fixed-reference map = element energy / initial element area / section depth.',
          max_abs_sum_error_Nmm=float(np.max(abs(ss[valid]-allse[valid]))),max_sum_error_over_peak_ALLSE=float(np.max(abs(ss[valid]-allse[valid]))/den),
          input=case['input'],input_sha256=sha(case['input']),odb=odbp,odb_sha256=sha(odbp),extractor_sha256=sha(__file__),
          data_sha256=sha(os.path.join(out,'spatial_energy.npz')),reference_volume_policy='Exact submitted 2D polygon area times 1 mm section depth; current volume from IVOL.')
    finally:odb.close()
    dump(done,result);print('DONE',job,result['max_sum_error_over_peak_ALLSE']);sys.stdout.flush();return result

def new_case(r,old):
    c=dict(old);c.update(r);c['step_name']=r['step'];c['core_node_count']=r['nodes'];c['core_element_count']=r['elements']
    # Expand clamp registrations using submitted nsets, retaining mouth markers.
    import re,copy
    c['ends']=copy.deepcopy(old['ends']);sets={};name=None;generate=False
    for line in open(r['input']):
        line=line.strip()
        if line.startswith('*'):
            name=None
            if line.lower().startswith('*nset'):
                name=re.search(r'nset=([^, ]+)',line,re.I).group(1).upper();sets[name]=[];generate='generate' in line.lower()
        elif name and line:
            ns=[int(v) for v in line.split(',') if v.strip()]
            if generate:ns=list(range(ns[0],ns[1]+1,ns[2]))
            sets[name]+=ns
    for side in ['top','bottom']:c['ends'][side]['node_labels']=sets[c[side+'_clamp_set'].upper()]
    return c

if __name__=='__main__':
    old=json.load(open(os.path.join(OLD,'fem_runs.json')))['jobs'];new=json.load(open(os.path.join(HERE,'NEW_FEM_REGISTRATION.json')))
    wanted=sys.argv[1:];cs=[]
    for c in old:
        if c['job'] in wanted:cs.append(c)
    for r in new:
        if r['job'] in wanted:
            base=next(c for c in old if c['job']=='N2_'+r['family']+'_WIDE_CORE_CC_SLOW2');c=new_case(r,base)
            if r.get('allow_intentional_window_termination'):
                import extract_window_support as window_support
                window_support.OUT=OUT;window_support.REG=os.path.join(HERE,'NEW_FEM_REGISTRATION.json')
                result=window_support.extract(c)
                meta=json.load(open(os.path.join(OUT,r['job'],'metadata.json')))
                assert meta['final_U_native_mm']>=r['minimum_window_U_mm']
                assert not meta['successful_STA_completion']
            else:result=common.extract(c)
            print(result);cs.append(c)
    results=[]
    for c in cs:
        if '--no-spatial' not in wanted:results.append(spatial(c))
    print(json.dumps(results));dump(os.path.join(HERE,'last_energy_extraction.json'),results)
