from analyse import *
out=[]
for c in ['RL_T8_B8','RR_T2_B4','EXP_RR_TrBc']:
 for v in VARIANTS:
  ev=[e for e in events(c,v) if e['kind']=='release' and e['slit']==2]
  if not ev:continue
  e=ev[0]
  if e['source']['chart']!='OC':continue
  model=Reduced(c,v);q=np.array(e['source']['q']);z=model.P.T@q;rr=model.solve(z,e['U_mm'],e['source']['chart'])
  _,J,H=model.geo(z,e['U_mm']);HL=model.energy(z)[2]+np.einsum('k,kij->ij',rr['lm'][:2],H)
  C=np.vstack([J,model.T]);D=np.vstack([np.zeros((2,2)),np.eye(2)])
  L=C.T@np.linalg.solve(C@C.T,D);Z=null_space(C);Hb=Z.T@HL@Z
  Q=L-Z@np.linalg.solve(Hb,Z.T@HL@L);Krel=Q.T@HL@Q;vals,vec=np.linalg.eigh(Krel);theta_mode=vec[:,0]
  if theta_mode[1]<0:theta_mode=-theta_mode
  mode=Q@theta_mode
  assert theta_mode[1]>0
  geoerr=np.max(abs(J@mode));axerr=np.max(abs(model.T@Q-np.eye(2)))
  out.append({'case':c,'variant':v,'U_mm':e['U_mm'],'internal_min_eigenvalue':float(np.linalg.eigvalsh(Hb)[0]),'K_rel_theta':Krel.tolist(),'eigenvalues':vals.tolist(),'opening_mode_ratio_theta1_over_theta2':float(theta_mode[0]/theta_mode[1]),'ratio_sign':'co-opening' if theta_mode[0]>0 else 'opposed opening','mode_q':(model.P@mode).tolist(),'theta_mode':theta_mode.tolist(),'closure_error':float(geoerr),'selector_error':float(axerr),'relative_energy_change':e['delta_energy']/e['source']['energy']})
(ROOT/'Data/relaxed_tangent_mechanism.json').write_text(json.dumps(out,indent=2))
for x in out:print(x['case'],x['variant'],'K',x['K_rel_theta'],'eigint',x['internal_min_eigenvalue'],'ratio',x['opening_mode_ratio_theta1_over_theta2'],'dE/E',x['relative_energy_change'])
fig,axs=plt.subplots(1,2,figsize=(8.2,3.55))
for ax,c,title in zip(axs,['RL_T8_B8','RR_T2_B4'],['a  RL co-opening escape','b  RR competitive escape']):
 r=next(x for x in out if x['case']==c and x['variant']=='full');K=np.array(r['K_rel_theta']);Q1,Q2=np.meshgrid(np.linspace(-.03,.03,151),np.linspace(0,.04,121));E=.5*(K[0,0]*Q1**2+2*K[0,1]*Q1*Q2+K[1,1]*Q2**2);E/=np.max(abs(E))
 im=ax.contourf(Q1,Q2,E,levels=np.linspace(-1,1,25),cmap='RdBu_r',vmin=-1,vmax=1);ax.contour(Q1,Q2,E,levels=[0],colors='.2',linewidths=.8)
 t=np.array(r['theta_mode']);end=t*(.027/t[1]);ax.annotate('',xy=end,xytext=(0,0),arrowprops={'arrowstyle':'->','lw':2,'color':'black'})
 ax.plot(0,0,'ko',ms=4);ax.set_title(title,loc='left',fontweight='bold',fontsize=10);ax.set_xlabel(r'$\delta\theta_1$ (rad)');ax.set_ylabel(r'$\delta\theta_2$ (rad)');ax.set_ylim(0,.04)
fig.subplots_adjust(wspace=.5,bottom=.18,top=.86,right=.86);cbax=fig.add_axes([.9,.23,.017,.5]);fig.colorbar(im,cax=cbax,label='Quadratic energy / panel maximum');save(fig,'Fig6_local_modes')
