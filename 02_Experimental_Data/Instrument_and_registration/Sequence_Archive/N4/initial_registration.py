from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parent
FE=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/abaqus_four_slit_6orbit_3bc_partial_clamp_20260823')
ROOT=Path('D:/slide summer/video_tracking_batch_20260823')
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
cases=json.loads((OUT/'screen_manifest.json').read_text()); rows=[]
for c in cases:
    d=json.loads((ROOT/'batch_results/cases'/c['case_id']/'case_summary.json').read_text());target=np.array(d['initial_markers_px_top_to_bottom'])
    cap=cv2.VideoCapture(c['source_video']);ok,bgr=cap.read();cap.release();gray=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
    scores=[]
    for oi in range(1,7):
        job=f'F4_O{oi}_{c["bc"]}';post=FE/'runs'/job/'postprocess';nodes=pd.read_csv(post/'final_nodes.csv');els=pd.read_csv(post/'elements.csv');marks=pd.read_csv(post/'marker_history.csv').iloc[0]
        mm=np.array([[marks[f'P{i}_x0_mm'],marks[f'P{i}_y0_mm']] for i in range(1,5)])
        labidx={int(v):i for i,v in enumerate(nodes.label)}
        triangles=np.array([[labidx[int(e.n1)],labidx[int(e.n2)],labidx[int(e.n3)]] for e in els.itertuples(index=False)])
        ys=nodes.y0_mm.to_numpy()[triangles]
        triangles=triangles[(ys.min(axis=1)>=0)&(ys.max(axis=1)<=100)]
        for mx,my,name in [(1,1,'native'),(-1,1,'horizontal reflection'),(-1,-1,'whole 180 deg'),(1,-1,'vertical reflection')]:
            source=mm*np.array([mx,-my]);order=np.argsort(source[:,1]);source=source[order]
            A=np.zeros((8,4));A[::2]=np.column_stack([source[:,0],-source[:,1],np.ones(4),np.zeros(4)]);A[1::2]=np.column_stack([source[:,1],source[:,0],np.zeros(4),np.ones(4)])
            par=np.linalg.lstsq(A,target.ravel(),rcond=None)[0];a,b,tx,ty=par;M=np.array([[a,-b],[b,a]])
            residual=float(np.sqrt(np.mean((source@M.T+np.array([tx,ty])-target)**2)))
            coords=nodes[['x0_mm','y0_mm']].to_numpy()*np.array([mx,-my]);pix=coords@M.T+np.array([tx,ty])
            mask=np.zeros(gray.shape,np.uint8)
            cv2.fillPoly(mask,list(np.round(pix[triangles]).astype(np.int32)),255)
            # Mask comparison in fitted core only; target dark fibers may widen the outline.
            support=cv2.dilate(mask,np.ones((9,9),np.uint8))>0;actual=(gray<62)&support
            intersection=np.sum(actual&(mask>0));union=np.sum(actual|(mask>0));iou=float(intersection/union)
            scores.append(dict(orbit=f'O{oi}',transform=name,marker_fit_rmse_px=residual,core_mask_iou=iou,fit_scale_px_per_native_mm=float(np.hypot(a,b)),matrix=M.tolist(),translation_px=[tx,ty],mx=mx,my=my,mask=mask))
    scores.sort(key=lambda s:s['core_mask_iou'],reverse=True)
    declared=next(s for s in scores if s['orbit']==c['orbit'])
    # Only use initial geometry, never final response.
    preview=bgr.copy();contours,_=cv2.findContours(declared['mask'],cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);cv2.drawContours(preview,contours,-1,(0,200,255),1)
    im=Image.fromarray(cv2.cvtColor(preview,cv2.COLOR_BGR2RGB));dr=ImageDraw.Draw(im);dr.rectangle((0,0,720,47),fill='white');dr.text((6,2),f'{c["case_id"]}: archive {c["orbit"]} / {declared["transform"]}',fill='black',font=FONT);dr.text((6,24),f'core silhouette IoU={declared["core_mask_iou"]:.2f}; initial fit only',fill='black',font=FONT)
    path=OUT/c['case_id']/'initial_FE_overlay.png';im.save(path)
    for s in scores:s.pop('mask')
    rows.append({'case_id':c['case_id'],'archive_orbit':c['orbit'],'best_initial_fit':scores[0],'declared_source_best_fit':declared,'candidate_fits':scores,'evidence_file':str(path),'limitations':['Fit is conditional on painted markers approximating native head centres; fibers, view tilt, and hidden grips prevent exact image segmentation.','Core appearance cannot identify shoulder-clamp side or swap-equivalent members uniquely. Whole specimen/BC registration remains conditional where multiple alternatives fit.']})
(OUT/'INITIAL_GEOMETRY_REGISTRATION.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
pd.DataFrame([dict(case_id=r['case_id'],archive_orbit=r['archive_orbit'],best_orbit=r['best_initial_fit']['orbit'],best_transform=r['best_initial_fit']['transform'],best_iou=r['best_initial_fit']['core_mask_iou'],declared_transform=r['declared_source_best_fit']['transform'],declared_iou=r['declared_source_best_fit']['core_mask_iou']) for r in rows]).to_csv(OUT/'INITIAL_GEOMETRY_REGISTRATION.csv',index=False)
print('initial registration complete')
