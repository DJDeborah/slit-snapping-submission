from ablation import *

def refine(model,z0,U0,chart,kind,slit):
 active=[i for i,c in enumerate(chart) if c=='C'];A=model.T[active];lb=model.m.lb[active];n=model.n
 seed=model.solve(z0,U0,chart)
 def residual(y):
  z=y[:n];U=y[-1];lm=y[n:-1];c,J,H=model.geo(z,U);E,g,He=model.energy(z)
  equilibrium=np.r_[g+J.T@lm[:2]+A.T@lm[2:],c,A@z-lb]
  if kind=='release':event=lm[2+active.index(slit)]
  elif kind=='contact':event=model.T[slit]@z-model.m.lb[slit]
  else:
   C=np.vstack([J,A]);Z=null_space(C);HL=He+np.einsum('k,kij->ij',lm[:2],H)
   event=np.linalg.eigvalsh(Z.T@HL@Z)[0]
  return np.r_[equilibrium,event]
 sol=root(residual,np.r_[seed['z'],seed['lm'],U0],tol=1e-10)
 err=float(max(abs(residual(sol.x))));U=float(sol.x[-1]);z=sol.x[:n]
 rr=model.solve(z,U,chart);packed=model.pack(rr)
 result={'kind':kind,'slit':None if slit is None else slit+1,'U_mm':U,'augmented_residual':err,'source':packed}
 if kind=='release':
  new=list(chart);new[slit]='O';new=''.join(new)
  r=model.solve(z,U,new);result['released_chart']=new;result['released_chart_lambda_min']=r['lambda_min'];result['released_chart_residual']=r['residual']
 if err>2e-8:result['accepted']=False
 else:result['accepted']=True
 return result

def process(file):
 d=json.loads(file.read_text());m=Reduced(d['case'],d['variant']);out=[]
 for tr in d['transitions']:
  lo,hi=tr['bracket_U_mm'];before=tr['chart_before'];after=tr['chart_after']
  releases=[i for i in range(2) if before[i]=='C' and after[i]=='O'];contacts=[i for i in range(2) if before[i]=='O' and after[i]=='C']
  if releases:kind='release';i=releases[0]
  elif contacts:kind='contact';i=contacts[0]
  else:kind='fold';i=None
  s=next(s for s in d['states'] if abs(s['U']-lo)<1e-8);z=m.P.T@np.array(s['q'])
  try:
   r=refine(m,z,lo,before,kind,i);r['sampling_bracket']=[lo,hi]
   if not (lo-.05 <= r['U_mm'] <= hi+.05):r['accepted']=False
   # Same-U stable candidate approached from the computed following branch.
   nxt=next(s for s in d['states'] if abs(s['U']-hi)<1e-8)
   land=m.solve(m.P.T@np.array(nxt['q']),r['U_mm'],after)
   r['target']=m.pack(land);r['target_valid']=m.valid(land)
   r['delta_x_mm']=(np.array(r['target']['x_mm'])-np.array(r['source']['x_mm'])).tolist()
   r['delta_energy']=r['target']['energy']-r['source']['energy']
   r['delta_theta']=(np.array(r['target']['theta'])-np.array(r['source']['theta'])).tolist()
   out.append(r)
  except Exception as exc:out.append({'kind':kind,'accepted':False,'error':repr(exc),'sampling_bracket':[lo,hi]})
 result={'case':d['case'],'variant':d['variant'],'events':out}
 (ROOT/'Data'/f'{d["case"]}_{d["variant"]}_events.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(d['case'],d['variant'],[(r['kind'],r.get('slit'),round(r.get('U_mm',-1),6),r['accepted']) for r in out],flush=True)
 return result

if __name__=='__main__':
 for file in sorted((ROOT/'Data').glob('*_h0.1.json')):process(file)
