from ablation import *
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from refine_events import process

CASES=['RL_T8_B8','RR_T8_B8','RR_T2_B4','EXP_RR_TcBr','EXP_RR_TrBc']
VARIANTS=['full','rotation_slaved','one_element','straight']
LABEL={'full':'Full curved carrier (29)','rotation_slaved':'Slaved midpoint rotation (26)','one_element':'One curved element (20)','straight':'Straight carrier (14)','full_noV':'Full, local V removed'}
COLOR={'full':'#176baf','rotation_slaved':'#9959ac','one_element':'#209d83','straight':'#d86827','full_noV':'#c6a33d'}
STYLE={'full':'-','rotation_slaved':'--','one_element':':','straight':'-.','full_noV':'--'}
ORIGINAL_FEMROOT=Path(r'H:/OneDriveTemp/D2/Research/slide6/2026-9-10/boundary_map_recheck/source_data/modern')
ORIGINAL_SHAPEROOT=Path(r'H:/OneDriveTemp/D2/Research/slide6/2026-10-3/Shape_Led_Manuscript_2026-10-06/Data/Native_RR_RL')
FEMROOT=ROOT/'Sources' if (ROOT/'Sources/RL_T8_B8_F_A050_MN.csv').exists() else ORIGINAL_FEMROOT
SHAPEROOT=ROOT/'Sources' if (ROOT/'Sources/RL_T8_B8_F_A050_MN_shapes.json').exists() else ORIGINAL_SHAPEROOT
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'legend.frameon':False,'pdf.fonttype':42,'svg.fonttype':'none','lines.linewidth':1.5})

def data(c,v):return json.loads((ROOT/'Data'/f'{c}_{v}_h0.1.json').read_text())
def events(c,v):return json.loads((ROOT/'Data'/f'{c}_{v}_events.json').read_text())['events']
def array(d,key):return np.array([s[key] for s in d['states']])
def path(c,v):
 d=data(c,v);m=Model(c);d0=[];g0=[]
 for e in events(c,v):
  if e['accepted'] and e['target_valid']:d['states'].extend([e['source'],e['target']])
 d['states'].sort(key=lambda s:s['U'])
 for i in range(2):
  a,b=f'R{2*i+1}',f'R{2*i+2}';s=f'S{i+1}m'
  g0.append(np.linalg.norm(m.initial[b]-m.initial[a])*m.S)
  d0.append(np.linalg.norm(m.ref[a]-m.ref[s])*m.S)
 U=array(d,'U');x=array(d,'x_mm');A=(array(d,'mouth_distance_mm')-g0)/d0
 return U,x,A
def fem(c,element='F'):
 return pd.read_csv(FEMROOT/f'{c}_{element}_A050_MN.csv').query('time <= 12.000001').drop_duplicates('U')
def crossing(U,y,threshold=.05):
 for j in range(1,len(U)-2):
  if y[j]>=threshold and y[j-1]<threshold and np.all(y[j:j+3]>=threshold):
   return float(U[j-1]+(U[j]-U[j-1])*(threshold-y[j-1])/(y[j]-y[j-1]))
 return None
def save(fig,name):
 fig.savefig(ROOT/'Figures'/f'{name}.png',dpi=260,bbox_inches='tight');fig.savefig(ROOT/'Figures'/f'{name}.pdf',bbox_inches='tight');fig.savefig(ROOT/'Figures'/f'{name}.svg',bbox_inches='tight');plt.close(fig)
def legend(fig,ncol=2):
 handles,labels=fig.axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,1.02),ncol=ncol,fontsize=8)
def finish(ax,xlabel='Shortening U (mm)'):
 ax.set_xlabel(xlabel);ax.grid(alpha=.12);ax.set_xlim(0,20)

def provenance():
 ledger=[]
 sources=[ORIGINAL_SOURCE/'portable_model.py',ORIGINAL_SOURCE.parent/'coefficient_ledger.csv']
 sources += [ORIGINAL_SOURCE/f'{c}_model.json' for c in CASES]
 sources += [ORIGINAL_SOURCE/f'{c}_events_archived.json' for c in CASES]
 sources += [ORIGINAL_SOURCE.parents[1]/'Manuscript_Source/Pure_Derivation.md',ORIGINAL_SOURCE.parents[1]/'Significance_Revision_2026-09-21/Source/revised_sections.md',Path(r'H:/OneDriveTemp/D2/Research/slide6/2026-7-16/08_two_slit_beam_bending_bifurcation_20260718/RESULTS_SUMMARY_中文.md')]
 for c in CASES[:3]:
  sources += [ORIGINAL_FEMROOT/f'{c}_{el}_A050_MN.{ext}' for el in ['F','R'] for ext in ['csv','json']]
 sources += [ORIGINAL_SHAPEROOT/'RL_T8_B8_F_A050_MN_shapes.json']
 for p in sources:
  if not p.exists():continue
  dest=ROOT/'Sources'/p.name;shutil.copy2(p,dest)
  ledger.append({'source':str(p),'copy':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 (ROOT/'Sources/provenance.json').write_text(json.dumps(ledger,indent=2),encoding='utf8')

def audit():
 rng=np.random.default_rng(4021);out={};checks=[]
 for v in VARIANTS:
  m=Reduced('RL_T8_B8',v);z=rng.normal(0,.01,m.n);h=1e-6
  E,g,H=m.energy(z);c,J,Hc=m.geo(z,4.)
  gf=np.array([(m.energy(z+np.eye(m.n)[j]*h)[0]-m.energy(z-np.eye(m.n)[j]*h)[0])/(2*h) for j in range(m.n)])
  Hf=np.column_stack([(m.energy(z+np.eye(m.n)[j]*h)[1]-m.energy(z-np.eye(m.n)[j]*h)[1])/(2*h) for j in range(m.n)])
  Jf=np.column_stack([(m.geo(z+np.eye(m.n)[j]*h,4.)[0]-m.geo(z-np.eye(m.n)[j]*h,4.)[0])/(2*h) for j in range(m.n)])
  Hcf=np.stack([(m.geo(z+np.eye(m.n)[j]*h,4.)[1]-m.geo(z-np.eye(m.n)[j]*h,4.)[1])/(2*h) for j in range(m.n)],axis=-1)
  out[v]={'n':m.n,'RP':float(np.max(abs(m.R@m.P))) if m.R.size else 0,'orthogonal':float(np.max(abs(m.P.T@m.P-np.eye(m.n)))),'energy_gradient_abs_error':float(np.max(abs(g-gf))),'energy_hessian_abs_error':float(np.max(abs(H-Hf))),'closure_jacobian_abs_error':float(np.max(abs(J-Jf))),'closure_hessian_abs_error':float(np.max(abs(Hc-Hcf)))}
  assert max(out[v][k] for k in out[v] if k!='n')<1e-7
 # Prove the one-element restriction by evaluating independent global/half fields.
 def phi(t,a,b,be):return a*(1-4*t+3*t*t)+b*(-2*t+3*t*t)+be*6*t*(1-t)
 err=[];energyerr=[]
 for _ in range(100):
  a,b,be=rng.normal(size=3);mid=phi(.5,a,b,be)
  ba=be-.25*(b-a);bb=be+.25*(b-a)
  t=np.linspace(0,1,43)
  err.extend(abs(phi(t/2,a,b,be)-phi(t,a,mid,ba)))
  err.extend(abs(phi(.5+t/2,a,b,be)-phi(t,mid,b,bb)))
  bend=lambda a,b,be:(b-a)**2+12*(be-(a+b)/2)**2
  energyerr.append(abs(bend(a,b,be)-2*(bend(a,mid,ba)+bend(mid,b,bb))))
 out['global_quadratic_identity']={'max_angle_error':max(err),'max_bending_integral_error':max(energyerr)}
 assert max(err)<1e-12 and max(energyerr)<1e-10
 # Compare step checks on common U samples outside 0.15 mm of all screened events.
 steps=[]
 for f in (ROOT/'Data').glob('*_h0.05.json'):
  dd=json.loads(f.read_text());coarse=data(dd['case'],dd['variant']);a=array(coarse,'U');x=array(coarse,'x_mm');fine=array(dd,'x_mm')[::2]
  mask=np.ones(len(a),bool)
  for tr in coarse['transitions']+dd['transitions']:
   mask &= abs(a-np.mean(tr['bracket_U_mm']))>.15
  steps.append({'case':dd['case'],'variant':dd['variant'],'max_common_U_x_error_away_from_events_mm':float(np.max(abs(x[mask]-fine[mask]))),'n_samples':int(mask.sum()),'note':'0.15 mm event neighborhoods excluded; local landing can differ within the close pair of early RL events.'})
 out['step_checks']=steps
 out['state_checks']={'paths':0,'states':0,'max_KKT_residual':0,'minimum_eigenvalue':1,'minimum_gap':1,'minimum_contact_resistance':1}
 for f in (ROOT/'Data').glob('*_h*.json'):
  d=json.loads(f.read_text());assert d['status']=='complete';o=out['state_checks'];o['paths']+=1;o['states']+=len(d['states'])
  for s in d['states']:
   o['max_KKT_residual']=max(o['max_KKT_residual'],s['residual']);o['minimum_eigenvalue']=min(o['minimum_eigenvalue'],s['lambda_min']);o['minimum_gap']=min(o['minimum_gap'],min(s['gaps_rad']));o['minimum_contact_resistance']=min(o['minimum_contact_resistance'],min(s['contact_resistance']))
 (ROOT/'QA/numerical_audit.json').write_text(json.dumps(out,indent=2))

def metrics():
 rows=[];markers=[];erows=[]
 for c in CASES:
  for v in VARIANTS+(['full_noV'] if (ROOT/'Data'/f'{c}_full_noV_h0.1.json').exists() else []):
   for e in events(c,v):
    erows.append({'case':c,'variant':v,'kind':e['kind'],'slit':e['slit'],'U_mm':e['U_mm'],'source_chart':e['source']['chart'],'target_chart':e['target']['chart'],'source_eigenvalue':e['source']['lambda_min'],'released_eigenvalue':e.get('released_chart_lambda_min'),'delta_x1_mm':e['delta_x_mm'][0],'delta_x2_mm':e['delta_x_mm'][1],'delta_theta1_rad':e['delta_theta'][0],'delta_theta2_rad':e['delta_theta'][1],'delta_energy_model_units':e['delta_energy'],'target_valid':e['target_valid'],'accepted':e['accepted']})
  if c not in CASES[:3]:continue
  f=fem(c);U=f.U.to_numpy();mask0=(U>=0)&(U<=20);mask=mask0&(f.ALLKE.to_numpy()/np.maximum(f.ALLIE.to_numpy(),1e-12)<=.001)
  threshold_markers=[]
  for threshold in [.02,.05,.1]:
   for el in ['F','R']:
    fe=fem(c,el)
    for i in range(2):
     u=crossing(fe.U.to_numpy(),fe[f'A{i+1}'].to_numpy(),threshold)
     indices=[j for j in range(1,len(fe)-2) if fe[f'A{i+1}'].iloc[j-1]<threshold and np.all(fe[f'A{i+1}'].iloc[j:j+3]>=threshold)]
     lo=float(fe.U.iloc[indices[0]-1]) if indices else None;hi=float(fe.U.iloc[indices[0]]) if indices else None
     markers.append({'case':c,'model':f'CPS4{ "R" if el=="R" else ""}','slit':i+1,'threshold':threshold,'U_mm':u,'native_lower_U_mm':lo,'native_upper_U_mm':hi})
     if el=='F' and threshold==.05 and u is not None:threshold_markers.append(u)
   for v in VARIANTS:
    uu,xx,aa=path(c,v)
    for i in range(2):markers.append({'case':c,'model':v,'slit':i+1,'threshold':threshold,'U_mm':crossing(uu,aa[:,i],threshold)})
  for v in VARIANTS:
   for e in events(c,v):
    if e['kind']!='contact':threshold_markers.append(e['U_mm'])
  for u in threshold_markers:mask &= abs(U-u)>.4
  for v in VARIANTS:
   uu,x,a=path(c,v)
   for i in range(2):
    error=np.interp(U,uu,x[:,i])-f[f'x{i+1}'].to_numpy()
    rows.append({'case':c,'variant':v,'slit':i+1,'rmse_all_native_frames_0_20_mm':float(np.sqrt(np.mean(error[mask0]**2))),'rmse_common_stable_frames_0_20_mm':float(np.sqrt(np.mean(error[mask]**2))),'n_all':int(mask0.sum()),'n_stable':int(mask.sum())})
 pd.DataFrame(rows).to_csv(ROOT/'Data/FEM_mouth_errors.csv',index=False)
 pd.DataFrame(markers).to_csv(ROOT/'Data/visible_opening_markers.csv',index=False)
 pd.DataFrame(erows).to_csv(ROOT/'Data/critical_events.csv',index=False)
 print(pd.DataFrame(rows).to_string(index=False))
 print(pd.DataFrame(markers).query('threshold==0.05').to_string(index=False))

def response(c,name):
 fig,axs=plt.subplots(2,2,figsize=(8.2,5.25),sharex=True);f=fem(c)
 for i in range(2):
  ax=axs[0,i];ax.plot(f.U,f[f'x{i+1}'],color='.16',lw=2,label='FEM CPS4')
  for v in VARIANTS:
   u,x,a=path(c,v);ax.plot(u,x[:,i],STYLE[v],color=COLOR[v],label=LABEL[v],lw=1.6)
   axs[1,i].plot(u,a[:,i],STYLE[v],color=COLOR[v],lw=1.6)
  axs[1,i].plot(f.U,f[f'A{i+1}'],color='.16',lw=2)
  ax.set_ylabel(f'Mouth displacement $x_{i+1}$ (mm)');axs[1,i].set_ylabel(f'Excess aperture $A_{i+1}$')
  ax.set_title(('a  Lower slit' if i==0 else 'b  Upper slit'),loc='left',fontweight='bold');axs[1,i].set_title(('c  Lower aperture' if i==0 else 'd  Upper aperture'),loc='left',fontweight='bold')
  axs[1,i].axhline(.05,color='.5',lw=.7,ls=':')
 for ax in axs.flat:finish(ax)
 fig.subplots_adjust(top=.81,hspace=.32,wspace=.32);legend(fig);save(fig,name)

def shapes():
 c='RL_T8_B8';d=json.loads((FEMROOT/f'{c}_F_A050_MN.json').read_text());ss=json.loads((SHAPEROOT/f'{c}_F_A050_MN_shapes.json').read_text());lookup={v:i for i,v in enumerate(d['geometry']['labels'])};segments=np.array([[lookup[a],lookup[b]] for a,b in d['geometry']['boundary']])
 selected=[min(ss,key=lambda s:abs(s['U']-u)) for u in [0,6,10,14]]
 fig,axs=plt.subplots(1,4,figsize=(8.2,5.5),sharey=True)
 shapeledger=[]
 for ax,s in zip(axs,selected):
  pos=np.array(s['pos']);ax.add_collection(LineCollection(pos[segments],color='.55',linewidth=.6))
  for v in ['full','one_element','straight']:
   model=Reduced(c,v);dd=data(c,v);base=min(dd['states'],key=lambda r:abs(r['U']-s['U']));rr=model.solve(model.P.T@base['q'],s['U'],base['chart']);assert model.valid(rr)
   coords,_,_,records=model.m.fields(model.P@rr['z'],npts=35,plot=True)
   for e in range(12):
    ii=[j for j,r in enumerate(records) if r['element']==e]
    if ii:ax.plot(coords[ii,0],coords[ii,1],STYLE[v],color=COLOR[v],lw=1.4,label=LABEL[v] if e==0 else None)
   shapeledger.append({'variant':v,'FEM_frame':s['frame'],'U_mm':s['U'],'q':(model.P@rr['z']).tolist()})
  ax.set_title(f"U = {s['U']:.2f} mm",fontweight='bold',fontsize=10);ax.set_xlabel('x (mm)');ax.set_aspect('equal');ax.autoscale();ax.set_xlim(-2,65);ax.set_xticks([0,30,60]);ax.grid(alpha=.1)
 axs[0].set_ylabel('y (mm)');axs[0].set_ylim(-2,175)
 fig.subplots_adjust(wspace=.2,top=.89,bottom=.16);handles,labels=axs[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,fontsize=8);save(fig,'Fig1_RL_shapes')
 (ROOT/'Data/shape_states.json').write_text(json.dumps(shapeledger,indent=2))

def boundary():
 fig,axs=plt.subplots(2,2,figsize=(8.2,5.0),sharex=True)
 for j,c in enumerate(['EXP_RR_TcBr','EXP_RR_TrBc']):
  for v in VARIANTS:
   u,x,a=path(c,v)
   axs[0,j].plot(u,a[:,0],STYLE[v],color=COLOR[v],label=LABEL[v]);axs[1,j].plot(u,a[:,1],STYLE[v],color=COLOR[v])
  axs[0,j].set_title(('a  Top c / bottom r' if j==0 else 'b  Top r / bottom c'),loc='left',fontweight='bold')
 for i in range(2):
  for j in range(2):finish(axs[i,j]);axs[i,j].set_ylabel(f'Excess aperture $A_{i+1}$')
 fig.subplots_adjust(top=.8,wspace=.32,hspace=.27);legend(fig);save(fig,'Fig4_boundary_paths')

def thresholds():
 fig,axs=plt.subplots(1,2,figsize=(8.2,3.5));dd=pd.read_csv(ROOT/'Data/critical_events.csv');mk=pd.read_csv(ROOT/'Data/visible_opening_markers.csv')
 for j,c in enumerate(['RL_T8_B8','RR_T2_B4']):
  ax=axs[j];fe=mk[(mk.case==c)&(mk.model=='CPS4')&(mk.slit==2)&(mk.threshold==.05)].U_mm.iloc[0]
  ax.axvline(fe,color='.2',lw=1.1,label='FEM A2 = 0.05')
  for i,v in enumerate(VARIANTS):
   row=dd[(dd.case==c)&(dd.variant==v)&(dd.kind=='release')&(dd.slit==2)]
   if len(row):
    u=row.U_mm.iloc[0];ax.plot(u,i,'o',color=COLOR[v],ms=7);ax.text(u+.12,i+.12,f'{u:.3f}',fontsize=8,color=COLOR[v])
   else:ax.annotate('No switch by 24.2 mm',xy=(.96,i),xycoords=('axes fraction','data'),ha='right',fontsize=8,color=COLOR[v])
  ax.set_yticks(range(4),['Full','Slaved rotation','One curved element','Straight carrier']);ax.invert_yaxis();ax.set_ylim(3.45,-.5);ax.set_xlabel('Upper release U (mm)');ax.grid(axis='x',alpha=.15);ax.set_title('a  RL lateral snap-back' if j==0 else 'b  RR competitive switch',loc='left',fontweight='bold',fontsize=10)
  ax.set_xlim((8.3,13.5) if j==0 else (5.2,9.2))
 fig.subplots_adjust(wspace=.65,bottom=.18,top=.88);save(fig,'Fig5_thresholds')

if __name__=='__main__':
 for f in (ROOT/'Data').glob('*full_noV_h0.1.json'):process(f)
 provenance();audit();metrics();shapes();response('RL_T8_B8','Fig2_RL_response');response('RR_T2_B4','Fig3_RR_switch');boundary();thresholds()
