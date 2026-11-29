from pathlib import Path
import ast,json,numpy as np,cv2
from PIL import Image,ImageDraw
R=Path('F:/CodexOutputs/对称破缺机制与实验边界20261024/ExperimentBC');E=Path('F:/CodexOutputs/五样件定量叠图/Experiment');O=Path('F:/CodexOutputs/五样件截面与Snap过程核查/Experiment');l=json.loads((O/'Data/Reviewed_Sequence_Ledger.json').read_text(encoding='utf-8'))['cases']
a=ast.parse((E/'Code/extract_visible_boundaries.py').read_text(encoding='utf-8-sig'));end=next(ast.literal_eval(n.value) for n in a.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ends' for t in n.targets));end.update({(f'IMG_{n}',0):[0,0,30,0,0,593] for n in range(4068,4073)});rows=[]
for (v,k),p in end.items():
 s=next(s for s in l[v]['stages'] if s['frame']==k);im=np.asarray(Image.open(s['evidence_crop']).convert('RGB'));H,W=im.shape[:2];qa=Image.fromarray(im.copy());d=ImageDraw.Draw(qa)
 for tag,yy,xlo,xhi in [('top',p[2]-5,190,550),('bottom',p[-1]+3,210,540)]:
  rr,gg,bb=[im[:,:,j].astype(float) for j in range(3)];m=(bb-rr>16)&(bb-gg>8)&(bb>65);m[:max(0,yy-18)]=False;m[min(H,yy+19):]=False;m[:,:xlo]=False;m[:,xhi:]=False;y,x=np.where(m)
  # A per-x median represents the actual coloured contact-edge mark, not specimen output.
  ux=np.unique(x);pts=np.array([[xx,np.median(y[x==xx])] for xx in ux]) if len(ux) else np.empty((0,2))
  if len(pts)>=100 and np.ptp(pts[:,0])>=150:
   coeff=np.polyfit(pts[:,0],pts[:,1],1);err=pts[:,1]-np.polyval(coeff,pts[:,0]);mad=np.median(abs(err-np.median(err)));good=abs(err-np.median(err))<max(2.,3*mad);pts=pts[good];coeff=np.polyfit(pts[:,0],pts[:,1],1);err=pts[:,1]-np.polyval(coeff,pts[:,0]);angle=float(np.degrees(np.arctan(coeff[0])));bound=float(np.degrees(np.arctan(4/max(np.ptp(pts[:,0]),1))))
   x1,x2=pts[:,0].min(),pts[:,0].max();d.line((x1,float(np.polyval(coeff,x1)),x2,float(np.polyval(coeff,x2))),fill='lime' if tag=='top' else 'red',width=3)
   row=dict(video=v,native_frame=k,edge=tag,edge_angle_source_image_clockwise_deg=angle,endpoint_2px_each_geometric_angle_bound_deg=bound,fit_y_at_crop_x350_px=float(np.polyval(coeff,350)),fit_slope=float(coeff[0]),fit_intercept=float(coeff[1]),n_x_samples=len(pts),x_span_px=float(np.ptp(pts[:,0])),fit_vertical_RMS_px=float(np.sqrt(np.mean(err**2))),source_points_crop_xy_px=pts.tolist(),source_image=s['full_original_decoded_frame'])
  else:row=dict(video=v,native_frame=k,edge=tag,edge_angle_source_image_clockwise_deg=None,n_x_samples=len(pts),note='insufficient_independent_blue_line_support: need100 distinctx samples and150px span')
  rows.append(row)
 d.rectangle((0,0,690,23),fill='white');d.text((6,5),f'{v} frame{k}: green top/red bottom metal edge mark, independent pixel fit',fill='black');qa.save(R/'QA'/f'{v}_{k}_Independent_Metal_Edge_Angle.png')
(R/'Data/Independent_Metal_Edge_Angles.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8');print([(x['video'],x['native_frame'],x['edge'],round(x['edge_angle_source_image_clockwise_deg'] or 0,2),x['n_x_samples']) for x in rows])

