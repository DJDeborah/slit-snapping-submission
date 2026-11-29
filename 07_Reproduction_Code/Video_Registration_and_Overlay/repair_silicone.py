from overlay_core import *
TOP={1:{0:142,616:155,647:155},2:{0:144,764:158,792:158,1356:173,1380:174,1568:181,1591:181},3:{0:127,946:128,977:128,2294:160,2319:160},4:{0:140,592:150,618:150},5:{0:143,739:156,770:157,1072:165,1098:166,1881:194,1904:194}}
CENT={1:594,2:590,3:439,4:590,5:598}
SPECIAL={
 (2,1380):[[574,174],[607,175],[608,203],[609,239],[591,267],[562,306],[537,289],[516,272],[543,235],[555,204],[572,203]],
 (2,1568):[[575,181],[608,181],[608,204],[612,239],[591,268],[562,305],[538,290],[517,274],[542,239],[556,210],[573,208]],
 (2,1591):[[575,181],[608,181],[608,207],[612,237],[592,267],[562,306],[538,291],[517,275],[542,239],[557,212],[573,209]],
 (5,1904):[[577,195],[611,195],[611,220],[622,225],[620,322],[588,323],[565,313],[563,292],[565,224],[576,220]],
}
manual={('Sample1',0):[[613,525],[575,482],[612,391],[576,303],[613,260]],('Sample3',2294):[[411,409],[423.5,376.5],[362,316],[357,233],[366,196]],('Sample3',2319):[[476,404],[484,358],[405,325],[370,246],[372,209]],('Sample5',1881):[[580,523],[483,456],[465,410],[557,336],[535,295]],('Sample5',1904):[[572,533],[474,457],[466,406],[576,364],[572,313]]}
cs=configurations();geom=read(R/'Data/keyframe_geometry.json')
for c in cs:
 if c['kind']!='five':continue
 n=c['n'];s=c['width']/960;sheet=Image.new('RGB',(len(c['frames'])*250,455),'white');dr=ImageDraw.Draw(sheet)
 for j,fr in enumerate(c['frames']):
  key=f'{c["id"]}_f{fr:06d}';im=cv2.imread(str(R/'Frames'/(key+'_original.png')));p=points(c,fr);p=np.array(manual.get((c['id'],fr),p),float)
  rough=cv2.imread(str(R/'_tmp'/(key+'_gc_mask.png')),0);cy=TOP[n][fr];cx=CENT[n];a=round(14*s);b=round(22*s)
  if fr==0:
   # Initial outline is visibly straight; polygon only seeds a local image fit.
   bot=round(records(c)[1]['core_bottom_y_px']);poly=[[cx-a,cy],[cx+a,cy],[cx+a,cy+20*s],[cx+b,cy+22*s],[cx+b,bot],[cx+a,bot+6*s],[cx+a,bot+20*s],[cx-a,bot+20*s],[cx-a,bot+6*s],[cx-b,bot],[cx-b,cy+22*s],[cx-a,cy+20*s]]
   rough[:]=0;cv2.fillPoly(rough,[np.int32(poly)],255)
  else:
   if (n,fr) in SPECIAL:poly=SPECIAL[n,fr]
   else:
    sh=np.sign(records(c)[0]['xy_native_px'][0,-1,0]-cx)*15*s
    center=p[-1]-[sh,0];v=center-np.array([cx,cy+22*s]);v=v/np.linalg.norm(v);normal=np.array([v[1],-v[0]]);end=center+v*35*s
    poly=[[cx-a,cy],[cx+a,cy],[cx+a,cy+20*s],[cx+b,cy+22*s],*( [end+normal*b,end-normal*b]),[cx-b,cy+22*s],[cx-a,cy+20*s]]
   cv2.fillPoly(rough,[np.int32(poly)],255)
  # Fit only within 4 native pixels of the reviewed image-based initializer.
  kernel=np.ones((9,9),np.uint8);dil=cv2.dilate(rough,kernel);er=cv2.erode(rough,np.ones((7,7),np.uint8));gc=np.zeros_like(rough)
  gc[dil>0]=cv2.GC_PR_BGD;gc[rough>0]=cv2.GC_PR_FGD;gc[er>0]=cv2.GC_FGD
  yy,xx=np.where(dil>0);x0,x1=xx.min(),xx.max()+1;y0,y1=yy.min(),yy.max()+1
  g=gc[y0:y1,x0:x1].copy();bg=np.zeros((1,65),np.float64);fg=bg.copy();cv2.grabCut(im[y0:y1,x0:x1].copy(),g,None,bg,fg,3,cv2.GC_INIT_WITH_MASK)
  clean=np.zeros_like(rough);clean[y0:y1,x0:x1]=np.uint8((g==1)|(g==3))*255;clean[:cy]=0
  cnts,_=cv2.findContours(clean,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);cnts=[q for q in cnts if cv2.contourArea(q)>100*s*s];clean[:]=0;cv2.drawContours(clean,cnts,-1,255,-1)
  # Preserve dark ink inside the specimen without tracing it as a hole.
  cv2.imwrite(str(R/'Contours'/(key+'_mask.png')),clean);aimg=annotate(c,fr,im,clean,p);aimg.save(R/'Frames'/(key+'_overlay.png'))
  (R/'Contours'/(key+'.json')).write_text(json.dumps([cv2.approxPolyDP(q,.6,True).reshape(-1,2).tolist() for q in cnts]))
  aimg.thumbnail((248,405));sheet.paste(aimg,(j*250+(250-aimg.width)//2,30));dr.text((j*250+5,5),f'{c["id"]}  {j+1} / f{fr}',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15),fill='black')
  for z in geom:
   if z['case']==c['id'] and z['frame']==fr:z.update(points=p.tolist(),mask_area=int((clean>0).sum()))
 sheet.save(R/'_tmp'/(c['id']+'_final_QA.jpg'));print(c['id'],flush=True)
(R/'Data/keyframe_geometry.json').write_text(json.dumps(geom,indent=2))
(R/'Data/reviewed_initializers.json').write_text(json.dumps({'top_boundary':TOP,'upper_polygons':{str(k):v for k,v in SPECIAL.items()},'manual_site_picks':{str(k):v for k,v in manual.items()},'method':'Narrow-band pixel fit; manual initializers and label corrections reviewed against original video frames.'},indent=2))
