from pathlib import Path
import sys,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study_config import OUT,dump
from analyze_results import draw,save,crossing_audit
items=[]
for name,sub in [('A_uniform','NativeData'),('E_two_flip','NativePreview')]:
 f=OUT/sub/name;r=json.loads((f/'curve.json').read_text());z=np.load(f/'fields.npz');i=int(np.argmin([abs(v['U_mm']-11) for v in r]));window=[v for v in r if 10<=v['U_mm']<=11.1]
 items.append((name,r,z,i));
 audit=dict(case=name,source=str(f),chosen_frame=i,chosen=r[i],source_last_time_s=r[-1]['time_s'],source_completed=sub=='NativeData',
 window_U_mm=[10,11.1],window_dominant_slits=sorted(set(int(np.argmax(v['gaps_mm'])+1) for v in window)),
 chosen_crossing_audit=crossing_audit(z['X'],z['C'],z['U'][i],[20,35,50,65,80]))
 (OUT/'Direction_Control').mkdir(exist_ok=True);dump(OUT/'Direction_Control'/(name+'.json'),audit)
fig,axs=plt.subplots(1,2,figsize=(7.4,6.2))
for ax,(name,r,z,i) in zip(axs,items):
 title='RLRLR' if name=='A_uniform' else 'RRLLR'
 draw(ax,z,z['U'][i],title+'\nAll axial gaps 15 mm',
   'Actual U = %.4f mm; frame %d\nS1–S5 mouths: '%(r[i]['U_mm'],i)+', '.join('%.2f'%v for v in r[i]['gaps_mm'])+' mm')
fig.suptitle('Exchange two directions and change the dominant opening',fontsize=14,y=.99)
fig.text(.5,.04,'Same three R and two L slits, dimensions, material, boundary conditions and input history. Actual saved frames, no interpolation.',ha='center',fontsize=8)
fig.text(.5,.012,'These are loading states. The RRLLR trajectory has not completed its final hold; no held endpoint comparison is claimed.',ha='center',fontsize=8)
fig.subplots_adjust(top=.85,bottom=.19,wspace=.08);save(fig,'11_Native_Direction_Control')
