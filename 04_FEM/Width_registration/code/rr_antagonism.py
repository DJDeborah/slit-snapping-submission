from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
OUT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025\low_damping_rr_rl_20260906');FIG=OUT/'figures'
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':180})
fig,axs=plt.subplots(2,3,figsize=(12,7),constrained_layout=True);summary=[]
for row,et in enumerate(['R','F']):
    job='RR_T2_B4_'+et+'_A050_MN';rows=list(csv.DictReader((OUT/'extracted'/(job+'.csv')).open()));d={k:np.array([float(r[k]) for r in rows]) for k in rows[0]};U=d['U']
    for j,c in [(1,'#1764a0'),(2,'#d99727')]:
        axs[row,0].plot(U,d['A%d'%j],color=c,label='Slit '+str(j));axs[row,1].plot(U,d['x%d'%j],color=c,label='Slit '+str(j))
    axs[row,0].axhline(.05,color='.5',lw=.7,ls=':');axs[row,1].axhline(0,color='.5',lw=.7,ls=':');axs[row,2].plot(U,d['F'],color='#177c76')
    title='CPS4R' if et=='R' else 'CPS4';axs[row,0].set(title=title+': sequential activation and reclosure',ylabel='Incremental aperture / slit depth');axs[row,1].set(title='Both mouth x retain positive sign',ylabel='Mouth-center displacement (mm)');axs[row,2].set(title='Reaction during the transition',ylabel='Compression force (N)')
    for ax in axs[row,:]:ax.set_xlabel('Compression U (mm)');ax.grid(alpha=.15)
    peak=int(np.argmax(d['A1']));closed=[i for i in range(peak+1,len(U)) if d['A1'][i]<.01 and np.mean(d['A1'][i:min(i+6,len(U))]<.01)>.8];reclose=closed[0] if closed else None
    derivative=np.diff(d['A2']);i=int(np.argmax(derivative))+1;umid=.5*(U[i-1]+U[i]);indices=np.arange(len(U));before=d['F'][(indices<i)&(U>=umid-.2)];after=d['F'][(indices>=i)&(U<=umid+.2)]
    summary.append(dict(job=job,A1_peak=float(d['A1'][peak]),A1_peak_U=float(U[peak]),A1_reclose_U=None if reclose is None else float(U[reclose]),A1_final=float(d['A1'][-1]),A2_final=float(d['A2'][-1]),largest_A2_step=float(derivative[i-1]),largest_A2_step_U=[float(U[i-1]),float(U[i])],local_force_drop_at_A2_step=float(np.max(before)-np.min(after)),x1_final=float(d['x1'][-1]),x2_final=float(d['x2'][-1]),slit1_contact_final=float(d['contact1_norm'][-1])))
axs[0,0].legend();axs[0,1].legend();fig.suptitle('RR (top,bottom)=(0.2,0.4): same-direction sequence with antagonistic reclosure\nThe second slit opens while the previously open slit recloses. This is not signed-x snap-back.',fontsize=12)
fig.savefig(FIG/'F6_RR_SEQUENCE_ANTAGONISM.png');fig.savefig(FIG/'F6_RR_SEQUENCE_ANTAGONISM.svg');plt.close(fig)
(OUT/'RR_ANTAGONISM.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))

job='RR_T2_B4_F_A050_MN';m=json.loads((OUT/'extracted'/(job+'.json')).read_text());ss=json.loads((OUT/'extracted'/(job+'_shapes.json')).read_text());g=m['geometry'];ix={n:i for i,n in enumerate(g['labels'])};edges=np.array([[ix[a],ix[b]] for a,b in g['boundary']]);X=np.array(g['X'])
targets=[summary[1]['A1_peak_U'],summary[1]['A1_reclose_U'],24.2];titles=['Slit 1 open','Slit 1 recloses / slit 2 open','Final two-mouth positive-x state']
fig,axs=plt.subplots(1,3,figsize=(9,6.5),constrained_layout=True)
for ax,Utarget,title in zip(axs,targets,titles):
    s=ss[-1] if Utarget==24.2 else min(ss,key=lambda z:abs(z['U']-Utarget));x=np.array(s['pos']);ax.add_collection(LineCollection(X[edges],colors='#c6cbd2',lw=.7));ax.add_collection(LineCollection(x[edges],colors='#177c76',lw=1.1));ax.autoscale();ax.set_aspect('equal');ax.set(title=title+'\nU=%.2f mm'%s['U'],xlabel='x (mm)',ylabel='y (mm)')
fig.suptitle('RR(0.2,0.4), CPS4: native FE configuration snapshots, displacement scale 1',fontsize=11)
fig.savefig(FIG/'F7_RR_ACTUAL_SEQUENCE.png');fig.savefig(FIG/'F7_RR_ACTUAL_SEQUENCE.svg');plt.close(fig)
