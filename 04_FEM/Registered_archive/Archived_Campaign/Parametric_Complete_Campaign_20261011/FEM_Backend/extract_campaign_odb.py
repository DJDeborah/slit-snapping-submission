from __future__ import print_function
import os,sys,json,hashlib,zipfile,csv
from io import BytesIO
import numpy as np
from odbAccess import openOdb

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while True:
            b=f.read(1048576)
            if not b:break
            h.update(b)
    return h.hexdigest()
def save_npz(p,arr):
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,allowZip64=True) as z:
        for k,v in arr.items():
            b=BytesIO();np.save(b,np.asarray(v));z.writestr(k+'.npy',b.getvalue())
def vector(field,instance,idx,n):
    out=np.zeros((n,2),float)
    if field is None:return out
    try:
        found=False
        for block in field.bulkDataBlocks:
            if block.instance is None or block.instance.name!=instance.name:continue
            if len(block.nodeLabels)==0:continue
            bi=np.asarray([idx[int(label)] for label in block.nodeLabels],int)
            try:a=np.asarray(block.data,float)
            except Exception:a=np.asarray(block.dataDouble,float)
            out[bi]=a[:,:2]
            found=True
        if not found:raise ValueError('No nodal bulk block for instance')
        return out
    except Exception:out.fill(0.0)
    count=0
    for v in field.getSubset(region=instance).values:
        try:a=v.data
        except Exception:a=v.dataDouble
        out[idx[int(v.nodeLabel)]]=a[:2]
        count+=1
    if not count:raise ValueError('No original nodal values for registered body instance')
    return out

def strain_principals(field,instance,eidx,ne):
    """In-plane LE eigenvalues, retaining extremum over integration points.

    Abaqus LE12 is engineering shear output: tensor off-diagonal is LE12/2.
    CPS4 has four integration points; never silently treat one as a cell mean.
    """
    lo=np.empty(ne,float);hi=np.empty(ne,float);lo.fill(np.inf);hi.fill(-np.inf)
    labels=list(field.componentLabels)
    ia=labels.index('LE11');ib=labels.index('LE22');ic=labels.index('LE12')
    try:
        found=False
        for block in field.bulkDataBlocks:
            if block.instance is None or block.instance.name!=instance.name:continue
            ids=np.asarray([eidx[int(x)] for x in block.elementLabels],int)
            try:a=np.asarray(block.data,float)
            except Exception:a=np.asarray(block.dataDouble,float)
            avg=.5*(a[:,ia]+a[:,ib]);rad=np.sqrt((.5*(a[:,ia]-a[:,ib]))**2+(.5*a[:,ic])**2)
            order=np.argsort(ids);ids=ids[order];start=np.r_[0,np.where(np.diff(ids)!=0)[0]+1];unique=ids[start]
            low=np.minimum.reduceat((avg-rad)[order],start);high=np.maximum.reduceat((avg+rad)[order],start)
            lo[unique]=np.minimum(lo[unique],low);hi[unique]=np.maximum(hi[unique],high);found=True
        if not found or not np.isfinite(lo).all():raise ValueError('Incomplete element strain bulk blocks')
        return lo,hi
    except Exception:
        lo.fill(np.inf);hi.fill(-np.inf)
        for v in field.getSubset(region=instance).values:
            try:a=v.data
            except Exception:a=v.dataDouble
            avg=.5*(a[ia]+a[ib]);rad=np.sqrt((.5*(a[ia]-a[ib]))**2+(.5*a[ic])**2);i=eidx[int(v.elementLabel)]
            lo[i]=min(lo[i],avg-rad);hi[i]=max(hi[i],avg+rad)
        if not np.isfinite(lo).all():raise ValueError('Incomplete element integration-point LE field')
        return lo,hi

j=json.load(open(sys.argv[1],'r'));dest=str(j['result_dir'])
if not os.path.isdir(dest):os.makedirs(dest)
if 'COMPLETED SUCCESSFULLY' not in open(str(j['sta']),'r').read().upper():raise ValueError('No actual successful completion record')
if os.path.exists(os.path.splitext(str(j['odb']))[0]+'.lck'):raise ValueError('Expected unlocked completed ODB')
if sha(str(j['input']))!=j['input_sha256']:raise ValueError('Submitted input hash changed')
odb=openOdb(str(j['odb']),readOnly=True)
try:
    inst=list(odb.rootAssembly.instances.values())[0];nodes=sorted(list(inst.nodes),key=lambda n:n.label)
    labels=np.asarray([n.label for n in nodes],int);idx=dict((int(n),i) for i,n in enumerate(labels));X=np.asarray([n.coordinates[:2] for n in nodes],float);N=len(nodes)
    installation=j.get('archived_installation',None)
    if installation:
        X[:,0]=-X[:,0];X[:,1]=float(installation['rotation_y_constant_native_mm'])-X[:,1]
        expected_nodes=np.loadtxt(str(installation['installed_node_csv']),delimiter=',',skiprows=1)
        if not np.array_equal(labels,expected_nodes[:,0].astype(int)):raise ValueError('Archived installed node labels differ')
        if np.max(np.abs(X-expected_nodes[:,1:3]))>2e-5:raise ValueError('Archived rigid installation geometry mismatch')
    step=list(odb.steps.values())[-1];frames=list(step.frames);T=np.asarray([f.frameValue for f in frames])
    expected=float(j['backend']['duration_s'])
    if abs(T[-1]-expected)>1e-5:raise ValueError('History ends before requested source loading duration')
    def setids(name):
        if installation:name=installation['set_mapping'][name]
        name=str(name)
        if name in odb.rootAssembly.nodeSets:return [int(n.label) for block in odb.rootAssembly.nodeSets[name].nodes for n in block]
        return [int(n.label) for n in inst.nodeSets[name].nodes]
    bot=np.asarray([idx[n] for n in setids('GRIP_BOTTOM')],int);top=np.asarray([idx[n] for n in setids('GRIP_TOP')],int)
    g=j['geometry'];scale=float(g['physical_scale']);planes=g['core_planes_native_mm'];core=[np.where(abs(X[:,1]-float(y))<2e-4)[0] for y in planes]
    if any(len(v)<2 for v in core):raise ValueError('Actual unchanged core cut-plane selector empty')
    ml=[];mu=[]
    for s in range(1,4 if j['family'].startswith('N3') else 3):
        p=('SLIT_'+str(s) if j['family'].startswith('N3') else 'S'+str(s))
        lo=setids(p+'_MOUTH_LOWER');up=setids(p+'_MOUTH_UPPER')
        if len(lo)!=1 or len(up)!=1:raise ValueError('Mouth marker must be unique')
        ml.append(idx[lo[0]]);mu.append(idx[up[0]])
    U=[];RF=[];V=[]
    for number,f in enumerate(frames):
        if number and any(key not in f.fieldOutputs.keys() for key in ['U','RF','V']):raise ValueError('Required original U/RF/V field missing in driven frame')
        U.append(vector(f.fieldOutputs['U'] if 'U' in f.fieldOutputs.keys() else None,inst,idx,N));RF.append(vector(f.fieldOutputs['RF'] if 'RF' in f.fieldOutputs.keys() else None,inst,idx,N));V.append(vector(f.fieldOutputs['V'] if 'V' in f.fieldOutputs.keys() else None,inst,idx,N))
        if number%100==0:print('FIELDS',j['case_id'],number,len(frames));sys.stdout.flush()
    U=np.asarray(U);RF=np.asarray(RF);V=np.asarray(V)
    if installation:
        U=-U;RF=-RF;V=-V
        U=U-U[:,bot,:].mean(axis=1)[:,None,:]
        V=V-V[:,bot,:].mean(axis=1)[:,None,:]
    actual=X[None]+U
    applied=-(U[:,top,1].mean(axis=1)-U[:,bot,1].mean(axis=1));force=-RF[:,top,1].sum(axis=1)
    expected_U=float(j['backend'].get('final_U_native_mm',j['backend'].get('exact_integrated_final_U_native_mm',0.)))
    endpoint_tol=float(j['backend'].get('endpoint_tolerance_relative',1e-5))
    if abs(applied[-1]-expected_U)>endpoint_tol*(1+abs(expected_U)):raise ValueError('Extracted actual endpoint %.12g does not match submitted displacement protocol %.12g'%(applied[-1],expected_U))
    if not np.isfinite(U).all() or not np.isfinite(RF).all():raise ValueError('Nonfinite original nodal fields')
    mouth_gap=np.sqrt(((actual[:,mu]-actual[:,ml])**2).sum(axis=2))*scale
    gap0=np.sqrt(((X[mu]-X[ml])**2).sum(axis=1))*scale
    strain=-(U[:,core[1],1].mean(axis=1)-U[:,core[0],1].mean(axis=1))/(float(planes[1])-float(planes[0]))
    elems=sorted(list(inst.elements),key=lambda e:e.label);conn=np.empty((len(elems),4),int);conn.fill(-1)
    for i,e in enumerate(elems):conn[i,:len(e.connectivity)]=[idx[int(n)] for n in e.connectivity]
    arr={'time_s':T,'node_labels':labels,'xy_native_mm':X,'connectivity_index':conn,'U_native_mm':U,'RF_native_N':RF,'V_native_mm_s':V,
       'U_grip_native_mm':applied,'U_grip_physical_mm':applied*scale,'F_compressive_native_N':force,'epsilon_core_actual':strain,
       'mouth_lower_index':np.asarray(ml),'mouth_upper_index':np.asarray(mu),'mouth_gap_physical_mm':mouth_gap,'mouth_gap0_physical_mm':gap0,
       'mouth_increment_physical_mm':mouth_gap-gap0,'core_bottom_index':core[0],'core_top_index':core[1],'grip_bottom_index':bot,'grip_top_index':top}
    if all('LE' in f.fieldOutputs.keys() for f in frames):
        ei=dict((int(e.label),i) for i,e in enumerate(elems));low=[];high=[]
        for f in frames:
            a,b=strain_principals(f.fieldOutputs['LE'],inst,ei,len(elems));low.append(a);high.append(b)
        arr['element_labels']=np.asarray([e.label for e in elems],int)
        arr['LE_min_principal_inplane_IP_min']=np.asarray(low)
        arr['LE_max_principal_inplane_IP_max']=np.asarray(high)
    energy={}
    for key,region in step.historyRegions.items():
        for name,out in region.historyOutputs.items():
            if name.startswith('ALL') or name=='ETOTAL':energy[name]=list(out.data)
    for name,data in energy.items():
        a=np.asarray(data);arr['energy_'+name+'_time_s']=a[:,0];arr['energy_'+name]=a[:,1]
    npz=os.path.join(dest,'fields.npz');save_npz(npz,arr)
    meta={'status':'completed_and_extracted','case_id':j['case_id'],'family':j['family'],'job':j['job'],'input':j['input'],'input_sha256':j['input_sha256'],
       'ODB':j['odb'],'ODB_sha256':sha(str(j['odb'])),'fields_npz_sha256':sha(npz),'node_count':N,'element_count':len(elems),'frames':len(T),
       'requested_duration_s':expected,'actual_final_time_s':float(T[-1]),'actual_final_U_physical_mm':float(applied[-1]*scale),
       'physical_scale':scale,'expected_end_U_native_mm':expected_U,'actual_end_U_native_mm':float(applied[-1]),'end_U_error_native_mm':float(applied[-1]-expected_U),'core_gauge_physical_mm':float(g['core_gauge_physical_mm']),'parameters':dict((k,g[k]) for k in ['W_physical_mm','g0_physical_mm','position_physical_mm','group_membership']),
       'geometry_registration':g,'backend_registration':j['backend'],'force_definition':'-sum original RF2 over all named GRIP_TOP nodes; native solver N; normalized maps use each path own peak',
       'strain_definition':'Difference of mean U2 on unchanged original core cut planes divided by their initial native separation; physical uniform scaling cancels',
       'evidence':'Driven whole-domain 2D continuum response; no constrained equilibrium tangent or static fold classification is inferred'}
    if installation:
        meta['archived_installation']=installation
        meta['evidence']='Archived Explicit source response registered by verified rigid rotation and time-dependent bottom-grip translation. Relative geometry comparison only; source inertia and source-frame energy are retained, not treated as an identical installed dynamic driver.'
    if 'LE_min_principal_inplane_IP_min' in arr:
        meta['strain_field_definition']='In-plane logarithmic-strain eigenvalues with LE12/2 as tensor shear; min/max retained over all integration points per element. Geometry and LE are unexaggerated source fields; rigid 180-degree installation preserves eigenvalues.'
        meta['strain_field_reference']='https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMODRefMap/simamod-c-conventions.htm'
    with open(os.path.join(dest,'metadata.json'),'w') as f:json.dump(meta,f,indent=2)
    print('EXTRACTED',j['case_id'],len(T),'frames');sys.stdout.flush()
finally:odb.close()
