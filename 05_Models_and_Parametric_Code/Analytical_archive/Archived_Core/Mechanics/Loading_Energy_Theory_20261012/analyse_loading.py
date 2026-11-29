from pathlib import Path
import json,numpy as np
from scipy.integrate import cumulative_trapezoid
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'Geometry_Barrier_Revision_20261012'
out={}
for name in ['N2_event1_S1','N3_event1_S2','N4_event1_S3']:
 folder=OLD/'Channels'/name
 reg=json.loads((folder/'registration.json').read_text())
 points=json.loads((folder/'barrier_continuation.json').read_text())['points']
 points=sorted({r['strain']:r for r in points}.values(),key=lambda r:r['strain'])
 U=np.array([r['strain']*reg['parameters']['H'] for r in points]);B=np.array([r['barrier_Nmm'] for r in points]);dF=np.array([r['states'][1]['force']-r['states'][0]['force'] for r in points])
 integrated=B[0]+cumulative_trapezoid(dF,U,initial=0)
 fd=np.gradient(B,U,edge_order=2)
 fits=[]
 for count in [4,6,len(U)]:
  count=min(count,len(U));x=U[-count:];y=B[-count:]**(2/3)
  c=np.polyfit(x,y,1);pred=np.polyval(c,x);uc=-c[1]/c[0]
  fits.append(dict(point_count=count,Uc_mm=uc,critical_strain=uc/reg['parameters']['H'],R2=1-float(np.sum((y-pred)**2)/np.sum((y-y.mean())**2)),slope=c[0],intercept=c[1],admissible_extrapolation=bool(uc>U[-1] and c[0]<0)))
 out[name]=dict(points=points,parameters=reg['parameters'],U_mm=U.tolist(),barrier_Nmm=B.tolist(),force_difference_N=dF.tolist(),finite_difference_N=fd.tolist(),integrated_barrier_Nmm=integrated.tolist(),integral_max_abs_error_nJ=float(max(abs(integrated-B))*1e6),integral_error_over_barrier_span=float(max(abs(integrated-B))/np.ptp(B)),fold_diagnostic=fits,interpretation='Fold fits are same-data asymptotic diagnostics and extrapolations, not independently certified fold locations. Reaction differences are work-conjugate to positive compression.')
 print(name,'integral error nJ',out[name]['integral_max_abs_error_nJ'],'span fraction',out[name]['integral_error_over_barrier_span'],'fold estimates',[(r['point_count'],r['critical_strain'],r['R2']) for r in fits])
(ROOT/'loading_analysis.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
