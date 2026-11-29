from run_channel import *
from draw_channels import triplet

def continue_one(name):
 folder=ROOT/'Channels'/name;reg=json.loads((folder/'registration.json').read_text());p=reg['parameters'];m=SourceModel(p);tt=triplet(folder);initial=[np.load(folder/f'root_{i+1}.npz')['U'].ravel() for i,r in tt];U0=reg['compression'];results=[];failures=[]
 # Continuation is initialized independently at the certified reference.
 # No failed root or merged root is silently treated as a zero barrier.
 for factors in [[1.,1.005,1.01,1.015,1.02,1.025,1.03,1.04,1.05,1.06,1.08,1.10],[.995,.99,.98,.97]]:
  starts=[u.copy() for u in initial]
  for factor in factors:
   U=U0*factor;ch=Channel(m,reg['target_slit']-1,U);roots=[];new=[];reason=None
   for target_index,start in zip([0,1,0],starts):
    q=float(start[ch.up]-start[ch.lo]);u=start.copy()
    for it in range(24):
     u,r=ch.solve(q,u)
     if abs(r['Q'])<1e-9 and r['conditional_residual']<2e-7:break
     if not np.isfinite(r['relaxed_curvature']) or abs(r['relaxed_curvature'])<1e-10:break
     q-=np.clip(r['Q']/r['relaxed_curvature'],-.02*p['W'],.02*p['W'])
    r=certificate(m,u,r)
    if not r['stationary_verified'] or r['full_negative_directions']!=target_index or not r['conditional_positive_definite']:
     reason=f'Expected index {target_index}; found {r["full_negative_directions"]}, residual {r["full_residual"]:.3g}';break
    roots.append(r);new.append(u)
   if reason or len(roots)!=3 or not roots[0]['q']<roots[1]['q']<roots[2]['q']:
    failures.append(dict(strain=U/p['H'],reason=reason or 'Roots not distinct and ordered'));break
   results.append(dict(strain=U/p['H'],barrier_Nmm=roots[1]['energy']-roots[0]['energy'],release_Nmm=roots[0]['energy']-roots[2]['energy'],states=roots));starts=new
 results.sort(key=lambda v:v['strain']);dump(folder/'barrier_continuation.json',dict(points=results,unresolved=failures,interpretation='Certified stationary branches only. Unresolved endpoint is not a certified zero barrier.'))
 print(name,[(round(r['strain'],6),round(r['barrier_Nmm']*1e6,5)) for r in results],failures,flush=True)

if __name__=='__main__':continue_one(sys.argv[1])
