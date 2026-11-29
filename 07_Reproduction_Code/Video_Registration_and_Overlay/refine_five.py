from overlay_core import *
cs=configurations()
for c in cs:
 if c['kind']!='five':continue
 sheet=Image.new('RGB',(240*len(c['frames']),460),'white');draw=ImageDraw.Draw(sheet)
 for j,fr in enumerate(c['frames']):
  im=cv2.imread(str(R/'Frames'/f'{c["id"]}_f{fr:06d}_original.png'));p=points(c,fr,im);h,w=im.shape[:2];tr,reg,m=records(c);s=w/960
  uy=np.interp(fr/30+c['offset'],m.machine_time_s,m.Ujaw_mm)*reg['px_per_mm']
  mid0=np.mean(tr['xy_native_px'][0,:,0]);lo=int(reg['core_top_y_px']-14*s+uy);hi=int(reg['core_bottom_y_px']+20*s)
  pp=np.vstack([[mid0,lo+8*s],p[::-1],[mid0,hi-8*s]])
  roi=np.zeros((h,w),np.uint8);cv2.polylines(roi,[pp.astype(np.int32)],False,255,int(90*s));roi[:lo]=0;roi[hi:]=0
  bb,gg,rr=cv2.split(im.astype(np.int16));cand=(gg>175)&(gg-bb>=2)&(gg-rr>=0)&(roi>0)
  gc=np.zeros((h,w),np.uint8);gc[roi>0]=cv2.GC_PR_BGD;gc[cand]=cv2.GC_PR_FGD
  # Definite foreground remains within tiny observed ink-marker neighborhoods.
  for x,y in p:cv2.circle(gc,(round(x),round(y)),max(2,round(2*s)),cv2.GC_FGD,-1)
  # Restrict optimization to the local specimen neighborhood.
  x0=max(0,int(pp[:,0].min()-60*s));x1=min(w,int(pp[:,0].max()+60*s));y0=max(0,lo);y1=min(h,hi)
  g=gc[y0:y1,x0:x1].copy();sub=im[y0:y1,x0:x1].copy();bg=np.zeros((1,65),np.float64);fg=bg.copy();cv2.grabCut(sub,g,None,bg,fg,4,cv2.GC_INIT_WITH_MASK)
  bw=np.zeros((h,w),np.uint8);bw[y0:y1,x0:x1]=np.uint8((g==1)|(g==3))*255
  cnts,_=cv2.findContours(bw,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);cnts=[q for q in cnts if cv2.contourArea(q)>120*s*s]
  clean=np.zeros_like(bw);cv2.drawContours(clean,cnts,-1,255,-1)
  a=annotate(c,fr,im,clean,p);a.thumbnail((238,414));sheet.paste(a,(240*j+(240-a.width)//2,35));draw.text((240*j+4,4),f'{c["id"]} {fr}',fill='black',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15))
  cv2.imwrite(str(R/'_tmp'/f'{c["id"]}_f{fr:06d}_gc_mask.png'),clean)
 sheet.save(R/'_tmp'/(c['id']+'_gc_QA.jpg'));print(c['id'],flush=True)
