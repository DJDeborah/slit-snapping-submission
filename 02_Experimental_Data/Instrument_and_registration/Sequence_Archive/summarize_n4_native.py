from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent;out=root/'FEM_N4'
rows=list(csv.DictReader((out/'N4_NATIVE_LIP_HISTORY.csv').open()))
reg=json.loads((out/'N4_NATIVE_NODE_REGISTRATION.json').read_text())['cases']
thresholds=[.05,.1,.25,.5];events=[];summ=[]
fig,axes=plt.subplots(6,3,figsize=(13,17),sharex=True)
colors=['#cc4b37','#2774a5','#4b985a','#9c6ec2']
for ci,r in enumerate(reg):
 a=[x for x in rows if x['case_id']==r['case_id']];U=np.array([float(x['compression_native_mm']) for x in a]);ax=axes.flat[ci]
 bythreshold={}
 for threshold in thresholds:
  picks=[]
  for sid in range(1,5):
   # Developed normal aperture also needs positive relative lip rotation; distance alone can count tangential shear.
   gap=np.array([float(x['S%d_mean_lip_normal_increment_native_mm'%sid]) for x in a]);angle=np.array([float(x['S%d_theta_relative_rad'%sid]) for x in a]);mask=(gap>=threshold)&(angle>0)
   active=False
   for fi in range(len(a)-2):
    if not active and all(mask[fi:fi+3]):
     events.append(dict(case_id=r['case_id'],job=r['job'],threshold_native_mm=threshold,sid=sid,event='developed_aperture_proxy',frame_lo=max(0,fi-1),frame_hi=fi,U_lo_native_mm=U[max(0,fi-1)],U_hi_native_mm=U[fi],angle_rad=angle[fi],normal_gap_increment_mm=gap[fi]))
     picks.append((fi,sid));active=True
    elif active and all(~mask[fi:fi+3]):
     events.append(dict(case_id=r['case_id'],job=r['job'],threshold_native_mm=threshold,sid=sid,event='falls_below_developed_proxy',frame_lo=max(0,fi-1),frame_hi=fi,U_lo_native_mm=U[max(0,fi-1)],U_hi_native_mm=U[fi],angle_rad=angle[fi],normal_gap_increment_mm=gap[fi]));active=False
  grouped=[]
  for fi in sorted(set(x[0] for x in picks)):
   grouped.append('{' + ','.join('S'+str(s) for f,s in picks if f==fi) + '}')
  bythreshold[str(threshold)]=' → '.join(grouped) if grouped else 'No crossing'
 for sid in range(1,5):
  gap=[float(x['S%d_mean_lip_normal_increment_native_mm'%sid]) for x in a];ax.plot(U,gap,color=colors[sid-1],label='S'+str(sid),lw=1.5)
 ax.axhline(.1,color='gray',ls=':',lw=.7);ax.set_title(r['job'],fontsize=9);ax.grid(alpha=.18)
 if ci%3==0:ax.set_ylabel('Normal mouth increment (native mm)',fontsize=8)
 if ci>=15:ax.set_xlabel('Compression (native mm)')
 summ.append(dict(case_id=r['case_id'],job=r['job'],source_only=True,sequence_by_threshold=bythreshold,notes='Normal-gap and positive-angle proxy, 3-frame persistence. Initial source-video registration unresolved; thresholds are not experimental or equilibrium critical displacements.'))
axes[0,0].legend(fontsize=8,ncol=4);fig.suptitle('18 archived N4 FEM paths: actual registered mouth nodes, not painted-head transport',fontsize=13);fig.tight_layout(rect=(0,0,1,.976));fig.savefig(out/'N4_NATIVE_MOUTH_PATHS.png',dpi=150);plt.close(fig)
keys=list(events[0]);f=(out/'N4_NATIVE_APERTURE_EVENTS.csv').open('w',newline='');w=csv.DictWriter(f,keys);w.writeheader();w.writerows(events);f.close()
(out/'N4_NATIVE_SEQUENCE_SUMMARY.json').write_text(json.dumps({'cases':summ,'thresholds_native_mm':thresholds,'method':'Normal aperture increment ≥ threshold AND positive chirality-signed relative lip angle for 3 frames. Same-frame onset is grouped; recorded finite frames do not resolve sub-frame order.','limitations':'Read-only dynamic ODB paths; no equilibrium tangent or quasistatic-energy certification in this extraction.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([dict(case_id=x['case_id'],seq=x['sequence_by_threshold']['0.1']) for x in summ],ensure_ascii=False))
