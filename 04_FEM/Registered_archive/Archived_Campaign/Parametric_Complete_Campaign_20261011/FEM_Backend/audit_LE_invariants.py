from __future__ import print_function
import sys,json,os
import numpy as np
from io import BytesIO
from odbAccess import openOdb
from abaqusConstants import MAX_INPLANE_PRINCIPAL,MIN_INPLANE_PRINCIPAL

meta=json.load(open(sys.argv[1]));p=os.path.join(os.path.dirname(sys.argv[1]),'LE_Engine_QA')
def load_array(name):
    with open(os.path.join(p,name),'rb') as f:return np.load(BytesIO(f.read()))
labels=load_array('element_labels.npy');idx=dict((int(x),i) for i,x in enumerate(labels))
lo=load_array('LE_lo.npy');hi=load_array('LE_hi.npy');frameids=load_array('frame_indices.npy');odb=openOdb(str(meta['ODB']),readOnly=True)
rows=[]
try:
    inst=list(odb.rootAssembly.instances.values())[0];frames=list(list(odb.steps.values())[-1].frames)
    for ref,n in enumerate(frameids):
        n=int(n)
        f=frames[n].fieldOutputs['LE'];a=np.empty(len(labels));b=np.empty(len(labels));a.fill(np.inf);b.fill(-np.inf)
        low=f.getScalarField(invariant=MIN_INPLANE_PRINCIPAL);high=f.getScalarField(invariant=MAX_INPLANE_PRINCIPAL)
        for v in low.getSubset(region=inst).values:
            try:x=float(v.data)
            except Exception:x=float(v.dataDouble)
            k=idx[int(v.elementLabel)];a[k]=min(a[k],x)
        for v in high.getSubset(region=inst).values:
            try:x=float(v.data)
            except Exception:x=float(v.dataDouble)
            k=idx[int(v.elementLabel)];b[k]=max(b[k],x)
        rows.append({'frame':n,'max_min_principal_error':float(np.max(abs(a-lo[ref]))),'max_max_principal_error':float(np.max(abs(b-hi[ref])))})
    out={'case_id':meta['case_id'],'verified_against':'Abaqus getScalarField MIN/MAX_INPLANE_PRINCIPAL over all actual integration points','checks':rows,'pass':all(max(r['max_min_principal_error'],r['max_max_principal_error'])<2e-6 for r in rows)}
    target=os.path.join(os.path.dirname(sys.argv[1]),'LE_ENGINE_INVARIANT_QA.json');json.dump(out,open(target,'w'),indent=2);print(json.dumps(out))
finally:odb.close()
