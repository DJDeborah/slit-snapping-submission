from __future__ import print_function
import os,sys,json,hashlib,io,zipfile
import numpy as np
from odbAccess import openOdb

def extract(odb_path,out_path):
 if not os.path.isdir(out_path):os.makedirs(out_path)
 odb=openOdb(odb_path,readOnly=True);inst=odb.rootAssembly.instances['SPECIMEN-1'];step=odb.steps['LOAD_HOLD']
 labels=np.array([n.label for n in inst.nodes],dtype=np.int32);lookup={int(v):i for i,v in enumerate(labels)}
 X=np.array([n.coordinates[:2] for n in inst.nodes]);C=np.array([[lookup[k] for k in e.connectivity] for e in inst.elements],dtype=np.int32)
 def ids(name):
  region=odb.rootAssembly.nodeSets[name];return np.array([lookup[n.label] for block in region.nodes for n in block],dtype=np.int32)
 top=ids('TOP');bottom=ids('BOTTOM');mouth=np.array([[ids('S%d_LOWER'%(i+1))[0],ids('S%d_UPPER'%(i+1))[0]] for i in range(5)],dtype=np.int32)
 us=[];vs=[];rows=[]
 for k,f in enumerate(step.frames):
  u=np.zeros_like(X);v=np.zeros_like(X);rf=np.zeros_like(X)
  for field,arr in [('U',u),('V',v),('RF',rf)]:
   if field not in f.fieldOutputs:continue
   for val in f.fieldOutputs[field].getSubset(region=inst).values:arr[lookup[val.nodeLabel]]=val.data[:2]
  y=X+u;delta=y[mouth[:,1]]-y[mouth[:,0]];gap=np.sqrt((delta*delta).sum(axis=1));cmin=None
  for key in f.fieldOutputs.keys():
   if key.startswith('COPEN'):
    vv=[float(val.data) for val in f.fieldOutputs[key].values if np.isfinite(float(val.data)) and abs(float(val.data))<1.e20]
    if vv:cmin=min(vv) if cmin is None else min(cmin,min(vv))
  rows.append(dict(frame=k,time_s=float(f.frameValue),U_mm=float(-u[top,1].mean()),P_N=float(-rf[top,1].sum()),
   gaps_mm=gap.tolist(),Q_displacement_mm=u[mouth[0,0]].tolist(),P3_displacement_mm=u[mouth[2,0]].tolist(),min_COPEN_mm=cmin))
  us.append(u);vs.append(v)
 energies={}
 for region_name,region in step.historyRegions.items():
  for name,h in region.historyOutputs.items():
   if name.startswith('ALL'):energies[name]=np.array(h.data).tolist()
 meta=dict(odb=odb_path,frames=len(rows),last_time_s=rows[-1]['time_s'],step='LOAD_HOLD',procedure='Abaqus Standard implicit dynamic QUASI-STATIC',
  positions='True original coordinates plus displacement, scale one',complete_time=rows[-1]['time_s']>=15.-1e-8,energy_histories=energies,
  contact_sentinel_filter='Omit non-finite and absolute COPEN >1e20; Abaqus uses -FLT_MAX for unassigned contact values.')
 odb.close()
 arrays=dict(X=X,C=C,mouth=mouth,top=top,bottom=bottom,node_labels=labels,U=np.array(us),V=np.array(vs))
 with zipfile.ZipFile(os.path.join(out_path,'fields.npz'),'w',zipfile.ZIP_DEFLATED) as archive:
  for name,arr in arrays.items():
   buf=io.BytesIO();np.save(buf,arr);archive.writestr(name+'.npy',buf.getvalue())
 with open(os.path.join(out_path,'curve.json'),'w') as f:json.dump(rows,f,indent=2)
 with open(os.path.join(out_path,'metadata.json'),'w') as f:json.dump(meta,f,indent=2)
 print('EXTRACTED',odb_path,len(rows),rows[-1]['time_s'])
if __name__=='__main__':extract(sys.argv[1],sys.argv[2])
