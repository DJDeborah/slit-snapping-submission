from pathlib import Path
import sys,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
OUT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(OUT.parent/'Controlled_Multislit_Spacing_20261020'/'Code'))
from plot_controls import edges,COL
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':12,'axes.labelsize':11,'pdf.fonttype':42})
FIG=OUT/'Figures'
def save(fig,name):
 for ext in ['png','pdf']:fig.savefig(FIG/(name+'.'+ext),dpi=220,bbox_inches='tight')
 plt.close(fig)
def load(v):
 f=Path(v['data_folder'])
 with np.load(f/'fields.npz') as archive:z={k:archive[k] for k in archive.files}
 return json.loads((f/'curve.json').read_text()),z
def shape(ax,z,i,title,lim=(-30,36),note=''):
 X=z['X'];Y=X+z['U'][i];ed=edges(z['C'])
 ax.add_collection(LineCollection(X[ed],colors='#d8dce0',linewidths=.45))
 ax.add_collection(LineCollection(Y[ed],colors='#234e70',linewidths=1.05))
 for j,(lo,up) in enumerate(z['mouth']):ax.scatter(Y[[lo,up],0],Y[[lo,up],1],color=COL[j],s=13,zorder=3)
 q=Y[z['mouth'][0,0]];ax.scatter(*q,marker='*',s=70,c='#a96b0f',edgecolor='white',linewidth=.4,zorder=4)
 ax.set(xlim=lim,ylim=(-3,102),aspect='equal');ax.axis('off');ax.set_title(title,pad=7)
 if note:ax.text(.5,-.02,note,transform=ax.transAxes,ha='center',va='top',fontsize=10)
def main():
 d=json.loads((OUT/'analysis.json').read_text());ref=json.loads((OUT/'reference_transfer.json').read_text())
 # Main: three different output functions, not a compression-threshold map.
 names=['s6','staggered6','s24'];titles=['Distributed bending','Paired opening','Localized opening']
 fig=plt.figure(figsize=(8.4,7.8));gs=fig.add_gridspec(2,3,height_ratios=[4.2,1.25],hspace=.23)
 for j,(n,title) in enumerate(zip(names,titles)):
  v=d[n];r,z=load(v);ax=fig.add_subplot(gs[0,j]);shape(ax,z,-1,chr(97+j)+'  '+title+'\n'+str(v['spans_mm'])+' mm',
    note='Qₓ = %+.2f mm'%v['last']['Q_displacement_mm'][0])
  bx=fig.add_subplot(gs[1,j]);bx.bar(range(1,6),v['last']['gaps_mm'],color=COL,width=.65);bx.set_xticks(range(1,6),['S'+str(i) for i in range(1,6)])
  bx.set_ylim(0,27);bx.spines[['top','right']].set_visible(False)
  if j==0:bx.set_ylabel('Mouth distance (mm)')
  bx.set_title(r'$N_{\mathrm{open}}$ = %.2f'%v['aperture_participation'],fontsize=11)
 fig.text(.5,.015,'Same RLRLR word and spacing multiset; common cuts, material, grips and held input.',ha='center',fontsize=10)
 fig.subplots_adjust(left=.09,right=.99,top=.92,bottom=.11,wspace=.32);save(fig,'Fig7_Ordered_Layouts')
 # Main: similar held patterns can be reached by different motion sequences.
 fig,axs=plt.subplots(2,3,figsize=(8.5,9.6))
 b=d['span12'];rb,zb=load(b);eb=b['events']
 assert len(eb)==2 and b['completed'] and not b['max_nonlocal_crossings']
 va=d['s10'];ra,za=load(va)
 matched=int(np.argmin([abs(x['U_mm']-rb[eb[1]['display_after']]['U_mm']) for x in ra]))
 plans=[('s10',ra,za,[(va['events'][0]['display_after'],'After collective opening'),
     (matched,'Continued loading'),(len(ra)-1,'Final hold')]),
   ('span12',rb,zb,[(eb[0]['display_after'],'After first interval'),
     (eb[1]['display_after'],'After second interval'),(len(rb)-1,'Final hold')])]
 selection=[]
 for row,(n,r,z,frames) in enumerate(plans):
  for col,(k,label) in enumerate(frames):
   shape(axs[row,col],z,k,label,lim=(-30,36),
    note='g = '+', '.join('%.1f'%x for x in r[k]['gaps_mm'])+' mm\nQₓ = %+.2f mm'%r[k]['Q_displacement_mm'][0])
   selection.append(dict(record=n,frame=k,label=label,actual_U_mm=r[k]['U_mm']))
  axs[row,0].text(-.22,.5,str(d[n]['spans_mm'])+' mm',rotation=90,transform=axs[row,0].transAxes,ha='center',va='center')
 fig.subplots_adjust(left=.10,right=.99,top=.95,bottom=.09,hspace=.33,wspace=.06)
 save(fig,'Fig8_Different_Motion_Sequences')
 m=json.loads((Path(b['data_folder'])/'metadata.json').read_text())
 ke=np.array(m['energy_histories']['ALLKE']);ie=np.array(m['energy_histories']['ALLIE'])
 ratio=abs(ke[:,1])/np.maximum(abs(np.interp(ke[:,0],ie[:,0],ie[:,1])),1e-30)
 window=(ke[:,0]>=6.1)&(ke[:,0]<=6.45)
 (OUT/'sequence_comparison.json').write_text(json.dumps(dict(
   figure_frames=selection,normalized_aperture_pattern_distance=float(np.linalg.norm(
    np.array(va['net_aperture_fraction'])-b['net_aperture_fraction'])),
   inter_event_window_s=[6.1,6.45],inter_event_native_samples=int(window.sum()),
   inter_event_max_KE_IE=float(max(ratio[window])),inter_event_median_KE_IE=float(np.median(ratio[window]))),indent=2))
 # Main: local mechanics, distinguishing stiffness from signed motion transfer.
 ss=[6,8,10,12,15,20,24];K=np.array([ref['s'+str(s)]['normalized_K'][1][3] for s in ss]);J=np.array([ref['s'+str(s)]['J_Qa_mm_per_mm'][0] for s in ss])
 fig=plt.figure(figsize=(8.4,7.5));gs=fig.add_gridspec(2,2,height_ratios=[1,1.3],hspace=.5,wspace=.35)
 ax=fig.add_subplot(gs[0,0]);ax.plot(ss,K,'o-',color='#234e70');ax.set(xlabel='End-adjacent slit spacing s (mm)',ylabel='Normalized K₂₄',title='a  Conditional opening stiffness',ylim=(0,1))
 bx=fig.add_subplot(gs[0,1]);bx.axhline(0,c='.65',lw=.8);bx.plot(ss,J[:,3],'o-',c='#a25032');bx.set(xlabel='End-adjacent slit spacing s (mm)',ylabel='JQₓ,a₄ (mm/mm)',title='b  Motion transmitted to Q')
 cx=fig.add_subplot(gs[1,:]);im=cx.imshow(J,cmap='RdBu_r',vmin=-.45,vmax=.45,aspect='auto')
 cx.set_xticks(range(5),['δa₁','δa₂','δa₃','δa₄','δa₅']);cx.set_yticks(range(7),['s = '+str(s) for s in ss])
 cx.set(title='c  Signed transverse transfer from each prescribed opening',xlabel='Prescribed aperture increment',ylabel='Spacing layout')
 for row in range(7):
  for col in range(5):cx.text(col,row,'%+.2f'%J[row,col],ha='center',va='center',color='white' if abs(J[row,col])>.32 else 'black',fontsize=11)
 fig.colorbar(im,ax=cx,pad=.025,label='JQₓ,a (mm/mm)')
 fig.text(.5,.015,'Reference elastic response at fixed grips; spacing vector [s, 30−s, 30−s, s] mm.',ha='center',fontsize=10)
 fig.subplots_adjust(left=.12,right=.96,top=.94,bottom=.12);save(fig,'Fig9_Interaction_and_Transfer')
 # Full spacing family, split over two figures to keep actual sections readable.
 families=[['s6','span8','s10','span12'],['s15','s20','s24','staggered6']]
 for page,names in enumerate(families):
  fig,axs=plt.subplots(2,2,figsize=(7.8,10.2))
  for ax,n in zip(axs.flat,names):
   if n not in d:ax.axis('off');ax.text(.5,.5,n+'\nNo extracted result',ha='center');continue
   v=d[n];r,z=load(v);tag='Final hold' if v['completed'] else 'Incomplete path'
   if v['max_nonlocal_crossings']:tag+='; contact crossing'
   shape(ax,z,-1,str(v['spans_mm'])+' mm\n'+tag,lim=(-35,40),
     note='g = '+', '.join('%.1f'%x for x in v['last']['gaps_mm'])+' mm\nQₓ = %+.2f mm'%v['last']['Q_displacement_mm'][0])
  fig.subplots_adjust(top=.94,bottom=.08,hspace=.30,wspace=.25);save(fig,'SI_Spacing_'+str(page+1))
 # Shape brackets for accepted rapid intervals in two different layouts.
 fig,axs=plt.subplots(2,3,figsize=(8.5,9.6))
 for row,n in enumerate(['s10','s24']):
  v=d[n];r,z=load(v);e=v['events'][0]
  for col,(k,label) in enumerate([(e['before'],'Before rapid change'),(e['display_after'],'Post-interval frame'),(len(r)-1,'Final hold')]):
   shape(axs[row,col],z,k,label,lim=(-30,36),note='g = '+', '.join('%.1f'%x for x in r[k]['gaps_mm'])+' mm\nFrame '+str(k))
  axs[row,0].text(-.22,.5,str(v['spans_mm'])+' mm',rotation=90,transform=axs[row,0].transAxes,ha='center',va='center')
 fig.subplots_adjust(left=.1,right=.99,top=.95,bottom=.09,hspace=.33,wspace=.06);save(fig,'SI_Event_Sections')
 # Direction controls use common reached input, not unlike final endpoints.
 names=['s15','RRLLR_partial','dir_RRLRL','dir_RLRRL'];use=[n for n in names if n in d]
 target=min(8.0,min(d[n]['last']['U_mm'] for n in use)) if use else 0
 selection={}
 fig,axs=plt.subplots(2,2,figsize=(7.8,9.8))
 for ax,n in zip(axs.flat,use):
  v=d[n];r,z=load(v);idx=int(np.argmin([abs(x['U_mm']-target) for x in r]));selection[n]=dict(frame=idx,requested_U_mm=target,actual_U_mm=r[idx]['U_mm'],g=r[idx]['gaps_mm'])
  scope='\nPath contact-flagged' if v['max_nonlocal_crossings'] else ('\nIncomplete path' if not v['completed'] else '')
  shape(ax,z,idx,v['sides']+'\nUniform 15-mm spacing',lim=(-35,40),note='g = '+', '.join('%.1f'%x for x in r[idx]['gaps_mm'])+' mm\nActual U = %.3f mm'%r[idx]['U_mm']+scope)
 for ax in list(axs.flat)[len(use):]:ax.axis('off')
 fig.subplots_adjust(top=.94,bottom=.08,hspace=.29,wspace=.25);save(fig,'SI_Direction_Sections')
 (OUT/'direction_figure_frames.json').write_text(json.dumps(selection,indent=2))
 # The rejected multistage candidate is kept visible, never promoted.
 v=d['grouped6'];r,z=load(v);frames=[(0,'Reference')]+[(e['display_after'],'After interval '+str(j+1)) for j,e in enumerate(v['events'])]+[(len(r)-1,'Final hold')]
 fig,axs=plt.subplots(1,len(frames),figsize=(9.2,5.6))
 for ax,(i,title) in zip(axs,frames):shape(ax,z,i,title,lim=(-30,38),note='Frame '+str(i))
 fig.suptitle('Contact-flagged candidate: two rapid intervals are not accepted as a verified sequence',fontsize=11)
 fig.subplots_adjust(left=.02,right=.99,top=.86,bottom=.12,wspace=.04);save(fig,'SI_Flagged_Sequence')
 # Quantitative endpoint controls with all completed controls present.
 pairs=[('s6','ends6_P10'),('s24','middle6_P10'),('s6','ends6_fine'),('s24','middle6_fine')]
 fig,axs=plt.subplots(2,2,figsize=(8,7.2))
 control=[]
 for ax,(base,check) in zip(axs.flat,pairs):
  if check not in d or not d[check]['completed']:
   ax.axis('off');ax.text(.5,.5,check+'\nNo completed held endpoint',transform=ax.transAxes,ha='center',va='center',fontsize=12);continue
  for n,marker in [(base,'o'),(check,'s')]:ax.plot(range(1,6),d[n]['last']['gaps_mm'],marker+'-',label=n)
  err=float(np.max(abs(np.array(d[base]['last']['gaps_mm'])-d[check]['last']['gaps_mm'])))
  qerr=float(np.linalg.norm(np.array(d[base]['last']['Q_displacement_mm'])-d[check]['last']['Q_displacement_mm']))
  control.append(dict(base=base,control=check,max_mouth_difference_mm=err,Q_vector_difference_mm=qerr))
  ax.set(xticks=range(1,6),xlabel='Slit index',ylabel='Mouth distance (mm)',title='Max |Δg| = %.3f mm'%err);ax.legend(frameon=False,fontsize=9)
 fig.subplots_adjust(hspace=.43,wspace=.35);save(fig,'SI_Endpoint_Controls')
 (OUT/'endpoint_controls.json').write_text(json.dumps(control,indent=2))
 # Every additional interval reported in Table S2 has native shape brackets.
 # S10, S24 and grouped6 already appear in S15 and S17.
 records=[]
 for n in ['s20','span8','span12','s15','RRLLR_partial','RRRLL_partial','dir_RRLRL','dir_RLRRL','staggered6','grouped6_P10']:
  if n not in d:continue
  for j,e in enumerate(d[n]['events']):records.append((n,j,e))
 atlas=[]
 for page,start in enumerate(range(0,len(records),2)):
  subset=records[start:start+2];fig,axs=plt.subplots(len(subset),3,figsize=(8.5,4.9*len(subset)),squeeze=False)
  entries=[]
  for row,(n,j,e) in enumerate(subset):
   v=d[n];r,z=load(v)
   flag='; contact flagged' if v['max_nonlocal_crossings'] else ''
   end='Final hold' if v['completed'] else 'Last saved state\nIncomplete path'
   middle_label='After interval' if e['display_after']>e['after'] else 'Interval-end field\nNo later field'
   for col,(k,label) in enumerate([(e['before'],'Before interval'),(e['display_after'],middle_label),(len(r)-1,end)]):
    shape(axs[row,col],z,k,label,lim=(-35,40),
      note='g = '+', '.join('%.1f'%x for x in r[k]['gaps_mm'])+' mm\nFrame %d; Qₓ = %+.2f mm'%(k,r[k]['Q_displacement_mm'][0]))
   axs[row,0].text(-.25,.5,v['sides']+' '+str(v['spans_mm'])+' mm\nInterval '+str(j+1)+flag,
       rotation=90,transform=axs[row,0].transAxes,ha='center',va='center',fontsize=10)
   entries.append(dict(record=n,interval=j+1,before=e['before'],post=e['display_after'],
      last=len(r)-1,completed=v['completed'],contact_flagged=bool(v['max_nonlocal_crossings'])))
  fig.subplots_adjust(left=.13,right=.99,top=.95,bottom=.09,hspace=.33,wspace=.06)
  name='SI_Additional_Intervals_'+str(page+1);save(fig,name)
  atlas.append(dict(figure_number=19+page,filename=name+'.png',entries=entries))
 (OUT/'additional_interval_figures.json').write_text(json.dumps(atlas,indent=2))
if __name__=='__main__':main()
