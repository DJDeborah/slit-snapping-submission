from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from tonight_plates import *
def tiny(a):
 a.tick_params(labelsize=7,length=2.2,pad=1);a.xaxis.label.set_size(7.7);a.yaxis.label.set_size(7.7);a.xaxis.labelpad=.5;a.yaxis.labelpad=.5
def tag(f,x,y,n,title=''):
 label=word(f,x,y,n,10.2,weight='bold');label.set_gid('outer-panel')
 if title:word(f,x+.029,y+.001,title,8.2,weight='bold')
def photo_record(f,ar,frs,x,y):
 for k,fr in enumerate(frs):
  photo(f,registered_frame(ar,fr),x+k*.136,y,.128,.106)
def selected_axes(f):
 d=csv(D/'selected_paths_prepared.csv')
 for row,ar in enumerate(['RR','RL']):
  z=d[d.case==ar+'_T8_B8'].reset_index(drop=True).copy()
  z['p']=z.reaction_model*1e4;z['E']=z.energy*1000
  ev=z[z.sample_role=='event_before'].iloc[-1];ix=z.index[(z.U-11.90387548).abs()<.000001].tolist()
  if ar=='RR':
   ids=[0,int((z.U-2.47481565).abs().idxmin()),int((z.U-12.).abs().idxmin()),len(z)-1]
  else:
   release=float(2.984615234756752);fold=float(3.0145100540352523)
   ids=[int(z.index[(np.isclose(z.U,release))&(z.sample_role=='event_before')][0]),int(z.index[(np.isclose(z.U,fold))&(z.sample_role=='event_after')][0]),ix[0],ix[-1]]
  for col in range(3):
   x=.374+col*.215;y=.044+row*.149;lab=chr(98+row*3+col);tag(f,x-.034,y-.040,lab,ar if col==0 else '')
   a=ax(f,x,y,.158,.091)
   for xx,co,ls in ([('U',ink,'-')] if col==0 else [('E',ink,'-')] if col==1 else [('x1',teal,'-'),('x2',wine,'--')]):
    for _,g in z.groupby('path_segment_id',sort=False):a.plot(g[xx],g.p,c=co,ls=ls,lw=1.15)
    events=z.index[(z.sample_role=='event_after')].tolist()
    for k in events:
     if k and abs(z.p[k]-z.p[k-1])>.015:
      a.plot(z[xx].iloc[k-1:k+1],z.p.iloc[k-1:k+1],ls=':',c=co,lw=1.1,zorder=4)
    for j,k in enumerate(ids):
     h=z.iloc[k];lab=('R' if ar=='RR' else 'L')+str(j+1)
     a.plot(h[xx],h.p,marker='o',ms=3.3,mec=co,mew=.7,mfc=co if ar=='RL' and j in [1,3] else 'white',ls='',zorder=5)
     if xx=='x2':continue
     pos=([(3,3),(-4,4),(0,-8),(-9,4)] if ar=='RR' else [(-8,4),(2,-9),(0,5),(1,-9)])[j]
     if ar=='RL' and col==0 and j in (1,2):lab+=(' / $P_2^+$' if j==1 else ' / $P_3^-$')
     a.annotate(lab,(h[xx],h.p),xytext=pos,textcoords='offset points',fontsize=6.7,weight='bold',bbox=dict(fc='white',ec='none',alpha=.85,pad=.1),zorder=6)
   if ar=='RL' and col==0:
    h=z[(np.isclose(z.U,3.0145100540352523))&(z.sample_role=='event_before')].iloc[0]
    a.plot(h.U,h.p,'o',ms=3.2,mec=ink,mfc='white',zorder=5)
    a.annotate('$P_2^-$',(h.U,h.p),xytext=(7.4,2.96),fontsize=7.1,arrowprops=dict(arrowstyle='-',color=gray,lw=.7))
   a.set(ylim=(-.12,3.13),yticks=[0,1,2,3])
   if col==0:a.set(xlabel='$U$ (mm)',ylabel=r'$10^4 P/E_*$',xlim=(-.5,25.8),xticks=[0,12,24])
   elif col==1:a.set(xlabel=r'$10^3 \Pi/E_*$',xlim=(-.13,5.9),xticks=[0,2,4])
   else:a.set(xlabel='$x_i$ (mm)',xlim=(-15,29),xticks=[-10,0,10,20])
   tiny(a)
def run():
 f=fig(8.05);plt.rcParams.update({'font.size':8,'xtick.labelsize':7.2,'ytick.labelsize':7.2})
 tag(f,.003,.004,'a','Two-slit specimens')
 word(f,.101,.031,'Reference',7.3,ha='center');word(f,.237,.031,'Loaded',7.3,ha='center')
 for j,(ar,frs) in enumerate([('RR',[180,1150]),('RL',[160,1280])]):
  y=.052+j*.12;word(f,.007,y+.048,ar,7.5,weight='bold');photo_record(f,ar,frs,.035,y)
 selected_axes(f)
 word(f,.328,.322,'$D_2=P_2^- - P_2^+$     $C_2=P_3^- - P_2^+$',7.3,weight='bold')
 legend(f,[(handle(teal),'Lower mouth'),(handle(wine,'--'),'Upper mouth')],2,.828,.322,7.2)
 tag(f,.003,.352,'j','Five-slit specimens')
 for k,n in enumerate([2,3,5]):
  x=.004+k*.104;photo(f,rgb(base/f'Sample{n}_CommonInput_Photo.png'),x,.398,.101,.124);word(f,x+.05,.529,str(n),8,weight='bold',ha='center')
 means=csv(D/'specimen5_means_recomputed.csv');evs=csv(base/'experimental_event_force_drops.csv')
 for k in range(5):
  rr,cc=divmod(k,3);x=.376+cc*.215;y=.385+rr*.124;tag(f,x-.036,y-.034,chr(107+k),'Specimen '+str(k+1))
  a=ax(f,x,y,.158,.071);d=csv(D/f'Sample{k+1}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=clr[k],lw=1.25)
  for ii,v in enumerate(evs[evs['sample']==k+1].itertuples()):
   a.axvline(v.U_before_mm,ls=':',c=gray,lw=.7)
   a.annotate('S'+str(v.slit_added),(v.U_before_mm,v.pre_force_median5_N),xytext=(v.U_before_mm+1.55,1.49-.42*(ii%2)),fontsize=6.6,weight='bold',va='center',bbox=dict(fc='white',ec='none',pad=.1),arrowprops=dict(arrowstyle='-',color=gray,lw=.6))
  if k==4:
   for v in means.itertuples():a.hlines(v.mean_N,v.U_start,v.U_end,color=gold,lw=2,ls='--')
  a.set(xlim=(0,16),ylim=(-.035,1.63),xticks=[0,8,16],yticks=[0,.8,1.6])
  if cc==0:a.set_ylabel('$P$ (N)')
  if rr:a.set_xlabel('Jaw travel (mm)')
  tiny(a)
 # Row three follows the original location of the marker record and the paired neck-width plots.
 marks=csv(D/'verified_marker_observations.csv');tag(f,.003,.623,'q','Transverse marker motion')
 a=ax(f,.072,.671,.225,.090);a.axhline(0,c=gray,lw=.8,ls='--')
 for n,col in enumerate(clr,1):
  q=marks[marks['sample']==n];a.errorbar(q.Ujaw_mm,q.marker_dx_mm,yerr=q.dx_bound_mm,c=col,fmt=['o','s','D','^','v'][n-1],ms=2.7,mfc='white',capsize=1.2,lw=.8,ls='none',label=str(n))
 a.set(xlim=(-.9,16),xticks=[0,8,16],xlabel='Jaw travel (mm)',ylabel='$x_M$ (mm)',yticks=[-20,0,10]);tiny(a)
 a.legend(ncol=5,loc='lower left',bbox_to_anchor=(-.22,1.0),fontsize=6.6,handlelength=.6,columnspacing=.4,handletextpad=.1,borderaxespad=0)
 curves=csv(D/'normalized_curves.csv')
 for k,tl in enumerate(['Normalized force','Lower-neck stress']):
  x=.403+k*.335;tag(f,x-.058,.623,'hi'[k],tl);a=ax(f,x,.671,.225,.09)
  for wd,col in [(5,gold),(8,teal),(10,wine)]:
   for _,g in curves[curves.wB_mm==wd].groupby('segment',sort=False):a.plot(g.u_U_over_H,g.f_RF_over_P0*(10/wd if k else 1),c=col,lw=1.25)
  a.set(xlabel='$U/H$',ylabel=r'$\widehat{\sigma}$' if k else '$P/P_0$',xlim=(0,.207),xticks=[0,.1,.2]);a.yaxis.set_major_locator(MaxNLocator(3));tiny(a)
 legend(f,[(handle(col),f'{wd} mm') for wd,col in [(5,gold),(8,teal),(10,wine)]],3,.669,.643,6.9)
 tag(f,.003,.823,'p','Five force records');a=ax(f,.063,.865,.192,.084)
 for n,col in enumerate(clr,1):
  d=csv(D/f'Sample{n}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=col,lw=1.05)
 a.set(xlim=(0,16),ylim=(-.04,1.6),xticks=[0,8,16],yticks=[0,.8,1.6],xlabel='Jaw travel (mm)',ylabel='$P$ (N)');tiny(a)
 tag(f,.290,.823,'r','Specimen 3 crossing')
 frames=R/'MultiSlit_Experimental_Demo_and_Branches_20261028/QA/TrackingReview'
 for j,fr in enumerate([2100,2640]):
  m=marks[(marks['sample']==3)&(marks.native_frame==fr)].iloc[0];im=rgb(frames/f'Sample3_native_f{fr}.png').crop((275,62,635,536));dr=ImageDraw.Draw(im);xx=m.x_native_px-275;yy=m.y_native_px-62;dr.ellipse((xx-8,yy-8,xx+8,yy+8),outline='#e68b1c',width=4);dr.text((xx+9,yy-24),'M2',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',38),fill='#ffcb66',stroke_width=2,stroke_fill=ink)
  sx=.294+j*.128;photo(f,im,sx,.853,.121,.099);word(f,sx+.060,.956,f'{m.marker_dx_mm:+.2f} mm',7.1,ha='center',weight='bold')
 ter=png(14)
 for k,(lab,rect) in enumerate([('Overhang',(0,.215,.455,1)),('Cascade',(.545,.215,1,1))]):
  x=.575+k*.213;tag(f,x,.823,'st'[k],lab);photo(f,crop(ter,rect),x,.858,.193,.095)
 save(f,5)
if __name__=='__main__':run()

