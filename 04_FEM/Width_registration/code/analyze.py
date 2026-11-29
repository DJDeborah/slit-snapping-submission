"""Declared coarse event metrics and paired comparisons; no fitted material parameters."""
from pathlib import Path
import csv,json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025\low_damping_rr_rl_20260906')
FIG=OUT/'figures';FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':170})
def read(path):
    with path.open() as f:r=list(csv.DictReader(f))
    return {k:np.array([float(a[k]) for a in r]) for k in r[0]} if r else {}
def analyze(meta,d):
    result=dict(meta);U=d['U'];t=d['time'];load=t<=12.00001;tail=t>=t[-1]-.5
    result.update(last_U=float(U[-1]),frames=len(U),tail_frames=int(tail.sum()),tail_duration=float(np.ptp(t[tail])),complete=bool(meta['completed'] and t[-1]>=12.999),tail_KE_IE=float(np.median(d['ALLKE'][tail]/np.maximum(abs(d['ALLIE'][tail]),1e-12))),max_AE_IE=float(np.max(abs(d['ALLAE'][U>1])/np.maximum(abs(d['ALLIE'][U>1]),1e-12))))
    openings=[]
    for j in [1,2]:
        x=d['x%d'%j];A=d['A%d'%j];armed=False;sign=0;crossings=[]
        for i in range(1,len(U)):
            if not armed:
                if U[i]>1 and abs(x[i])>.5:armed=True;sign=np.sign(x[i])
                continue
            if x[i]*sign<-.05:
                idx=i-1
                while idx>0 and np.sign(x[idx])!=sign:idx-=1
                mid=.5*(U[idx]+U[i]);before=(np.arange(len(U))<i)&(U>=mid-.2);after=(np.arange(len(U))>=i)&(U<=mid+.2)
                fp=float(np.max(d['F'][before])) if before.any() else float('nan');fm=float(np.min(d['F'][after])) if after.any() else float('nan')
                crossings.append(dict(i=i,Ulo=float(U[idx]),Uhi=float(U[i]),time=float(t[i]),from_sign=int(sign),force_drop=fp-fm,force_drop_fraction=(fp-fm)/max(abs(fp),1e-12),jump_x=float(abs(x[i]-x[idx]))));sign=-sign
        result['x%d_crossings'%j]=crossings
        result['x%d_first_sign_crossing'%j]=crossings[0] if crossings else None
        # No claim that every zero crossing is an independent snap event.
        credible=[e for e in crossings if e['force_drop_fraction']>.05 and e['jump_x']>.5]
        result['x%d_first_reversal'%j]=credible[0] if credible else None
        result['x%d_tail_median'%j]=float(np.median(x[tail]));result['x%d_tail_range'%j]=float(np.ptp(x[tail])) if tail.sum()>=3 else float('nan')
        op=None
        for i in np.flatnonzero((A>=.05)&load):
            forward=(t>=t[i])&(t<=t[i]+.1)
            if forward.sum()>=3 and np.mean(A[forward]>=.05)>=.8:
                op=dict(U=float(U[i]),i=int(i));break
        openings.append(op);result['S%d_open'%j]=op
        result['A%d_tail'%j]=float(np.median(A[tail]));result['A%d_max'%j]=float(np.max(A));result['A%d_final_contact'%j]=float(np.median(d['contact%d_norm'%j][tail]))
    if all(z is not None for z in openings):
        delta=openings[1]['U']-openings[0]['U'];order='1~2' if abs(delta)<.2 else ('1>2' if delta>0 else '2>1')
    else:delta=None;order='1 only' if openings[0] else ('2 only' if openings[1] else 'none')
    result['opening_order']=order;result['opening_separation']=delta
    allrev=[result['x%d_first_reversal'%j] for j in [1,2] if result['x%d_first_reversal'%j]]
    result['first_reversal']=min(allrev,key=lambda e:e['time']) if allrev else None
    rawrev=[e for j in [1,2] for e in result['x%d_crossings'%j]]
    result['first_sign_crossing']=min(rawrev,key=lambda e:e['time']) if rawrev else None
    result['class']='REV' if allrev else ('WEAK_REV' if rawrev else ('OPEN2' if all(z for z in openings) else ('OPEN1' if any(openings) else 'NOOPEN')))
    if not result['complete']:result['class']='INCOMPLETE'
    tt=meta['top_ratio'];bb=meta['bottom_ratio'];result['neck_contrast']=(tt**3-bb**3)/(tt**3+bb**3);result['neck_compliance_proxy']=tt**-3+bb**-3
    return result
results=[];data={}
for p in sorted((OUT/'extracted').glob('*.json')):
    if p.name.endswith('_shapes.json'):continue
    try:m=json.loads(p.read_text());d=read(p.with_suffix('.csv'))
    except Exception:continue
    if not d:continue
    r=analyze(m['meta'],d);results.append(r);data[r['job']]=d
(OUT/'RESULTS.json').write_text(json.dumps(results,indent=2,allow_nan=True))
fields=['job','chirality','top_ratio','bottom_ratio','element','alpha','complete','last_U','class','opening_order','opening_separation','neck_contrast','neck_compliance_proxy','x1_tail_median','x2_tail_median','x1_tail_range','x2_tail_range','tail_KE_IE','max_AE_IE']
flat=[]
for r in results:
    z={k:r.get(k) for k in fields};z['reversal_Ulo']=r['first_reversal']['Ulo'] if r['first_reversal'] else None;z['reversal_Uhi']=r['first_reversal']['Uhi'] if r['first_reversal'] else None
    z['first_sign_crossing_Ulo']=r['first_sign_crossing']['Ulo'] if r['first_sign_crossing'] else None
    z['first_sign_crossing_Uhi']=r['first_sign_crossing']['Uhi'] if r['first_sign_crossing'] else None
    for j in [1,2]:z['S%d_open_U'%j]=r['S%d_open'%j]['U'] if r['S%d_open'%j] else None
    flat.append(z)
if flat:
    with (OUT/'EVENT_TABLE.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
main=[r for r in results if r['alpha']==-.05 and r['job'].endswith('_MN')]
pairs=[(.8,.8),(.6,.6),(.4,.4),(1.,1.),(.8,.6),(.6,.8),(.8,.4),(.4,.8),(.2,.4),(.4,.2),(.2,.8),(.8,.2)]
fig,axs=plt.subplots(3,4,figsize=(14,10),constrained_layout=True)
for ax,(a,b) in zip(axs.flat,pairs):
    for r in main:
        if r['top_ratio']!=a or r['bottom_ratio']!=b:continue
        d=data[r['job']];ax.plot(d['U'],d['x2'],color='#b8443f' if r['chirality']=='RL' else '#177c76',ls='-' if r['element']=='CPS4R' else '--',lw=1.3,label=r['chirality']+' / '+r['element'])
    ax.axhline(0,color='.5',lw=.6,ls=':');ax.set(title='Top %.1f / bottom %.1f'%(a,b),xlabel='Compression U (mm)',ylabel='Slit 2 x (mm)',xlim=(0,24.5));ax.grid(alpha=.15)
axs[0,0].legend(fontsize=7);fig.suptitle('Paired RR/RL samples: lower HHT damping, same loading and contact settings\nSolid: CPS4R; dashed: CPS4. Raw ring-down retained; zero crossings are not counted as separate slit events.',fontsize=12)
fig.savefig(FIG/'F1_PAIRED_X_TRENDS.png');fig.savefig(FIG/'F1_PAIRED_X_TRENDS.svg');plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(10,8),constrained_layout=True)
colors={'REV':'#b8443f','WEAK_REV':'#9265ae','OPEN2':'#d99727','OPEN1':'#177c76','NOOPEN':'#999999','INCOMPLETE':'black'}
for row,ch in enumerate(['RR','RL']):
 for col,et in enumerate(['CPS4R','CPS4']):
    ax=axs[row,col]
    for r in main:
        if r['chirality']!=ch or r['element']!=et:continue
        a,b=r['top_ratio'],r['bottom_ratio'];ax.scatter(a,b,s=110,color=colors[r['class']],edgecolors='white');rev=r['first_reversal'];label=r['class']+('\n%.2f'%(.5*(rev['Ulo']+rev['Uhi'])) if rev else '\n'+r['opening_order']);ax.annotate(label,(a,b),xytext=(0,10),textcoords='offset points',ha='center',fontsize=7)
    ax.set(title=ch+' / '+et,xlabel='Top neck width / t',ylabel='Bottom neck width / t',xlim=(.1,1.12),ylim=(.1,1.16));ax.plot([.1,1.1],[.1,1.1],ls=':',color='.7');ax.grid(alpha=.12)
fig.suptitle('Observed outcomes at sampled points (no interpolation)\nREV: strong reversal screen; WEAK_REV: x reverses but screen-sensitive; OPEN1/2: no x reversal.',fontsize=11)
fig.savefig(FIG/'F2_OBSERVED_DESIGN_MAP.png');fig.savefig(FIG/'F2_OBSERVED_DESIGN_MAP.svg');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(14,7),constrained_layout=True)
for col,(ch,et) in enumerate([(c,e) for c in ['RL','RR'] for e in ['CPS4R','CPS4']]):
    for r in results:
        if r['chirality']!=ch or r['element']!=et or r['top_ratio']!=.8 or r['bottom_ratio']!=.8 or not r['job'].endswith('_MN'):continue
        d=data[r['job']];color={-.25:'#7963a7',-.05:'#1764a0',-.005:'#d99727'}[r['alpha']]
        for row,k in [(0,'x2'),(1,'F')]:axs[row,col].plot(d['U'],d[k],color=color,lw=1.1,label='alpha = '+str(r['alpha']));axs[row,col].grid(alpha=.15);axs[row,col].set_xlabel('Compression U (mm)')
    axs[0,col].set_title(ch+' / '+et);axs[0,col].axhline(0,ls=':',color='.5',lw=.7);axs[0,col].set_ylabel('Slit 2 x (mm)');axs[1,col].set_ylabel('Compression force (N)')
axs[0,0].legend(fontsize=7);fig.suptitle('Damping sensitivity at identical geometry and loading: (top,bottom)=(0.8,0.8)\nChanging alpha is not a material fit. Field sampling is coarse; compare onset/order and post-jump envelope.',fontsize=11)
fig.savefig(FIG/'F3_DAMPING_CONTROLS.png');fig.savefig(FIG/'F3_DAMPING_CONTROLS.svg');plt.close(fig)
for r in main:
    print(r['job'],r['class'],r['opening_order'],'reversal',None if not r['first_reversal'] else round(.5*(r['first_reversal']['Ulo']+r['first_reversal']['Uhi']),3),'KEtail',round(r['tail_KE_IE'],5))
