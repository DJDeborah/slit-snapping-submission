from geometry_trace import *
from PIL import ImageDraw,ImageFont

def slit_strokes(c,fr):
 p=np.array(G[c['id'],fr]['points']);first=c['frames'][0];ref=np.array(G[c['id'],first]['points']);initial=cv2.imread(str(R/'Contours'/f'{c["id"]}_f{first:06d}_mask.png'),0);vec=vectors(c,fr);strokes=[]
 for i,pt in enumerate(p):
  x,y=np.round(ref[i]).astype(int);xx=np.where(initial[min(max(y,0),initial.shape[0]-1)]>0)[0];xx=xx[abs(xx-x)<90*c['width']/960]
  width=float(xx.max()-xx.min()) if len(xx)>5 else 40*c['width']/960;width=np.clip(width,20*c['width']/960,65*c['width']/960)
  mid=float((xx.min()+xx.max())/2) if len(xx)>5 else float(ref[:,0].mean());sgn=1 if ref[i,0]<mid else -1
  candidates=[]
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
 return strokes

def photo(c,fr,variant='slit'):
 key=f'{c["id"]}_f{fr:06d}';im=cv2.imread(str(R/'Frames'/(key+'_original.png')));p=np.array(G[c['id'],fr]['points']);lines=slit_strokes(c,fr) if variant=='slit' else vectors(c,fr)
 cv2.polylines(im,[np.rint(v).astype(np.int32) for v in lines],variant!='slit',(0,0,0),max(2,round(c['width']/400)),cv2.LINE_AA)
 x0,y0,x1,y1=c['crop'];im=im[y0:y1,x0:x1];p=p-[x0,y0]
 if c['kind']=='two':im=cv2.rotate(im,cv2.ROTATE_180);p=np.array([im.shape[1]-1,im.shape[0]-1])-p
 a=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));dr=ImageDraw.Draw(a);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',max(20,round(a.height*.047)))
 for i,(x,y) in enumerate(p):
  side=-1 if i%2==0 else 1;tx=np.clip(x+side*39,22,a.width-24);box=dr.textbbox((tx,y),f'S{i+1}',font=font,anchor='mm');dr.rectangle((box[0]-2,box[1]-1,box[2]+2,box[3]+1),fill='white');dr.text((tx,y),f'S{i+1}',font=font,fill='black',anchor='mm')
 return a,lines
if __name__=='__main__':
 cases=[('RR',320),('RL',410),('Sample2',0),('Sample2',1591),('Sample5',1904),('Class_D',283)];sh=Image.new('RGB',(300*6,1040),'white');dr=ImageDraw.Draw(sh);fo=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
 for row,var in enumerate(['outline','slit']):
  for j,(cid,fr) in enumerate(cases):
   c=next(c for c in CS if c['id']==cid);a,_=photo(c,fr,var);a.thumbnail((295,460));sh.paste(a,(j*300+(300-a.width)//2,row*520+45));dr.text((j*300+4,row*520+8),f'{"A" if row==0 else "B"}  {cid} / f{fr}',font=fo,fill='black')
 sh.save(R/'Figures/Two_Versions_Preview.png')
