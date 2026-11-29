from pathlib import Path
import sys,json,hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study_config import OUT,DESIGNS,dump
from analyze_results import crossing_audit,draw,save
NAMES=['A_uniform','B_short_ends','C_short_middle','E_two_flip']
LABELS={'A_uniform':'Uniform spans\nRLRLR','B_short_ends':'Short end spans\nRLRLR','C_short_middle':'Short middle spans\nRLRLR','E_two_flip':'Two directions exchanged\nRRLLR'}
def energy(meta,t):
 h=meta['energy_histories'];out={}
 for k in ['ALLIE','ALLSE','ALLKE','ALLAE','ALLVD','ALLWK']:
  if k in h:
   a=np.array(h[k]);out[k]=np.interp(t,a[:,0],a[:,1])
 return out
def audit(name):
 f=OUT/'NativeData'/name;r=json.loads((f/'curve.json').read_text());meta=json.loads((f/'metadata.json').read_text());z=np.load(f/'fields.npz');t=np.array([v['time_s'] for v in r]);g=np.array([v['gaps_mm'] for v in r]);en=energy(meta,t)
 dt=np.diff(t);dg=np.diff(g,axis=0);ix=np.flatnonzero(np.max(abs(dg),axis=1)>.75)+1;groups=[]
 for i in ix:
  if groups and t[i]-t[groups[-1][-1]]<.16:groups[-1].append(int(i))
  else:groups.append([int(i)])
 ev=[]
 for group in groups:
  a=group[0]-1;b=group[-1];plus=min(b+2,len(r)-1);delta=g[b]-g[a];w=np.maximum(delta,0)
  ev.append(dict(before_frame=a,last_change_frame=b,after_frame=plus,time_window_s=[t[a],t[b]],U_window_mm=[r[a]['U_mm'],r[b]['U_mm']],
    delta_aperture_mm=delta,opening_participation=float(w.sum()**2/max(w@w,1e-30)),Q_motion_mm=np.array(r[b]['Q_displacement_mm'])-r[a]['Q_displacement_mm'],
    force_change_N=r[b]['P_N']-r[a]['P_N'],label='Observed rapid opening interval; not an equilibrium critical-point certificate.'))
 IE=np.abs(en['ALLIE']);mask=IE>.01*max(IE);hold=t>=12.;ratio=lambda k:np.abs(en[k])/np.maximum(IE,1e-30)
 final=r[-1];net=np.maximum(g[-1]-.3,0);cross=crossing_audit(z['X'],z['C'],z['U'][-1],DESIGNS[name][1]);pen=[v['min_COPEN_mm'] for v in r if v['min_COPEN_mm'] is not None]
 native=Path(meta['odb']);sta=native.with_suffix('.sta');success='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace')
 result=dict(completed=bool(meta['complete_time'] and success),frame_count=len(r),last_time_s=t[-1],final=final,final_net_opening_participation=float(net.sum()**2/max(net@net,1e-30)),
  events=ev,final_crossing_audit=cross,maximum_KE_IE_meaningful=float(max(ratio('ALLKE')[mask])),final_KE_IE=float(ratio('ALLKE')[-1]),maximum_AE_IE_meaningful=float(max(ratio('ALLAE')[mask])),
  final_hold_aperture_range_mm=np.ptp(g[hold],axis=0),minimum_COPEN_mm=min(pen) if pen else None,
  source_odb=str(native),source_odb_sha256=hashlib.sha256(native.read_bytes()).hexdigest() if success else None,
  fields_sha256=hashlib.sha256((f/'fields.npz').read_bytes()).hexdigest(),
  detection='Group consecutive saved changes >0.75mm in at least one mouth when their time separation is <0.16s; groups are descriptive. End-of-group+2 saved frames shown. Final state is at end of 3s hold.',
  limitations='Implicit QUASI-STATIC algorithm, not transient-fidelity dynamics. No full path mesh/rate convergence certificate. Contact penetration and hold residual motion reported separately. Unloaded coupling uses a separate analytic tangent of the same material mesh.')
 dump(f/'audit.json',result);return result,r,z,en
def main():
 available=[n for n in NAMES if (OUT/'NativeData'/n/'metadata.json').exists()];data={n:audit(n) for n in available};summary={n:v[0] for n,v in data.items()};dump(OUT/'native_summary.json',summary)
 fig,axs=plt.subplots(1,len(available),figsize=(3*len(available),6.3),squeeze=False)
 for ax,n in zip(axs[0],available):
  a,r,z,en=data[n];draw(ax,z,z['U'][-1],LABELS[n],
    'Final mouth distances S1 to S5 (mm)\n'+', '.join('%.1f'%x for x in a['final']['gaps_mm'])+'\nQ motion (%.2f, %.2f) mm'%tuple(a['final']['Q_displacement_mm']))
 fig.suptitle('Controlled layouts produce different held output shapes',fontsize=15,y=.99)
 fig.text(.5,.045,'Native Abaqus ODB: full exterior self-contact, same material and full end-face clamps; U = 14 mm followed by 3 s hold.',ha='center',fontsize=10)
 fig.text(.5,.015,'True X + u at scale 1. Colored lower/upper mouth nodes identify S1–S5. Star: fixed material point Q at initial (6.25, 19.85) mm.',ha='center',fontsize=9)
 fig.subplots_adjust(top=.85,bottom=.21,wspace=.06);save(fig,'05_Native_Held_Output_Shapes')
 # Every detected event has a true before and after section, with final hold.
 for n,(a,r,z,en) in data.items():
  frames=[(0,'Reference')]
  for i,e in enumerate(a['events']):frames.extend([(e['before_frame'],'Change %d before'%(i+1)),(e['after_frame'],'Change %d after'%(i+1))])
  frames.append((len(r)-1,'Final held shape'))
  fig,axs=plt.subplots(1,len(frames),figsize=(2.6*len(frames),6.4),squeeze=False)
  for ax,(i,label) in zip(axs[0],frames):
   draw(ax,z,z['U'][i],label,'S1–S5: '+', '.join('%.1f'%x for x in r[i]['gaps_mm'])+' mm\nFrame %d; t = %.4f s; U = %.3f mm'%(i,r[i]['time_s'],r[i]['U_mm']))
  fig.suptitle(LABELS[n].replace('\n',' | ')+' — actual ODB cross sections',fontsize=15,y=.99)
  fig.text(.5,.035,'Before/after labels mark observed rapid shape-change windows. They do not assert a static critical point or independently held intermediate states.',ha='center',fontsize=9)
  fig.subplots_adjust(top=.85,bottom=.20,wspace=.03);save(fig,'06_Native_Events_'+n)
 # Force is a locator in supporting data, with raw mouth histories and energy.
 fig,axs=plt.subplots(3,len(available),figsize=(3.4*len(available),8.2),squeeze=False)
 from plot_controls import COL
 for j,n in enumerate(available):
  a,r,z,en=data[n];U=np.array([v['U_mm'] for v in r]);t=np.array([v['time_s'] for v in r]);g=np.array([v['gaps_mm'] for v in r]);axs[0,j].plot(U,[v['P_N'] for v in r],color='#234e70',lw=1)
  for i in range(5):axs[1,j].plot(U,g[:,i],color=COL[i],label='S'+str(i+1),lw=1)
  IE=np.abs(en['ALLIE']);mask=IE>.01*max(IE);rr=np.full(len(IE),np.nan);rr[mask]=np.abs(en['ALLKE'][mask])/IE[mask]
  axs[2,j].semilogy(t,np.maximum(rr,1e-14),color='#234e70');axs[2,j].axvspan(12,15,color='#e0eadf',alpha=.6)
  axs[0,j].set_title(LABELS[n],fontsize=10)
  for k in range(3):axs[k,j].grid(alpha=.2);axs[k,j].set_xlabel('U (mm)' if k<2 else 'Time (s)')
  axs[0,j].set_ylabel('Compression reaction (N)');axs[1,j].set_ylabel('Mouth distance (mm)');axs[2,j].set_ylabel('|KE| / |IE|')
 axs[1,0].legend(fontsize=6,ncol=3);fig.tight_layout();save(fig,'07_Native_History_and_Energy')
 print(json.dumps({n:{'completed':a['completed'],'gaps':a['final']['gaps_mm'],'Q':a['final']['Q_displacement_mm'],'events':len(a['events']),'peakKEIE':a['maximum_KE_IE_meaningful'],'holdKEIE':a['final_KE_IE'],'nonlocal':a['final_crossing_audit']['nonlocal_crossing_count']} for n,a in summary.items()},indent=2))
if __name__=='__main__':main()
