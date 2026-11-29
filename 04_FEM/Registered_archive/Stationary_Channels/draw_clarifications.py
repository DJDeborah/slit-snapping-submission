from source_geometry import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection
from matplotlib.lines import Line2D
from postprocess_uniform import boundary,classify
FIG=ROOT/'Figures';FIG.mkdir(exist_ok=True)
COL=['#246ba8','#df7832','#32926f','#9166ad']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':210})
def save(fig,name):
 for ext in ['png','pdf','svg']:fig.savefig(FIG/(name+'.'+ext),bbox_inches='tight')
 plt.close(fig)

def geometry():
 fig,axs=plt.subplots(1,3,figsize=(10,6.4))
 for ax,n in zip(axs,[2,3,4]):
  r=json.loads((ROOT/f'Geometry/N{n}/registration.json').read_text());p=r['parameters'];v=np.array(r['reference_boundary_mm']);v=np.vstack([v,v[0]])
  ax.fill(v[:,0],v[:,1],color='#d8e1e5');ax.plot(v[:,0],v[:,1],color='#2c4755',lw=.8)
  for i,m in enumerate(r['mouths_mm']):
   m=np.array(m);ax.plot(m[:,0],m[:,1],color=COL[i],lw=3);ax.annotate(f'S{i+1}',m.mean(0),xytext=(8,3),textcoords='offset points',color=COL[i],fontsize=10)
  ax.set(aspect='equal',xlabel='x (mm)',ylabel='y (mm)',title=f'N = {n}   {p["sides"]}\nH = {p["H"]:g} mm\nNominal W = {p["W"]:g} mm');ax.margins(x=.55)
 fig.suptitle('Original registered straight-edge geometry; no fitted centreline',y=1.01);fig.tight_layout(w_pad=3);save(fig,'R1_Original_Geometries')

def ribbons():
 data=json.loads((WORK/'Uniform_Slit_Study_20261012/UNIFORM_RESULTS.json').read_text())['cases'];d=data['UNI_4dab06614d'];p=d['parameters'];rows=d['curve'];e=np.array([r['strain'] for r in rows])*100;ap=np.array([r['normal_gaps'] for r in rows]);a=np.maximum((ap-np.array(p['gaps']))/p['W'],0)
 fig,axs=plt.subplots(1,2,figsize=(11,4.5));ax=axs[0]
 for i in range(4):
  base=(3-i)*1.35;ax.fill_between(e,base,base+a[:,i],color=COL[i],alpha=.9);ax.axhline(base,color='.8',lw=.5)
 ax.set(xlim=(0,12),ylim=(-.1,5.5),yticks=[0,1.35,2.7,4.05],yticklabels=['S4','S3','S2','S1'],xlabel='Compression U/H (%)',title='a   Ribbon thickness = opening increment / W')
 ax.annotate('',(6,5.12),(11.7,5.12),arrowprops=dict(arrowstyle='<->',color='k'));ax.text(8.9,5.27,'Loading interval',ha='center')
 ax.plot([10.8,10.8],[.07,.57],color='k',lw=1.4);ax.plot([10.65,10.95],[.07,.07],color='k');ax.plot([10.65,10.95],[.57,.57],color='k');ax.text(10.55,.32,'0.5 W',ha='right',va='center')
 ax=axs[1]
 for i in range(4):ax.plot(e,a[:,i],color=COL[i],label=f'S{i+1}')
 for j in d['summary']['jump_candidates']:ax.axvspan(j['strain_lo']*100,j['strain_hi']*100,color='.6',alpha=.25)
 ax.set(xlabel='Compression U/H (%)',ylabel='Positive opening increment / W',title='b   The same data on a common vertical axis');ax.legend(ncol=4,frameon=False)
 fig.suptitle('Reading the previous smooth-family RLLR plot (not corrected-geometry predictions)',fontsize=12,y=1.03);fig.tight_layout();save(fig,'R2_Ribbon_Reading')

def maps():
 dd=json.loads((WORK/'Uniform_Slit_Study_20261012/UNIFORM_RESULTS.json').read_text());data=dd['cases'];man=dd['manifest'];fig,axs=plt.subplots(1,3,figsize=(11,4.5))
 for ax,axis,xlabel in zip(axs,['individual_gap_S2','clamp_asymmetry','middle_position'],['Middle gap g2 / W','Clamp asymmetry (cT-cB)/H','Middle position y2/H']):
  entries=[a for a in man['axes'] if a['axis']==axis]
  if not entries and axis=='individual_gap_S2':entries=[a for a in man['axes'] if 'gap' in a['axis'] and '2' in a['axis']]
  points=[]
  for entry in entries:
   d=data[entry['case_id']];js=d['summary']['jump_candidates']
   if js:
    j=js[0];points.append([entry['value'],100*j['strain_lo'],100*j['strain_hi']])
  for x,lo,hi in points:ax.errorbar(x,(lo+hi)/2,yerr=(hi-lo)/2,fmt='o',color=COL[1],capsize=5)
  ax.set(xlabel=xlabel,ylabel='First force-drop opening bracket U/H (%)',ylim=(2.3,3.5));ax.grid(axis='y',alpha=.2)
 fig.suptitle('Discrete sampled trends in the previous smooth family; no interpolated phase boundary',fontsize=12);fig.tight_layout();save(fig,'R3_Discrete_Thresholds')

def loading():
 fig,axs=plt.subplots(3,3,figsize=(12,10));summaries={}
 for row,n in enumerate([2,3,4]):
  folder=ROOT/f'Loading/N{n}'
  if not (folder/'status.json').exists():continue
  p=json.loads((folder/'registration.json').read_text());rr=json.loads((folder/'curve.json').read_text());s=classify(p,rr);summaries[str(n)]=s;dump(folder/'classification.json',s)
  e=np.array([r['strain'] for r in rr])*100;ap=np.array([r['normal_gaps'] for r in rr])/p['W'];x=np.array([r['x_slit'] for r in rr])/p['W'];f=np.array([r['force'] for r in rr])
  for i in range(n):axs[row,0].plot(e,ap[:,i],color=COL[i],label=f'S{i+1}');axs[row,2].plot(x[:,i],f,color=COL[i])
  axs[row,1].plot(e,f,color='#344e5a')
  for k,j in enumerate(s['jump_candidates']):
   for ax in axs[row,:2]:ax.axvspan(j['strain_lo']*100,j['strain_hi']*100,color='.7',alpha=.3)
   axs[row,1].annotate(str(k+1),(j['strain_hi']*100,f[j['frame']]),xytext=(5,8),textcoords='offset points')
  axs[row,0].set(title=f'N={n}  {p["sides"]}',xlabel='U/H (%)',ylabel='Normal aperture / W');axs[row,0].legend(ncol=n,frameon=False,fontsize=9)
  axs[row,1].set(xlabel='U/H (%)',ylabel='Top RF2 magnitude (N)');axs[row,2].set(xlabel='Lateral slit displacement / W',ylabel='Top RF2 magnitude (N)')
 fig.suptitle('Recomputed original-geometry paths under ideal core clamps and one material law',y=1.01);fig.tight_layout(w_pad=2);save(fig,'R4_Original_Loading');dump(ROOT/'LOADING_SUMMARY.json',summaries)

if __name__=='__main__':geometry();ribbons();maps();loading()
