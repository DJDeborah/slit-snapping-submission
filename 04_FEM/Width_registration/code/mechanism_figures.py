from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
OUT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025\low_damping_rr_rl_20260906');FIG=OUT/'figures'
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':180})
cases=[('RL_T6_B8_R_A050_MN','(0.6, 0.8): only slit 1'),('RL_T8_B4_R_A050_MN','(0.8, 0.4): two open, no reversal'),('RL_T8_B6_R_A050_MN','(0.8, 0.6): weak / gradual reversal'),('RL_T8_B8_R_A050_MN','(0.8, 0.8): strong reversal')]
fig,axs=plt.subplots(3,4,figsize=(15,9),constrained_layout=True)
for col,(job,title) in enumerate(cases):
    with (OUT/'extracted'/(job+'.csv')).open() as f:rows=list(csv.DictReader(f))
    d={k:np.array([float(r[k]) for r in rows]) for k in rows[0]}
    for j,c in [(1,'#1764a0'),(2,'#d99727')]:axs[0,col].plot(d['U'],d['A%d'%j],color=c,label='Slit '+str(j))
    axs[0,col].axhline(.05,ls=':',color='.5',lw=.8);axs[0,col].set(title=title,ylabel='Incremental aperture / slit depth')
    axs[1,col].plot(d['U'],d['x1'],color='#1764a0',label='Slit 1 x');axs[1,col].plot(d['U'],d['x2'],color='#d99727',label='Slit 2 x');axs[1,col].axhline(0,color='.5',ls=':');axs[1,col].set_ylabel('Mouth-center displacement x (mm)')
    axs[2,col].plot(d['U'],d['F'],color='#34495e',lw=1);axs[2,col].set_ylabel('Compression force (N)')
    for ax in axs[:,col]:ax.set_xlabel('Compression U (mm)');ax.grid(alpha=.15)
axs[0,0].legend();axs[1,0].legend();fig.suptitle('Two distinct questions: does slit 2 activate, and does its x reverse?\nSame RL core, same material and low-damping protocol; only upper/lower neck widths change.',fontsize=12)
fig.savefig(FIG/'F4_ACTIVATION_VS_REVERSAL.png');fig.savefig(FIG/'F4_ACTIVATION_VS_REVERSAL.svg');plt.close(fig)
fig,axs=plt.subplots(1,4,figsize=(12,6.5),constrained_layout=True)
for ax,(job,title) in zip(axs,cases):
    m=json.loads((OUT/'extracted'/(job+'.json')).read_text());s=json.loads((OUT/'extracted'/(job+'_shapes.json')).read_text())[-1];g=m['geometry'];ix={n:i for i,n in enumerate(g['labels'])};edges=np.array([[ix[a],ix[b]] for a,b in g['boundary']]);X=np.array(g['X']);x=np.array(s['pos'])
    ax.add_collection(LineCollection(X[edges],colors='#c0c7d0',lw=.8));ax.add_collection(LineCollection(x[edges],colors='#1764a0',lw=1.1));ax.autoscale();ax.set_aspect('equal');ax.set(title=title+'\nFinal recorded shape, U=%.2f'%s['U'],xlabel='x (mm)',ylabel='y (mm)')
fig.suptitle('Actual pretilted sections and computed final snapshots (deformation scale 1)\nGrey: archived reference geometry. Blue: FE shape. Slender necks change effective end restraint.',fontsize=11)
fig.savefig(FIG/'F5_ACTUAL_GEOMETRY.png');fig.savefig(FIG/'F5_ACTUAL_GEOMETRY.svg');plt.close(fig)

results=json.loads((OUT/'RESULTS.json').read_text());main=[r for r in results if r['alpha']==-.05 and r['job'].endswith('_MN')]
pairs={}
for r in main:pairs.setdefault((r['chirality'],r['top_ratio'],r['bottom_ratio']),{})[r['element']]=r
comparisons=[]
for key,v in sorted(pairs.items()):
    if len(v)!=2:continue
    r,f=v['CPS4R'],v['CPS4'];row=dict(chirality=key[0],top=key[1],bottom=key[2],class_R=r['class'],class_F=f['class'],order_R=r['opening_order'],order_F=f['opening_order'],class_agreement=r['class']==f['class'],order_agreement=r['opening_order']==f['opening_order'])
    for et,a in [('R',r),('F',f)]:row['Urev_'+et]=None if a['first_reversal'] is None else .5*(a['first_reversal']['Ulo']+a['first_reversal']['Uhi'])
    row['relative_threshold_difference']=None if not(row['Urev_R'] and row['Urev_F']) else (row['Urev_F']-row['Urev_R'])/row['Urev_R'];comparisons.append(row)
sensitivity=[]
for r in main:
    labels=[]
    for drop,dx in [(.02,.25),(.05,.5),(.10,1.)]:labels.append(any(e['force_drop_fraction']>drop and e['jump_x']>dx for j in [1,2] for e in r['x%d_crossings'%j]))
    sensitivity.append(dict(job=r['job'],reversal_labels=labels,consistent=len(set(labels))==1))
summary=dict(paired_comparisons=comparisons,event_threshold_sensitivity=sensitivity,main_completed=sum(r['complete'] for r in main),main_jobs=len(main),class_agreement=sum(r['class_agreement'] for r in comparisons),order_agreement=sum(r['order_agreement'] for r in comparisons),pairs=len(comparisons),criterion='Raw signed x reversal after |x|>0.5 mm and U>1, crossing confirmed beyond 0.05 mm. REV screen: local +/-0.2 mm U reaction window drop >5%; crossing displacement >0.5 mm. WEAK_REV retains crossings failing that strong screen (not called static by default). Sensitivity: 2%/0.25 mm and 10%/1 mm. Open A>=.05 persistent over 80% of next .1 s. These are coarse operational screens, not bifurcation eigenvalue criteria.')
(OUT/'PAIRED_AGREEMENT_AND_QA.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k not in ['paired_comparisons','event_threshold_sensitivity']},indent=2))
for z in comparisons:print(z)
