from pathlib import Path
p=Path(r'F:\CodexOutputs\Snapback_ForceDrop_Correspondence_20261129\Video_Overlay_Revision\Code\slit_overlay.py')
s=p.read_text(encoding='utf-8-sig');a=s.index('  candidates=[]');b=s.index(' return strokes',a)
s=s[:a]+'''  candidates=[]
  for poly in vec:
   pp=poly.astype(float)
   for k,aa in enumerate(pp):
    bb=pp[(k+1)%len(pp)];v=bb-aa;length=np.linalg.norm(v)
    if length<width*1.15:continue
    t=np.clip(np.dot(pt-aa,v)/max(length*length,1e-8),0,1);dist=np.linalg.norm(pt-(aa+t*v))
    if dist>width*1.35:continue
    v=v/length
    if v[1]<0:v=-v
    normal=np.array([v[1],-v[0]])*sgn
    candidates.append((dist,normal))
  normals=[]
  for _,normal in sorted(candidates,key=lambda z:z[0]):
   if all(np.dot(normal,old)<np.cos(np.deg2rad(17)) for old in normals):normals.append(normal)
   if len(normals)==2:break
  if not normals:
   if i==0:v=p[1]-p[0];vr=ref[1]-ref[0]
   elif i==len(p)-1:v=p[-1]-p[-2];vr=ref[-1]-ref[-2]
   else:v=p[i+1]-p[i-1];vr=ref[i+1]-ref[i-1]
   theta=np.arctan2(v[1],v[0])-np.arctan2(vr[1],vr[0]);normals=[sgn*np.array([np.cos(theta),np.sin(theta)])]
  opened=False
  if c['kind']=='five':
   j=c['frames'].index(fr);opened=(i+1 in [int(x[1:]) for x in c['sequence'].split(' > ')[:j//2]])
  elif c['kind']=='two':opened=(i==0 and fr>=230) or (c['id']=='RL' and i==1 and fr>=360)
  else:
   # Split the site mark only where the reviewed silhouette has a local concavity.
   for poly in vec:
    pp=poly.astype(float);area=np.sum(pp[:,0]*np.roll(pp[:,1],-1)-pp[:,1]*np.roll(pp[:,0],-1))
    for k,q in enumerate(pp):
     if np.cross(q-pp[k-1],pp[(k+1)%len(pp)]-q)*area<0 and np.linalg.norm(q-pt)<width*.6:opened=True
  if not opened:normals=normals[:1]
  for normal in normals:strokes.append(np.array([pt+normal*2,pt+normal*width*.55]))
''' + s[b:]
p.write_text(s,encoding='utf-8')
