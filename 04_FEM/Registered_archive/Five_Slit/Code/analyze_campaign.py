"""Pool native cases without pooling their numerical-certification levels."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import shapely
from shapely.strtree import STRtree
OUT=Path(__file__).resolve().parents[1];ROOT=OUT.parent
BASE=ROOT/'Controlled_Multislit_Spacing_20261020';OLD=ROOT/'Multislit_Variation_Search_20261020'
sys.path.insert(0,str(BASE/'Code'))
from analyze_results import crossing_audit
from plot_controls import edges
from run_controlled import dump
def entries():
 out={
 's6':(OLD/'NativeData/ends6','RLRLR',[6,24,24,6]),
 's10':(BASE/'NativeData/B_short_ends','RLRLR',[10,20,20,10]),
 's15':(BASE/'NativeData/A_uniform','RLRLR',[15]*4),
 's20':(BASE/'NativeData/C_short_middle','RLRLR',[20,10,10,20]),
 's24':(OLD/'NativeData/middle6','RLRLR',[24,6,6,24]),
 'grouped6':(OLD/'NativeData/grouped6','RLRLR',[6,6,24,24]),
 'RRLLR_partial':(BASE/'NativeStopped/E_two_flip','RRLLR',[15]*4),
 'RRRLL_partial':(OLD/'NativePreview/direction_RRRLL','RRRLL',[15]*4),
 }
 manifest=json.loads((OUT/'campaign_manifest.json').read_text())
 for n,v in manifest.items():
  f=OUT/'NativeData'/n
  if not (f/'fields.npz').exists():f=OUT/'NativePartial'/n
  out[n]=(f,v['sides'],v['spans'])
 return out
def events(r,threshold):
 g=np.array([v['gaps_mm'] for v in r]);t=np.array([v['time_s'] for v in r]);d=np.diff(g,axis=0)
 jumps=np.flatnonzero(np.max(abs(d),axis=1)>threshold)+1;groups=[]
 for i in jumps:
  if groups and t[i]-t[groups[-1][-1]]<.16:groups[-1].append(int(i))
  else:groups.append([int(i)])
 out=[]
 for q in groups:
  lo=q[0]-1;hi=q[-1];show=min(hi+2,len(r)-1)
  out.append(dict(before=lo,after=hi,display_after=show,
   time_s=[t[lo],t[hi]],input_mm=[r[lo]['U_mm'],r[hi]['U_mm']],
   delta_g_mm=g[hi]-g[lo],
   delta_Q_mm=np.array(r[hi]['Q_displacement_mm'])-r[lo]['Q_displacement_mm'],
   delta_P_N=r[hi]['P_N']-r[lo]['P_N']))
 return out
def main():
 prior=json.loads((OUT/'analysis.json').read_text()) if (OUT/'analysis.json').exists() else {}
 result={}
 for name,(f,side,spans) in entries().items():
  if not all((f/n).exists() for n in ['fields.npz','curve.json','metadata.json']):continue
  sha=hashlib.sha256((f/'fields.npz').read_bytes()).hexdigest()
  if name in prior and prior[name]['fields_sha256']==sha:
   result[name]=prior[name];continue
  r=json.loads((f/'curve.json').read_text());m=json.loads((f/'metadata.json').read_text())
  with np.load(f/'fields.npz') as archive:z={k:archive[k] for k in archive.files}
  g=np.array([v['gaps_mm'] for v in r]);t=np.array([v['time_s'] for v in r]);a=np.maximum(g[-1]-g[0],0);frac=a/max(a.sum(),1e-30)
  ie=np.array(m['energy_histories']['ALLIE']);ke=np.array(m['energy_histories']['ALLKE']);iev=np.abs(np.interp(ke[:,0],ie[:,0],ie[:,1]));ratio=np.abs(ke[:,1])/np.maximum(iev,1e-30);mask=iev>.01*max(abs(ie[:,1]))
  centers=np.r_[20,20+np.cumsum(spans)];audits=[]
  ed=edges(z['C']);dist=np.max(abs(z['X'][ed,1,None]-centers[None,None,:]),axis=1)
  regions=np.argmin(dist,axis=1);regions[np.min(dist,axis=1)>3.2]=-1
  for i,u in enumerate(z['U']):
   curves=shapely.linestrings((z['X']+u)[ed]);pair=STRtree(curves).query(curves,predicate='crosses')
   left,right=pair[:,pair[0]<pair[1]]
   keep=~np.any(ed[left,:,None]==ed[right,None,:],axis=(1,2));left,right=left[keep],right[keep]
   local=(regions[left]>=0)&(regions[left]==regions[right])
   counts_here=[len(left),int(np.sum(~local))]
   if i in [0,len(z['U'])//2,len(z['U'])-1]:
    check=crossing_audit(z['X'],z['C'],u,centers)
    assert counts_here==[check['crossing_count'],check['nonlocal_crossing_count']]
   audits.append(counts_here)
  counts=np.array(audits);tail=t>=14.5;hold=ke[:,0]>=14.5
  sta=Path(m['odb']).with_suffix('.sta')
  complete=m['complete_time'] and sta.exists() and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in sta.read_text(errors='replace')
  result[name]=dict(data_folder=str(f),fields_sha256=sha,odb=m['odb'],odb_sha256=hashlib.sha256(Path(m['odb']).read_bytes()).hexdigest(),
    sides=side,spans_mm=spans,frames=len(r),completed=complete,last=r[-1],net_aperture_fraction=frac,
    aperture_participation=float(a.sum()**2/max(a@a,1e-30)),
    mouth_centroid_index=float(frac@np.arange(1,6)),events=events(r,.75),
    event_count_thresholds={str(th):len(events(r,th)) for th in [.5,.75,1.]},
    native_peak_KE_IE=float(max(ratio[mask])),final_hold_peak_KE_IE=float(max(ratio[hold])) if hold.any() else None,
    hold_aperture_range_mm=np.ptp(g[tail],axis=0) if tail.any() else None,
    all_frame_crossing_counts=audits,nonlocal_crossing_frames=np.flatnonzero(counts[:,1]>0),
    max_nonlocal_crossings=int(max(counts[:,1])),final_nonlocal_crossings=int(counts[-1,1]),
    min_COPEN_mm=min([v['min_COPEN_mm'] for v in r if v['min_COPEN_mm'] is not None],default=None),
    minmax_x_mm=[float(np.min(z['X'][:,0]+z['U'][-1,:,0])),float(np.max(z['X'][:,0]+z['U'][-1,:,0]))])
  dump(OUT/'analysis.json',result)
  print(name,'complete',complete,'crossings',int(max(counts[:,1])),'Q',r[-1]['Q_displacement_mm'],flush=True)
 states={}
 for name in ['campaign_status.json','retry_status.json']:
  if (OUT/name).exists():states.update(json.loads((OUT/name).read_text()))
 for n,v in result.items():
  msg=Path(v['odb']).with_suffix('.msg')
  text=msg.read_text(errors='replace') if msg.exists() else ''
  if v['completed']:reason='completed'
  elif states.get(n,{}).get('terminate_requested'):reason='registered time limit'
  elif 'TOO MANY ATTEMPTS' in text:reason='increment convergence'
  elif 'MEMORY' in text and '***ERROR' in text:reason='allocation error'
  else:reason='incomplete archive'
  v['closure_reason']=reason
 dump(OUT/'analysis.json',result)
if __name__=='__main__':main()
