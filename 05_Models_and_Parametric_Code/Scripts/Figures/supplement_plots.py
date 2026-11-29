import runpy,sys,json,shutil
from pathlib import Path
P=Path(__file__).with_name('redraw_main.py')
globals().update(runpy.run_path(str(P),run_name='figure_helpers'))

for pi,pair in enumerate([['a'],['b'],['c'],['d']]):
 f=fig('Figure S16  Geometry and distinct event thresholds',7.6)
 for row,pk in enumerate(pair):
  s=D[D.panel==pk];r=s.iloc[0];y=.53
  a=ax(f,[.14,y,.78,.31],pk,f'{r.architecture}: vary {r.parameter} (mm)')
  for key,col,mk,lab in [('first_opening_U_mm',BLUE,'x','First opening'),('first_snap_U_mm',GOLD,'s','First snap'),('first_snap_back_U_mm',PURPLE,'o','First return')]:
   a.plot(s.parameter_value_mm,s[key],c=col,marker=mk,ms={'x':7,'s':8,'o':11}[mk],mfc='none',mew=1.6,zorder={'x':5,'s':4,'o':3}[mk],label=lab)
  a.set(xlabel=r.parameter+' (mm)',ylabel='Event $U$ (mm)');a.legend(loc='lower center',bbox_to_anchor=(.5,1.16),ncol=3,fontsize=10,handlelength=1.3)
  g=ax(f,[.10,.12,.25,.28])
  if pk=='a':
   a.set(xticks=[33.6,34.8,36])
   five_section(g,'RLRLR',35.2,59.2);dim(g,(-20,0),(-20,35.2),'$y_2$',(-6,0));g.set_xlim(-32,22)
   desc='Vary S2 height; all local laws fixed.\ny = [16, y2, 40, 59.2, 64] mm.'
  else:
   meshshape(g,r.architecture,8)
   if pk in ['b','c']:dim(g,(20,145),(28,145),'$w_T$',(14,0))
   else:dim(g,(7,25),(7,61.67),'$y_1$',(-9,0))
   g.set_xlim(-15,65);desc=('Vary the upper-neck width wT.\nLower neck wB = 8 mm.' if pk in ['b','c'] else 'Shift the lower-slit height y1.\nNeck widths and upper site stay fixed.')
  f.text(.40,.28,desc,fontsize=11)
 note(f,'Missing markers mean that the defined event was not found within the stroke.')
 save(f,f'FigureS16_{pi+1}',f'Panel ({pk}), {r.architecture}: vary {r.parameter}. Physical-parameter event thresholds redrawn from the existing 44-design parametric study. First opening, finite snap and tracked-point return retain their separate source definitions and search windows. A missing event is left missing. The reference section beneath the curve identifies the physical parameter; complete definitions and numerical values accompany the data. No new matching coefficient is used.','物理参数 → 各自判据下的event U；每条参数扫描给截面，缺失事件不填零。')

comparison=[]
for ar in ['RR','RL']:
 for w in [2,4,6,8]:
  for key in ['x1','x2','A1','A2','F']:
   r=rom[ar,w];d=fem[ar,w]
   rk='reaction_model' if key=='F' else key
   rv=float(np.interp(20,r.U,r[rk]))*(fscale[ar] if key=='F' else 1)
   fv=float(np.interp(20,d.U,d[key]))
   assert np.isfinite(rv) and np.isfinite(fv)
   comparison.append(dict(architecture=ar,wT_mm=w,wB_mm=8,U_mm=20,observable=key,ROM=rv,FEM=fv,signed_error=rv-fv))
comp=pd.DataFrame(comparison)
comp.to_csv(ROOT/'data/ROM_FEM_U20_comparison.csv',index=False)
assert len(comp)==40
for ar in ['RR','RL']:
 f=fig('Figure S19  '+ar+' geometry checks at U = 20 mm',8.7)
 for j,key in enumerate(['x1','x2','A1','A2']):
  row,col=divmod(j,2);a=ax(f,[.13+col*.48,.69-row*.31,.33,.20],chr(97+j),key)
  ss=comp[(comp.architecture==ar)&(comp.observable==key)].sort_values('wT_mm')
  assert list(ss.wT_mm)==[2,4,6,8] and np.isfinite(ss[['ROM','FEM']].values).all(),(ar,key)
  a.plot(ss.wT_mm,ss.ROM,c=BLUE,label='Model');a.plot(ss.wT_mm,ss.FEM,'o',c=GOLD,mfc='white',ms=7,ls='',label='FEM');a.set(xlabel='$w_T$ (mm)',ylabel=f'${key[0]}_{key[1]}$'+(' (mm)' if key.startswith('x') else ''),xticks=[2,4,6,8]);a.legend()
 for j,w in enumerate([2,4,6,8]):
  a=ax(f,[.06+j*.235,.075,.21,.18]);meshshape(a,ar,w);a.set_title(f'$w_T={w}$ mm',fontsize=10)
 note(f,'wB = 8 mm throughout. Circles are computed FEM points, not fitted curves.')
 save(f,'FigureS19_'+ar,f'Geometry dependence of {ar} at U = 20 mm. (a,b) Lower and upper mean-mouth translation. (c,d) Excess aperture. The native reference FEM outlines beneath the plots show all four upper-neck widths. Model curves are sampled at the same four geometries; FEM points use the same fixed node-pair observer and are interpolated in shortening at U = 20 mm. Family parameters stay fixed. These comparisons do not validate uncomputed event thresholds.','相同U、相同observer的四宽度点对点对照；下方列每个几何。')

f=fig('Figure S20  Contact release and dynamic energy',8.8)
for row,(d,lab,col) in enumerate([(keyfem,'12 s',GOLD),(ratefem,'24 s',PURPLE)]):
 a=ax(f,[.14,.68-row*.34,.34,.21],chr(97+2*row),lab+' contact history')
 for i in [1,2]:a.plot(d.U,d[f'contact{i}_norm'],c=[BLUE,PURPLE][i-1],label=f'S{i}')
 a.set(xlabel='$U$ (mm)',ylabel='Contact force norm (N)');a.legend()
 a=ax(f,[.62,.68-row*.34,.33,.21],chr(98+2*row),lab+' energy ratio');mask=(d.U>1)&(d.ALLIE.abs()>d.ALLIE.abs().max()*1e-5);a.plot(d.U[mask],(d.ALLKE.abs()/d.ALLIE.abs())[mask],c=col);a.set(xlabel='$U$ (mm)',ylabel='$KE/IE$')
states_below(f,[.12,.08,.78,.14],'RL',6.78125,recovery_paths[6.78125],[0,21.06,22.12],'Native FEM states',method='FEM')
note(f,'RL wT = 6.78125 mm, wB = 8 mm. One mesh; both runs completed.')
save(f,'FigureS20','Contact and energy diagnostics for the narrow-neck FEM check. (a,c) Norms of the two saved contact force vectors under 12-s and 24-s loading; these FEM resultants are not the reduced-model angular contact moments. (b,d) Kinetic/internal-energy ratios after U > 1 mm with a small-energy exclusion. Dynamic peaks remain appreciable and the force discrepancy persists on doubling the loading duration. Native FEM boundary states are shown below at the listed U. Loading plus hold lasted 13 s and 26 s. No mesh-convergence claim is made.','接触释放诊断与惯性能量并列；用速率检验解释对照范围，避免隐去动态振荡。')
(ROOT/'data/supplement_manifest.json').write_text(json.dumps(panels,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(P.with_name('supplement_plots.py'),ROOT/'code/supplement_plots.py')
