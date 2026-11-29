from overlay_core import *
# Geometry traces: long straight edges and visible corners, with no pixel-edge wiggles.
CS=read(R/'Data/configs.json');G={(z['case'],z['frame']):z for z in read(R/'Data/keyframe_geometry.json')}
INITIAL={
1:[[576,143],[613,143],[613,169],[624,171],[624,616],[612,622],[612,644],[574,644],[574,625],[564,618],[565,171],[576,169]],
2:[[573,144],[609,144],[609,171],[623,173],[623,615],[612,624],[612,643],[573,643],[573,624],[563,616],[562,174],[573,171]],
3:[[425,127],[452,127],[452,143],[459,145],[464,461],[458,466],[458,485],[430,485],[429,471],[420,468],[416,143],[425,141]],
4:[[572,140],[609,140],[609,163],[620,170],[620,615],[609,623],[609,642],[571,642],[571,622],[560,615],[560,169],[572,164]],
5:[[582,143],[619,143],[619,164],[633,172],[633,618],[620,627],[620,643],[582,643],[582,628],[573,619],[572,172],[582,165]]}

def vectors(c,fr):
 if c['kind']=='five' and fr==0:return [np.int32(INITIAL[c['n']])]
 mask=cv2.imread(str(R/'Contours'/f'{c["id"]}_f{fr:06d}_mask.png'),0);cnts,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
 eps={'five':4.0,'two':4.2,'four':8.0}[c['kind']]*c['width']/960
 out=[]
 for cnt in cnts:
  if cv2.contourArea(cnt)<150*(c['width']/960)**2:continue
  poly=cv2.approxPolyDP(cnt,eps,True).reshape(-1,2)
  # Remove near-collinear intermediate corners; retain observed hinges and ends.
  for _ in range(3):
   keep=[]
   for i,q in enumerate(poly):
    a=q-poly[i-1];b=poly[(i+1)%len(poly)]-q
    angle=np.arccos(np.clip(np.dot(a,b)/(max(1e-6,np.linalg.norm(a)*np.linalg.norm(b))),-1,1))*180/np.pi
    if angle>11:keep.append(i)
   if len(keep)<4 or len(keep)==len(poly):break
   poly=poly[keep]
  out.append(poly)
 return out

def draw(c,fr):
 key=f'{c["id"]}_f{fr:06d}';im=cv2.imread(str(R/'Frames'/(key+'_original.png')));vec=vectors(c,fr)
 # Render vector segments directly on original video pixels; preserve all original texture.
 traced=im.copy();cv2.polylines(traced,vec,True,(0,0,0),max(2,round(c['width']/400)),cv2.LINE_AA)
 # Reuse only the label placement, with the pixel contour disabled.
 p=np.array(G[c['id'],fr]['points']);a=annotate(c,fr,traced,np.zeros(im.shape[:2],np.uint8),p)
 return a,vec

if __name__=='__main__':
 cases=[('RR',320),('RL',410),('Sample2',0),('Sample2',1591),('Sample5',1904),('Class_D',283)]
 sheet=Image.new('RGB',(6*300,550),'white');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
 for j,(cid,fr) in enumerate(cases):
  c=next(c for c in CS if c['id']==cid);a,vec=draw(c,fr);a.thumbnail((295,480));sheet.paste(a,(j*300+(300-a.width)//2,45));d.text((j*300+5,8),f'{cid}  f{fr}',fill='black',font=font);print(cid,fr,[len(v) for v in vec])
 sheet.save(R/'Figures/Geometric_Trace_Preview.png')

