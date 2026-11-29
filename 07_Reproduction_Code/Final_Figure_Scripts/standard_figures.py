from pathlib import Path
import sys,inspect
sys.path.insert(0,str(Path(__file__).parent))
import tonight_plates as q
from tonight_plates import *
from matplotlib.collections import PolyCollection
from scipy.ndimage import binary_dilation
def letterstd(f,x,y,s):
 t=word(f,x,y,s,10.2,weight='bold',color='#18262d');t.set_gid('outer-panel')
def ttlstd(f,x,y,s,title=''):
 letterstd(f,x,y,s)
 if title:word(f,x+.034,y+.0015,title,8.9,weight='bold')
q.letter=letterstd;q.ttl=ttlstd
def alter(name,pairs):
 src=inspect.getsource(getattr(q,name))
 for oldtxt,newtxt in pairs:
  assert oldtxt in src,(name,oldtxt)
  src=src.replace(oldtxt,newtxt)
 exec(src,q.__dict__)
def one():
 def original_size_letter(f,x,y,s):
  label=word(f,x,y,s,13,weight='bold',color='#18262d');label.set_gid('outer-panel')
 q.letter=original_size_letter
 alter('one',[('a.hlines(mu,lo,hi,color=gold,lw=2.6);',"""a.vlines([lo,hi],0,mu,color=gray,ls=':',lw=.85,alpha=.72);a.hlines(mu,lo,hi,color=gold,lw=2.9);""")]);q.one()
 q.letter=letterstd
def two():
 alter('two',[
 ("f=fig(8.55)","f=fig(7.9)"),
 ("(.054,.105,.260,.396)),.006,.038,.36,.27","(.054,.105,.260,.379)),.006,.038,.36,.258"),
 ("# Reproduce one right-facing","word(f,.112,.301,'RR',8.5,ha='center',weight='bold');word(f,.254,.301,'RL',8.5,ha='center',weight='bold')\n # Reproduce one right-facing"),
 ("C=(1.47,sg*.60)","C=(1.47,sg*(.16+(.69-.16)*1.47/2.3))"),
 ("a.text(2.80,0,'$a_i$'","a.text(2.91,0,'$a_i$'"),
 ("'RL':[-23,30,12,1]","'RL':[-26,28,-9,14]"),
 ("xytext=(22.1,target)","xytext=(24.8,target)"),
 ("xlim=(0,24.6)","xlim=(0,27.2)"),
 ("a.set(xlabel='$U$ (mm)',ylabel='$x_i$ (mm)'","a.text(19.6,31,'20 mm',ha='right',fontsize=7.9,weight='bold',color=gray);a.set(xlabel='$U$ (mm)',ylabel='$x_i$ (mm)'"),
 ("a.annotate(nm,(u['U'],u['x1']),xytext=loc","a.annotate(nm,(u['U'],u['x1']),xytext=loc"),
 ("ttl(f,x-.085,.710","ttl(f,x-.085,.744"),
 ("k*.118,.77,.112,.183","k*.118,.790,.112,.18"),
 ("save(f,2)","legend(f,[(handle(ink),'Stable'),(handle(ink,'--'),'Unstable'),(handle(gray,':'),'Excluded'),(handle(gray,'-.'),'Fixed input')],4,.52,.696,8.25)\n save(f,2)")]);q.two()
def ends(a,case):
 # Both slit families have the same end modules. Use only the terminal region of the actual registered FE outline.
 name=case.split('_')[1];d=csv(base/('EXP_RR_'+name+'_reference_boundary.csv'))
 pts=d[['x1_mm','y1_mm','x2_mm','y2_mm']].to_numpy().reshape(-1,2,2)
 lo,hi=(25.,135.) if name=='TrBc' else (30.,140.)
 for top in [False,True]:
  seg=pts[(pts[:,:,1].min(1)>=hi-.001) if top else (pts[:,:,1].max(1)<=lo+.001)].copy()
  xcent=(seg[:,:,0].min()+seg[:,:,0].max())/2
  yy=seg[:,:,1].copy();xx=seg[:,:,0].copy()
  seg[:,:,0]=yy-(hi if top else 0)+(51 if top else 3)
  seg[:,:,1]=xx-xcent
  a.add_collection(LineCollection(seg,colors=ink,linewidths=.92))
 a.set(xlim=(-3,87),ylim=(-21,21),aspect='equal');a.axis('off')
def three():
 f=fig(8.05);head=csv(D/'Figure3_head_curves_plotted.csv')
 word(f,.012,.005,'$U/D_0$',8.3,weight='bold')
 for k,lab in enumerate(['0','0.11','0.30']):word(f,.117+k*.191,.006,lab,8.6,weight='bold',ha='center')
 centers=[((92,232),(90,132)),((83,237),(84,134)),((97,234),(104,126)),((101,235),(111,128))]
 for j,case in enumerate(['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']):
  titley=.039+j*.225;ttlstd(f,.010,titley,chr(97+j),case.replace('_','–'));ttlstd(f,.606,titley,chr(101+j))
  y=titley+.032;im=rgb(base/f'M3_{chr(97+j)}_photos_{case}.png');ranges=[(10,266),(279,536),(550,806)] if j%2==0 else [(19,274),(289,545),(559,815)]
  for k,(lo,hi) in enumerate(ranges):
   aa=photo(f,im.crop((lo,176 if j<2 else 179,hi,555 if j<2 else 557)),.014+k*.191,y,.183,.133)
   if k==0:
    for n,(cx,cy) in enumerate(centers[j]):aa.plot(cx,cy,marker='o',mfc='none',mec=[teal,wine][n],mew=1.3,ms=6)
    if j==0:
     yy1=centers[j][0][1];yy2=centers[j][1][1]
     aa.hlines([yy1,yy2],97,155,ls=':',lw=.8,color='white');aa.annotate('',xy=(153,yy1),xytext=(153,yy2),arrowprops=dict(arrowstyle='<->',lw=1.15,color='white',shrinkA=0,shrinkB=0));aa.text(162,(yy1+yy2)*.5,'$D_0$',fontsize=8,color='white',weight='bold',va='center')
  # Horizontal planform insets show the actual end modules in bottom-to-top order.
  gy=y+.137
  e=ax(f,.178,gy,.226,.044);ends(e,case)
  word(f,.161,gy+.017,'Bottom '+('crossbar' if j%2==0 else 'neck'),7.5,ha='right',va='center',weight='bold')
  word(f,.408,gy+.017,'Top '+('neck' if j%2==0 else 'crossbar'),7.5,va='center',weight='bold')
  a=ax(f,.687,y+.002,.282,.117)
  for i,col in [(1,teal),(2,wine)]:
   for m in ['AN','FEM','EXP']:
    v=head[(head['case']=='EXP_'+case)&(head.method==m)&(head.observer==f'h{i}/D0')]
    a.plot(v.abscissa,v.value,c=col,ls='' if m=='EXP' else '--' if m=='FEM' else '-',lw=1.3 if m=='FEM' else 1.65,marker='o' if m=='EXP' else None,ms=3.5,mfc='white',markevery=max(1,len(v)//17))
  if j==0:
   a.axvspan(.114,.118,color=gold,alpha=.52);a.axvline(.192,c=gray,ls=':',lw=1.25)
   a.annotate('Exp.',xy=(.116,.67),xytext=(.022,.84),fontsize=7.8,weight='bold',color=gold,arrowprops=dict(arrowstyle='-',lw=.8,color=gold))
   a.annotate('Model',xy=(.192,.71),xytext=(.242,.87),fontsize=7.8,weight='bold',color=gray,arrowprops=dict(arrowstyle='-',lw=.8,color=gray))
  a.set(xlim=(0,.64),ylim=(-.08,.98),xticks=[0,.3,.6],yticks=[0,.4,.8],ylabel='$h_i/D_0$')
  if j==3:a.set_xlabel('$U/D_0$')
 legend(f,[(handle(teal),'Lower'),(handle(wine),'Upper'),(handle(ink,'','o'),'Experiment'),(handle(ink),'Model'),(handle(ink,'--'),'FEM')],5,.50,.971,8.8)
 save(f,3)
def four():
 alter('four',[
 ("z,cmap=ListedColormap(wc)","z,rasterized=True,antialiased=False,cmap=ListedColormap(wc)"),
 ("a.scatter(8,wt,s=55","a.scatter([8,8],[3,5],s=32,marker='D',facecolors='none',edgecolors=ink,lw=1.1,zorder=5);a.scatter(8,wt,s=55"),
 (".51,.365,9.3)",".51,.339,8.9)\n legend(f,[(handle(ink,'','o'),'FEM section'),(handle(ink,'','D'),'Moment-rate sample'),(Line2D([],[],ls='',marker='*',mfc=gold,mec=ink,ms=8),'8/8-mm reference')],3,.50,.378,8.5)"),
 ("g=json.loads(jf(f'{ar}_T{wt}_B8_F_A050_MN.json').read_text())['geometry'];xy=", "full=json.loads(jf(f'{ar}_T{wt}_B8_F_A050_MN.json').read_text());g=full['geometry'];xy="),
 ("word(f,.125+j*.23,.668,ar+' '+str(wt)+'/8 mm'", """for site,col in [(1,teal),(2,wine)]:
   px,py=full['ref'][str(site)]['mouth_center'];a.plot(px,py,marker='o',ms=3,mec=col,mfc=col)
   a.annotate('S'+str(site),(px,py),xytext=(9,-2),textcoords='offset points',fontsize=7.8,color=col,weight='bold')
  word(f,.125+j*.23,.668,ar+' '+str(wt)+'/8 mm'"""),
 ("a.axhline(0,c=gray,lw=.8);a.set","a.axhline(0,c=gray,lw=1.0,ls='--');a.set"),
 ("linesegs(a,sim,'U',f'A{k}',c=c,lw=1.55);","""linesegs(a,sim,'U',f'A{k}',c=c,lw=1.7)
   for ix in np.where(sim.sample_role.to_numpy()=='event_after')[0]:
    if ix>0 and abs(sim.iloc[ix][f'A{k}']-sim.iloc[ix-1][f'A{k}'])>.04:
     h=sim.iloc[ix-1:ix+1];a.plot(h.U,h[f'A{k}'],c=c,lw=1.25,ls=':');a.plot(h.U.iloc[-1],h[f'A{k}'].iloc[-1],marker='o',mfc=c,mec=c,ms=3.4)
   """),
 ("a.set(xlabel='$U$ (mm)',ylabel='$A_i$'","a.axhline(.05,c=gray,ls=':',lw=.9);a.set(xlabel='$U$ (mm)',ylabel='$A_i$'"),
 ("(handle(ink,'','o'),'FEM')],4,.51,.966,8.8","(handle(teal,'','o'),'FEM lower'),(handle(wine,'','s'),'FEM upper')],5,.51,.966,8.1")]);q.four()
def strip(a,im):
 # Reproduce the colored strokes, including every gap in each outline, directly from the approved artwork.
 pixels=np.array(im.convert('RGB')).astype(int)
 color=(pixels.max(2)-pixels.min(2))>45
 h,w=color.shape
 colors=['#1a73a9','#d77620','#31865b','#80579b']
 palette=np.array([[24,116,173],[219,116,30],[50,134,95],[131,91,173]])
 idx=((pixels[:,:,None,:]-palette[None,None,:,:])**2).sum(3).argmin(2)
 for j,col in enumerate(colors):
  mask=color&(idx==j)
  # The original slit-color swatch straddles the axis origin in each cell.
  # Isolate its connected horizontal run before tracing the measured stroke.
  occupied=np.flatnonzero(mask[:,:max(12,w//7)].any(axis=0))
  if len(occupied) and occupied[0]<=2:
   run=np.split(occupied,np.where(np.diff(occupied)>1)[0]+1)[0]
   if run[-1]<w*.06:
    rows=np.where(mask[:,run].any(axis=1))[0]
    if len(rows):
     a.plot([.015*w,w],[np.mean(rows)]*2,color='#dbe2e5',lw=.6,zorder=0)
    mask[:,run]=False
  # A vertical-only enlargement preserves the original start and end abscissae.
  mask=binary_dilation(mask,structure=np.ones((3,1),bool))
  rects=[];prev=None;y0=0
  for y in range(h+1):
   ys=mask[y] if y<h else np.zeros(w,bool)
   edge=np.diff(np.r_[False,ys,False].astype('int8'));curr=tuple(zip(np.where(edge>0)[0],np.where(edge<0)[0]))
   if curr!=prev:
    if prev:rects.extend([[(lo,y0),(hi,y0),(hi,y),(lo,y)] for lo,hi in prev])
    y0=y;prev=curr
  if rects:a.add_collection(PolyCollection(rects,facecolors=col,edgecolors='none',antialiased=False))
 a.set(xlim=(0,w),ylim=(h,0));return w,h
q.strip=strip
def ticks6(src,x0,y0,width):
 fac=src.width/1164
 cropL=round((x0+16)*fac);cropR=cropL+width
 band=np.asarray(src.crop((cropL,round((y0+126)*fac),cropR,round((y0+141)*fac))).convert('L'))
 for y in range(len(band)):
  black=band[y]<80;ix=np.where(black)[0];runs=np.split(ix,np.where(np.diff(ix)>1)[0]+1)
  if len(runs)==4 and all(0<len(r)<=7 for r in runs):
   ticks=np.array([r.mean() for r in runs]);pitch=np.diff(ticks)
   if pitch.min()>width*.29 and pitch.max()<width*.36:return ticks
 raise ValueError(('No registered source ticks',x0,y0))
q.ticks6=ticks6
def six():
 alter('six',[
 ("ff.text(.045,.925,m['orbit_letter'],size=10.6","ff.text(.045,.925,m['orbit_letter'],size=9.5"),
 ("ff.text(.94,.925,m['display'],size=9,","ff.text(.44,.925,'$k='+{'e':'e','rpi':'r_2','mv':'m_v','mh':'m_h'}[m['native_to_target_action']]+'$',size=8,ha='center',va='top',color=ink);ff.text(.94,.925,m['display'],size=8.0,"),
 ("a1.imshow(strip,extent=[0,15,0,1],aspect='auto');a1.set(xlim=(0,15),xticks=[0,15],yticks=[]);","sw,sh=globals()['strip'](a1,strip);a1.set(xticks=ticks6(src,x0,y0,sw),xticklabels=['0','5','10','15'],yticks=[]);"),
 ("a1.tick_params(length=2,pad=1,labelsize=8.2,labelbottom=i==3)","a1.tick_params(length=2 if i==3 else 0,pad=1,labelsize=7.0,labelbottom=i==3)"),
 ("top+.037,.129,.059","top+.034,.130,.069"),
 ("top+.030,.065,.08","top+.030,.066,.085")]);q.six()
if __name__=='__main__':
 # Embed plotted glyph outlines so the Office SVG reader prints math subscripts
 # and superscripts with the same baseline and kerning as the publication plate.
 plt.rcParams['svg.fonttype']='path'
 for key in (sys.argv[1:] or ['1','2','3','4','6']):{'1':one,'2':two,'3':three,'4':four,'6':six}[key]()

