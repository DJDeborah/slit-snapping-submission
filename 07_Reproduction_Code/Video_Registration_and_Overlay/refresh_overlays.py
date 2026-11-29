from overlay_core import *
cs=read(R/'Data/configs.json');geom={(z['case'],z['frame']):z for z in read(R/'Data/keyframe_geometry.json')}
for c in cs:
 if c['kind']=='five':c['crop'][1]=round(95*c['height']/544);c['crop'][3]=round(502*c['height']/544)
 for fr in c['frames']:
  key=f'{c["id"]}_f{fr:06d}';im=cv2.imread(str(R/'Frames'/(key+'_original.png')));mask=cv2.imread(str(R/'Contours'/(key+'_mask.png')),0);p=np.array(geom[c['id'],fr]['points'])
  if c['kind']=='four':
   d=records(c);z=d.loc[fr];lo=round(z.grip_edge_image_y_px)+2
   row=(mask[lo+12]>0);runs=[];start=None
   for x,on in enumerate(row.tolist()+[False]):
    if on and start is None:start=x
    if not on and start is not None:runs.append((start,x));start=None
   if runs:
    left,right=min(runs,key=lambda ab:abs((ab[0]+ab[1])/2-p[-1,0]));mask[:lo+12,:max(0,left-1)]=0;mask[:lo+12,min(mask.shape[1],right+1):]=0
   cv2.imwrite(str(R/'Contours'/(key+'_mask.png')),mask)
  annotate(c,fr,im,mask,p).save(R/'Frames'/(key+'_overlay.png'))
(R/'Data/configs.json').write_text(json.dumps(cs,indent=2))
print('Labels enlarged; original-frame crop retained; fixture artifacts removed.')
