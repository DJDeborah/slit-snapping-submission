from overlay_core import *
import os,hashlib
os.environ['MPLCONFIGDIR']=str(R/'_tmp/mpl')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.8,'pdf.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white'})
COL=['#177c85','#a52f63','#b4831d','#586178']
CS=read(R/'Data/configs.json');GEO=read(R/'Data/keyframe_geometry.json');G={(z['case'],z['frame']):z for z in GEO}
OBS=pd.read_csv(B/'Data/verified_marker_observations.csv')
allrows=[]

def pdat(c):
 rows=[]
 if c['kind']=='five':
  tr,reg,m=records(c);obs=OBS[OBS['sample']==c['n']];i=int(obs.iloc[0].near_slit)-1;ref0=obs.iloc[0][['x_native_px','y_native_px']].to_numpy(float)
  init=cv2.imread(str(R/'Frames'/f'{c["id"]}_f000000_original.png'));hh,ww=init.shape[:2];cx=round((reg['initial_points_S1_bottom_to_S5_top'][0][0]+reg['initial_points_S1_bottom_to_S5_top'][-1][0])/2)
  ya=int(hh*.91);yb=int(hh*.97);xa=cx-int(ww*.075);xb=cx+int(ww*.075);tem=cv2.cvtColor(init,cv2.COLOR_BGR2GRAY)[ya:yb,xa:xb]
  for j,fr in enumerate(c['frames']):
   im=cv2.imread(str(R/'Frames'/f'{c["id"]}_f{fr:06d}_original.png'));p=np.array(G[c['id'],fr]['points'][i]);seed=p.copy();x,y=np.round(p).astype(int);s=round(12*ww/960)
   patch=im[max(0,y-s):y+s+1,max(0,x-s):x+s+1].astype(np.int16);bb,gg,rr=cv2.split(patch);ink=np.uint8((bb-rr>7)&(bb-gg>3)&(bb>45))*255
   n,lab,st,cen=cv2.connectedComponentsWithStats(cv2.dilate(ink,np.ones((3,3),np.uint8)))
   candidates=[(np.linalg.norm(cen[k]-s),k) for k in range(1,n) if st[k,4]>=5]
   method='visually checked point'
   if candidates:
    _,k=min(candidates);yy,xx=np.where((lab==k)&(ink>0))
    if len(xx)>=3:p=np.array([x-s+xx.mean(),y-s+yy.mean()]);method='local ink-pixel centroid, visually reviewed'
   gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);sr=gray[ya-8:yb+8,xa-8:xb+8];mat=cv2.matchTemplate(sr,tem,cv2.TM_CCOEFF_NORMED);_,ncc,_,loc=cv2.minMaxLoc(mat);drift=np.array(loc)-8
   tm=fr/30+c['offset'];available=bool(m.machine_time_s.min()<=tm<=m.machine_time_s.max());U=float(np.interp(tm,m.machine_time_s,m.Ujaw_mm)) if available else np.nan;F=float(np.interp(tm,m.machine_time_s,m.P_global_N)) if available else np.nan
   dx=float((p-drift-ref0)@np.array(reg['axis_right'])/reg['px_per_mm'])
   rows.append(dict(case=c['id'],frame=fr,label=j+1,time_s=fr/30,U_mm=U,F=F,x=dx,paired=available,observer='M'+str(i+1),x_units='mm',F_units='N',pixel_x=p[0],pixel_y=p[1],drift_x=drift[0],drift_y=drift[1],NCC=ncc,picking_bound_mm=8/reg['px_per_mm'],method=method))
  q=pd.DataFrame(rows);q['x']=q['x']-q.iloc[0]['x']
  end=q.U_mm.max();curve=m[m.Ujaw_mm<=end+.12]
  return q,dict(U=curve.Ujaw_mm.to_numpy(),F=curve.P_global_N.to_numpy(),xlabel='$U$ (mm)',ylabel='$F$ (N)',xlab='$x_{'+str(i+1)+'}$ (mm)',end=end,observer=i,reg=reg)
 if c['kind']=='two':
  d=records(c);d=d[d.index<=c['frames'][-1]];m=pd.read_csv(CC/f"data/{c['sid']}_native_machine.csv");scale=float(m.LoadValue.max());U=d.u2_archive_paired_mm.to_numpy();F=d.RF_archive_paired_N_nominal.to_numpy()/scale
  for j,fr in enumerate(c['frames']):
   z=d.loc[fr];rows.append(dict(case=c['id'],frame=fr,label=j+1,time_s=z.time_s,U_mm=z.u2_archive_paired_mm,U_image_mm=z.u2_image_mm,F=z.RF_archive_paired_N_nominal/scale,x=z.x2_head_mm,paired=True,observer='S2',x_units='mm',F_units='normalized archived load',method='duration-only force/video pairing'))
  xs=np.c_[d.x1_head_mm,d.x2_head_mm]
  return pd.DataFrame(rows),dict(U=U,F=F,xs=xs,xlabel='$U_{machine}$ (mm)',ylabel='$F/F_{max}$',xlab='$x_i$ (mm)',end=U[-1],observer=1)
 d=records(c);d=d[(d.index>=c['frames'][0])&(d.index<=c['frames'][-1])];mp=read(SEQ/'experimental16_motion_mapping.json');cell=next(v for v in mp['cells'] if v['source_case']==f"4slit_{c['num']}" and v['display']=='EXP');D0=cell['source_D0_px'];scale=float(d.load_N.max());xs=np.array([d[f'P{i}_dx_px'].to_numpy()/D0 for i in [4,3,2,1]]).T;obs={'A':2,'B':0,'C':3,'D':1,'E':2,'F':1}[c['letter']]
 for j,fr in enumerate(c['frames']):
  z=d.loc[fr];k=int(np.where(d.index==fr)[0][0]);rows.append(dict(case=c['id'],frame=fr,label=j+1,time_s=z.video_time_s,U_mm=z.u2_compression_mm,F=z.load_N/scale,x=xs[k,obs],paired=True,observer='S'+str(obs+1),x_units='D0',F_units='normalized archived load',method='archived native time registration; load unit uncertified'))
 return pd.DataFrame(rows),dict(U=d.u2_compression_mm.to_numpy(),F=d.load_N.to_numpy()/scale,xs=xs,xlabel='$U$ (mm)',ylabel='$F/F_{max}$',xlab='$x_i/D_0$',end=float(d.u2_compression_mm.iloc[-1]),observer=obs)

def stage(c,j):
 if j==0:return 'Reference'
 if c['kind']=='five':
  ss=c['sequence'].split(' > ');return ('Before ' if j%2 else 'After ')+ss[(j-1)//2]
 if c['kind']=='two':return 'Loading' if j<3 else ('S1 opened' if c['id']=='RR' else ('Pre-return' if j==3 else 'S2 return'))
 return {'A':['','Loading','Pre-transition','Post-transition','Later stage'],'B':['','Early opening','Growth','Pre-change','Post-change'],'C':['','Early opening','Growth','Pre-change','Post-change'],'D':['','Loading','Pre-transition','Post-transition','Later stage'],'E':['','Loading','Opening','Growth','Later stage'],'F':['','Loading','Bending','Bending','Bending']}[c['letter']][j]

def curve_panels(fig,c,q,d,y=.13,h=.25):
 a=fig.add_axes([.09,y,.37,h]);b=fig.add_axes([.59,y,.35,h])
 a.plot(d['U'],d['F'],'k-',lw=1.55);a.set(xlabel=d['xlabel'],ylabel=d['ylabel'],xlim=(0,max(.1,d['end'])*1.055));a.set_title('b  Force - shortening',loc='left',fontsize=12,pad=9)
 b.set(xlabel=d['xlab'],ylabel=d['ylabel']);b.set_title('c  Force - transverse motion',loc='left',fontsize=12,pad=9)
 if c['kind']=='five':
  b.plot(q.x,q.F,ls=':',lw=1,color='.7',zorder=1)
  b.errorbar(q.x,q.F,xerr=q.picking_bound_mm,fmt='none',color='.6',lw=.8,capsize=2)
  for k in range(1,len(q),2):
   z0,z1=q.iloc[k],q.iloc[k+1];a.axvspan(z0.U_mm,z1.U_mm,color='black',alpha=.07)
   b.annotate('',xy=(z1.x,z1.F),xytext=(z0.x,z0.F),arrowprops=dict(arrowstyle='-|>',lw=1.3,color='black',ls='--'))
  b.axvline(0,c='.75',lw=.8,ls=':')
 else:
  for i in range(d['xs'].shape[1]):b.plot(d['xs'][:,i],d['F'],c=COL[i],lw=1.2,alpha=.85,label='S'+str(i+1))
  b.legend(loc='upper center',bbox_to_anchor=(.5,-.28),ncol=d['xs'].shape[1],fontsize=8,frameon=False,handlelength=1.8)
 maxf=max(float(np.nanmax(d['F'])),float(q.F.max()));ylim=(min(0,float(np.nanmin(d['F'])))*1.1-.015*maxf,maxf*1.16)
 a.set_ylim(*ylim);b.set_ylim(*ylim);b.margins(x=.19)
 for j,z in q.iterrows():
  if not z.paired:continue
  label=str(int(z.label));fc='black' if j>0 and j%2==0 else 'white'
  for ax,xx in [(a,z.U_mm),(b,z.x)]:
   ax.scatter(xx,z.F,s=34,facecolor=fc,edgecolor='black',lw=1,zorder=5)
   dx,dy=((6,10) if j%2 else (7,-17));
   if j==0:dx,dy=(5,8)
   ax.annotate(label,(xx,z.F),xytext=(dx,dy),textcoords='offset points',fontsize=9,weight='bold',bbox=dict(fc='white',ec='none',alpha=.85,pad=.4),zorder=6)
 if c['kind']=='five':b.text(.015,.96,'Ink marker '+q.observer.iloc[0],transform=b.transAxes,va='top',fontsize=9)
 elif c['kind']=='four':b.text(.02,.96,'Numbers follow '+q.observer.iloc[0],transform=b.transAxes,va='top',fontsize=8.5)
 return a,b

def casefigure(c,q,d):
 fig=plt.figure(figsize=(12.8,8.1));fig.text(.045,.958,c['title'],fontsize=20,weight='bold')
 fig.text(.045,.908,'a  Original experimental video with black contour overlay',fontsize=12,weight='bold')
 nf=len(c['frames']);width=.90/nf;picture_w=min(width-.008,.205)
 start=.05+(width-picture_w)/2
 for j,fr in enumerate(c['frames']):
  a=fig.add_axes([start+j*width,.468,picture_w,.39]);im=Image.open(R/'Frames'/f'{c["id"]}_f{fr:06d}_overlay.png');a.imshow(im);a.axis('off');z=q.iloc[j]
  a.set_title(f'{j+1}  {stage(c,j)}',fontsize=9.5,pad=5)
  info=f'U = {z.U_mm:.2f} mm' if z.paired else 'Reference frame'
  if c['kind']=='two':info=f'U_img = {z.U_image_mm:.2f} mm'
  a.text(.5,-.025,info,ha='center',va='top',transform=a.transAxes,fontsize=8.5)
  a.text(.5,-.085,f'f{fr}  |  {fr/30:.2f} s',ha='center',va='top',transform=a.transAxes,fontsize=7.5,color='.35')
 curve_panels(fig,c,q,d)
 if c['kind']=='five':foot='Numbers identify the same observed frames. Dashed links span sampled intervals; they do not reconstruct the transient.'
 elif c['kind']=='two':foot='Force/video markers use the archived duration-only pairing. U_img limits the displayed deformation; exact event synchrony is unresolved.'
 else:foot='One measured representative per class. Force is normalized within the displayed window; numbered points follow '+q.observer.iloc[0]+'.'
 fig.text(.05,.035,foot,fontsize=9,color='.25')
 return fig

def build():
 summaries=[];qa=Image.new('RGB',(7*140,5*155),'white');qd=ImageDraw.Draw(qa)
 with PdfPages(R/'Experimental_Overlay_Atlas.pdf') as pdf:
  # Main review order: RR/RL, all five multistep specimens, then all six symmetry representatives.
  order=sorted(CS,key=lambda c:({'two':0,'five':1,'four':2}[c['kind']],c['id']))
  for idx,c in enumerate(order):
   q,d=pdat(c);allrows.extend(q.to_dict('records'));q.to_csv(R/'Data'/(c['id']+'_frame_force.csv'),index=False)
   if c['kind']=='five':
    for j,z in q.iterrows():
     im=Image.open(R/'Frames'/f'{c["id"]}_f{int(z.frame):06d}_original.png');x,y=round(z.pixel_x),round(z.pixel_y);cr=im.crop((x-20,y-20,x+21,y+21)).resize((123,123));draw=ImageDraw.Draw(cr);draw.ellipse((57,57,65,65),outline='red',width=1);qa.paste(cr,(j*140,(c['n']-1)*155+28));qd.text((j*140+4,(c['n']-1)*155+6),f'{c["id"]} {j+1}',fill='black')
   fig=casefigure(c,q,d);name=f'{idx+1:02d}_{c["id"]}'
   for ext in ['png','svg']:fig.savefig(R/'Figures'/(name+'.'+ext),dpi=240)
   fig.savefig(R/'Figures'/(name+'_preview.png'),dpi=110);pdf.savefig(fig);plt.close(fig)
   summaries.append(dict(id=c['id'],title=c['title'],figure=name,frames=c['frames'],Umax=d['end'],kind=c['kind']))
   print('FIGURE',name,flush=True)
 pd.DataFrame(allrows).to_csv(R/'Data/all_frame_force_correspondence.csv',index=False)
 (R/'Data/figure_registry.json').write_text(json.dumps(summaries,indent=2));qa.save(R/'_tmp/marker_QA.jpg')
if __name__=='__main__':build()

