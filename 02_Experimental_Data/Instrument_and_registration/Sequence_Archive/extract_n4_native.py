from __future__ import print_function
import sys,json,csv,os,math
from odbAccess import openOdb
def rot(ref,u,labels):
    c0=[sum(ref[k][j] for k in labels)/len(labels) for j in [0,1]];c1=[sum(ref[k][j]+u[k][j] for k in labels)/len(labels) for j in [0,1]];dot=0.;cross=0.
    for k in labels:
        a=[ref[k][j]-c0[j] for j in [0,1]];b=[ref[k][j]+u[k][j]-c1[j] for j in [0,1]];dot+=a[0]*b[0]+a[1]*b[1];cross+=a[0]*b[1]-a[1]*b[0]
    return math.atan2(cross,dot)
def write(p,rows):
    keys=sorted(set(k for r in rows for k in r));f=open(p,'wb');w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows);f.close()
reg=json.load(open(sys.argv[1],'rb'))['cases'];out=sys.argv[2];rows=[];meta=[]
for r in reg:
    odb=openOdb(str(r['odb']),readOnly=True)
    try:
        inst=max(odb.rootAssembly.instances.values(),key=lambda x:len(x.nodes));ref=dict((n.label,tuple(n.coordinates[:2])) for n in inst.nodes);step=odb.steps.values()[-1]
        fields=list(step.frames[-1].fieldOutputs.keys());m=dict(case_id=r['case_id'],job=r['job'],frames=len(step.frames),fields=fields,read_only=True);meta.append(m)
        for fi,frame in enumerate(step.frames):
            u=dict((v.nodeLabel,tuple(v.data[:2])) for v in frame.fieldOutputs['U'].getSubset(region=inst).values)
            rf=dict((v.nodeLabel,tuple(v.data[:2])) for v in frame.fieldOutputs['RF'].getSubset(region=inst).values)
            row=dict(case_id=r['case_id'],job=r['job'],frame=fi,time_s=float(frame.frameValue),compression_native_mm=-sum(u[k][1] for k in r['top_nodes'])/len(r['top_nodes']),RF2_top_unitdepth_N=-sum(rf.get(k,(0.,0.))[1] for k in r['top_nodes']))
            cpkey=next((k for k in frame.fieldOutputs.keys() if k.startswith('CPRESS')),None);press={}
            if cpkey:
                for v in frame.fieldOutputs[cpkey].values:
                    try:press[v.nodeLabel]=max(press.get(v.nodeLabel,0.),float(v.data))
                    except:pass
            for s in r['slits']:
                p='S%d_'%s['sid'];nl=s['mouth_lower']['node'];nu=s['mouth_upper']['node'];v=[ref[nu][j]+u[nu][j]-ref[nl][j]-u[nl][j] for j in [0,1]];dist=math.hypot(v[0],v[1]);lo=rot(ref,u,s['lower_lip_nodes']);up=rot(ref,u,s['upper_lip_nodes']);avg=(lo+up)/2;n=s['initial_pair_normal'];normal=[math.cos(avg)*n[0]-math.sin(avg)*n[1],math.sin(avg)*n[0]+math.cos(avg)*n[1]];g=sum(a*b for a,b in zip(v,normal));sgn=1. if s['chirality']=='R' else -1.
                row[p+'mouth_distance_native_mm']=dist;row[p+'mouth_distance_increment_native_mm']=dist-s['initial_pair_distance_mm'];row[p+'mean_lip_normal_gap_native_mm']=g;row[p+'mean_lip_normal_increment_native_mm']=g-s['initial_pair_distance_mm'];row[p+'theta_relative_rad']=sgn*(up-lo);row[p+'lip_CPRES_max_MPa']=max([press.get(k,0.) for k in s['lower_lip_nodes']+s['upper_lip_nodes']] or [0.])
            rows.append(row)
        print('READ',r['job'],len(step.frames),'frames');sys.stdout.flush()
    finally:odb.close()
write(os.path.join(out,'N4_NATIVE_LIP_HISTORY.csv'),rows);json.dump(meta,open(os.path.join(out,'N4_NATIVE_ODB_QA.json'),'wb'),indent=2);print('DONE',len(meta),len(rows))
