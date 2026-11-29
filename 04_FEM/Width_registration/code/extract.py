"""Abaqus Python 2.7 extraction, only completed launcher-status jobs; retains failures."""
from __future__ import print_function
import os,sys,json,csv,math,glob,bisect,heapq
from odbAccess import openOdb
OUT=sys.argv[1]
def length(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
def meanpoint(labels,coord):return [sum(coord[k][j] for k in labels)/len(labels) for j in (0,1)]
def extract(meta):
    job=meta['job'];outpath=os.path.join(OUT,'extracted',job+'.json')
    if os.path.exists(outpath):return
    path=os.path.join(OUT,'jobs',job,job+'.odb')
    if not os.path.exists(path):return
    odb=openOdb(str(path),readOnly=True)
    if 'LOW_DAMPING_LOAD_HOLD' not in odb.steps:odb.close();return
    ins=list(odb.rootAssembly.instances.values())[0];X={n.label:[float(v) for v in n.coordinates[:2]] for n in ins.nodes}
    def ids(name):return [n.label for ns in odb.rootAssembly.nodeSets[name].nodes for n in ns]
    top=ids('GRIP_TOP');mouths={i:[ids('S%d_MOUTH_LOWER'%i),ids('S%d_MOUTH_UPPER'%i)] for i in (1,2)}
    edges={}
    for el in ins.elements:
        c=list(el.connectivity)
        for a,b in zip(c,c[1:]+c[:1]):key=tuple(sorted([a,b]));edges[key]=edges.get(key,0)+1
    boundary=[e for e,n in edges.items() if n==1];graph={}
    for a,b in boundary:
        w=length(X[a],X[b]);graph.setdefault(a,[]).append((b,w));graph.setdefault(b,[]).append((a,w))
    def lip_path(a,b):
        heap=[(0,a)];dist={a:0};prev={}
        while heap:
            d,n=heapq.heappop(heap)
            if d!=dist[n]:continue
            if n==b:break
            for m,w in graph.get(n,[]):
                if d+w<dist.get(m,1e99):dist[m]=d+w;prev[m]=n;heapq.heappush(heap,(d+w,m))
        result=[b]
        while result[-1]!=a:result.append(prev[result[-1]])
        return list(reversed(result))
    lips={i:lip_path(mouths[i][0][0],mouths[i][1][0]) for i in (1,2)}
    ref={};lower={}
    for i in (1,2):
        lo,up=[meanpoint(a,X) for a in mouths[i]];c=[(a+b)/2 for a,b in zip(lo,up)]
        tip=max(lips[i],key=lambda n:length(X[n],c));ix=lips[i].index(tip);lower[i]=set(lips[i][:ix+1]);ref[i]=dict(gap=length(lo,up),depth=length(c,X[tip]),mouth_center=c,tip=tip,lip_labels=lips[i])
    step=odb.steps['LOW_DAMPING_LOAD_HOLD'];hist={}
    for reg in step.historyRegions.values():
        for k in ['ALLKE','ALLIE','ALLSE','ALLAE','ALLWK','ALLVD']:
            if k in reg.historyOutputs:hist[k]=list(reg.historyOutputs[k].data)
    ht={k:[t for t,v in h] for k,h in hist.items()}
    def interp(k,t):
        h=hist[k];ts=ht[k];j=bisect.bisect_left(ts,t)
        if j==0:return h[0][1]
        if j==len(h):return h[-1][1]
        a,b=h[j-1],h[j];return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0])
    rows=[];shapes=[]
    for i,f in enumerate(step.frames):
        if 'RF' not in f.fieldOutputs:continue
        u={v.nodeLabel:v.data for v in f.fieldOutputs['U'].values};rf={v.nodeLabel:v.data for v in f.fieldOutputs['RF'].values}
        pos={n:[X[n][0]+u[n][0],X[n][1]+u[n][1]] for n in X};row=dict(frame=i,time=f.frameValue,U=-sum(u[n][1] for n in top)/len(top),F=-sum(rf[n][1] for n in top))
        centers={}
        for j in (1,2):
            lo,up=[meanpoint(ns,pos) for ns in mouths[j]];centers[j]=[(a+b)/2 for a,b in zip(lo,up)]
            row['x%d'%j]=centers[j][0]-ref[j]['mouth_center'][0];row['gap%d'%j]=length(lo,up);row['ap%d'%j]=row['gap%d'%j]-ref[j]['gap'];row['A%d'%j]=row['ap%d'%j]/ref[j]['depth']
        row['carrier_angle']=math.atan2(centers[2][0]-centers[1][0],centers[2][1]-centers[1][1])-math.atan2(ref[2]['mouth_center'][0]-ref[1]['mouth_center'][0],ref[2]['mouth_center'][1]-ref[1]['mouth_center'][1])
        cf={}
        for key in f.fieldOutputs.keys():
            if 'CNORMF' in key:
                for v in f.fieldOutputs[key].values:
                    if v.nodeLabel in X:cf[v.nodeLabel]=v.data
        for j in (1,2):
            force=[0.,0.];moment=0.;weight=0.;center=[0.,0.];tip=pos[ref[j]['tip']]
            for n in lower[j]:
                v=cf.get(n,(0.,0.));w=length(v,(0.,0.));force=[force[k]+v[k] for k in (0,1)];moment+=(pos[n][0]-tip[0])*v[1]-(pos[n][1]-tip[1])*v[0];weight+=w;center=[center[k]+w*pos[n][k] for k in (0,1)]
            row['contact%d_norm'%j]=weight;row['contact%d_moment'%j]=moment
            row['contact%d_center_x'%j]=center[0]/weight if weight>1e-12 else float('nan');row['contact%d_center_y'%j]=center[1]/weight if weight>1e-12 else float('nan')
        for k in hist:row[k]=interp(k,f.frameValue)
        rows.append(row)
        if i%5==0 or i==len(step.frames)-1:
            labels=sorted(set(n for e in boundary for n in e));shapes.append(dict(frame=i,time=f.frameValue,U=row['U'],pos=[pos[n] for n in labels]))
    labels=sorted(set(n for e in boundary for n in e));result=dict(meta=meta,frames=len(rows),last=rows[-1] if rows else None,ref=ref,geometry=dict(labels=labels,X=[X[n] for n in labels],boundary=boundary),contact_note='Sum over one geometrically selected lower-lip boundary path up to distal tip. Contact field provenance retained; not a pressure integral over all exterior surfaces.')
    with open(os.path.join(OUT,'extracted',job+'.csv'),'wb') as f:
        if rows:w=csv.DictWriter(f,fieldnames=sorted(rows[0]));w.writeheader();w.writerows(rows)
    with open(os.path.join(OUT,'extracted',job+'_shapes.json'),'w') as f:json.dump(shapes,f)
    with open(outpath,'w') as f:json.dump(result,f,indent=2)
    odb.close()
    with open(os.path.join(OUT,'extraction_progress.log'),'a') as log:log.write(job+' '+str(len(rows))+' frames\n')
if not os.path.isdir(os.path.join(OUT,'extracted')):os.makedirs(os.path.join(OUT,'extracted'))
for path in sorted(glob.glob(os.path.join(OUT,'status','*.json'))):
    try:extract(json.load(open(path)))
    except Exception as exc:
        with open(os.path.join(OUT,'extraction_errors.log'),'a') as log:log.write(path+' '+repr(exc)+'\n')
