from draw_clarifications import *
from matplotlib.ticker import MaxNLocator

def triplet(folder):
 roots=json.loads((folder/'roots.json').read_text());a=next((i,r) for i,r in enumerate(roots) if r['full_negative_directions']==0);s=next((i,r) for i,r in enumerate(roots) if r['full_negative_directions']==1 and r['q']>a[1]['q']);b=next((i,r) for i,r in enumerate(roots) if r['full_negative_directions']==0 and r['q']>s[1]['q']);return [a,s,b]

def draw():
 folders=sorted(p for p in (ROOT/'Channels').iterdir() if (p/'roots.json').exists());records=[]
 for folder in folders:
  reg=json.loads((folder/'registration.json').read_text());p=reg['parameters'];site=reg['target_slit']-1;rows=json.loads((folder/'curve.json').read_text())
  try:tt=triplet(folder)
  except StopIteration:continue
  r0=tt[0][1];ener=r0['energy'];g=p['gaps'][site];W=p['W'];E0=2*p['C10']*W*p['H']*p['depth'];bar=tt[1][1]['energy']-ener;release=ener-tt[2][1]['energy'];q=np.array([r['q']+g for r in rows])/W;E=np.array([r['energy']-ener for r in rows])*1000
  # Keep the complete local well and a short part of its rising right side.
  xmax=(tt[2][1]['q']+g)/W+.08;keep=q<=xmax
  fig=plt.figure(figsize=(12,8.1));gs=fig.add_gridspec(2,6,height_ratios=[1,1.28],hspace=.45,wspace=.85)
  ax=fig.add_subplot(gs[0,:3]);ax.plot(q[keep],E[keep],color='#344e5a');ax.set(xlabel=f'Vertical mouth separation S{site+1} / W',ylabel='Energy relative to A (μJ)',title=f'a   Fixed U/H = {100*reg["strain"]:.2f}%')
  for label,(i,r) in zip('ASB',tt):
   xx=(r['q']+g)/W;yy=(r['energy']-ener)*1000;ax.plot(xx,yy,'o',color=COL[site]);ax.annotate(label,(xx,yy),xytext=(-12,-13) if label=='A' else (4,8),textcoords='offset points')
  ax.margins(y=.2)
  ax.xaxis.set_major_locator(MaxNLocator(4))
  ax=fig.add_subplot(gs[0,3:]);sa=(tt[0][1]['q']+g)/W;ss=(tt[1][1]['q']+g)/W;mask=q<=ss+.4*(ss-sa);ax.plot(q[mask],E[mask]*1000,color='#344e5a')
  for label,(i,r) in zip('AS',tt[:2]):
   xx=(r['q']+g)/W;yy=(r['energy']-ener)*1e6;ax.plot(xx,yy,'o',color=COL[site]);ax.annotate(label,(xx,yy),xytext=(3,7),textcoords='offset points')
  ax.set(xlabel=f'Vertical mouth separation S{site+1} / W',ylabel='Energy relative to A (nJ)',title=f'b   Barrier = {bar*1e6:.3g} nJ')
  ax.margins(y=.2)
  ax.xaxis.set_major_locator(MaxNLocator(4))
  states=[];mn=[];mx=[]
  for i,r in tt:
   z=np.load(folder/f'root_{i+1}.npz');xx=z['X']+z['U'];states.append((z,xx));mn.append(xx.min(0));mx.append(xx.max(0))
  mins=np.min(mn,axis=0);maxs=np.max(mx,axis=0);span=maxs-mins
  for k,(label,(i,r),(z,xx)) in enumerate(zip('ASB',tt,states)):
   ax=fig.add_subplot(gs[1,2*k:2*k+2]);ax.add_collection(PolyCollection(xx[z['C']],facecolor='#d4dfe4',edgecolor='none',rasterized=True));ax.add_collection(LineCollection(boundary(xx,z['C']),colors='#415762',linewidths=.6))
   for slit,pair in enumerate(z['mouth']):ax.plot(xx[pair,0],xx[pair,1],color=COL[slit],lw=2)
   ax.set(xlim=(mins[0]-max(2,.2*span[0]),maxs[0]+max(2,.2*span[0])),ylim=(mins[1]-2,maxs[1]+2),aspect='equal',xlabel='x (mm)',ylabel='y (mm)' if k==0 else '',title=f'{label}   index {r["full_negative_directions"]}')
  fig.suptitle(f'N={reg["n"]}  {p["sides"]}   Transition {reg["event_number"]}   Release = {release*1000:.3g} μJ',y=1.02);save(fig,'Barrier_'+folder.name)
  records.append(dict(channel=folder.name,figure='Barrier_'+folder.name,n=reg['n'],word=p['sides'],event_number=reg['event_number'],control_slit=site+1,strain=reg['strain'],barrier_nJ=bar*1e6,release_uJ=release*1000,barrier_normalized=bar/E0,release_normalized=release/E0,indices=[r['full_negative_directions'] for i,r in tt],residual_max=max(r['full_residual'] for i,r in tt),apertures_mm={l:r['normal_gaps'] for l,(i,r) in zip('ASB',tt)},forces_N={l:r['force'] for l,(i,r) in zip('ASB',tt)},loading_event=reg['loading_event']))
 dump(ROOT/'BARRIER_SUMMARY.json',records);print([(r['channel'],r['barrier_nJ'],r['release_uJ']) for r in records])

if __name__=='__main__':draw()
