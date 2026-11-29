"""Animate only recorded native boundary fields, never interpolated shape paths."""
from pathlib import Path
import json,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import cv2
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R.parent/'Advanced_Science_Manuscript_2026-10-06/Code'))
import journal_axis_units
from matplotlib import font_manager
for f in ['times.ttf','timesbd.ttf']:font_manager.fontManager.addfont('C:/Windows/Fonts/'+f)
plt.rcParams.update({'font.family':'Times New Roman','font.weight':'bold','font.size':10})
P=Path('H:/OneDriveTemp/D2/Research/slide6/2026-9-1/low_damping_rr_rl_20260906/extracted')
data=[]
for c in ['RR','RL']:
 stem=c+'_T8_B8_F_A050_MN';frames=json.loads((P/(stem+'_shapes.json')).read_text());g=json.loads((P/(stem+'.json')).read_text())['geometry']
 idx={n:i for i,n in enumerate(g['labels'])};edges=np.array([[idx[a],idx[b]] for a,b in g['boundary']]);X=np.array(g['X'])
 data.append((c,frames,X,edges))
fig,axs=plt.subplots(1,2,figsize=(7.2,6.4),dpi=120)
fig.subplots_adjust(left=.07,right=.97,bottom=.12,top=.84,wspace=.25)
fig.suptitle('M1  Recorded native FEM sections\nCPS4 | deformation scale 1 | saved fields only',fontsize=12,y=.96)
cols=[];titles=[]
for ax,(c,fs,X,edges) in zip(axs,data):
 ax.add_collection(LineCollection(X[edges],colors='#CAC6CB',linewidths=.6))
 lc=LineCollection(X[edges],colors='#294E73',linewidths=1.15);ax.add_collection(lc);cols.append(lc)
 ax.set(xlim=(-12,82),ylim=(-3,165),xlabel='x [mm]',ylabel='y [mm]');ax.set_aspect('equal')
 titles.append(ax.set_title(c))
fig.text(.05,.025,'Source times and U are shown per specimen. Playback is indexed to saved frames;\nno interpolated shapes, new solver trajectory or settled-equilibrium claim.',fontsize=8)
fig.canvas.draw();w,h=fig.canvas.get_width_height()
out=R/'Video/M1_Native_RR_RL_Recorded_Shapes.mp4'
writer=cv2.VideoWriter(str(out),cv2.VideoWriter_fourcc(*'mp4v'),10,(w,h));assert writer.isOpened()
for k in range(min(len(a[1]) for a in data)):
 for j,(c,fs,X,edges) in enumerate(data):
  f=fs[k];cols[j].set_segments(np.array(f['pos'])[edges]);titles[j].set_text(f'{c}  U={f["U"]:.3f} mm\nt={f["time"]:.3f} s  frame={f["frame"]}')
 fig.canvas.draw();frame=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy();writer.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
writer.release()
(R/'Data/M1_MOVIE_PROVENANCE.json').write_text(json.dumps({'role':'recorded native FEM animation','frames':k+1,'display_fps':10,'source_files':[str(P/(c+'_T8_B8_F_A050_MN_shapes.json')) for c in ['RR','RL']],'no_interpolation':True,'deformation_scale':1,'physical_time':'displayed per source frame, not inferred from playback rate'},indent=2),encoding='utf8')
print(str(out))
