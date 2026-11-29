from pathlib import Path
import os,sys,json,io,subprocess,zipfile,re,math,difflib,shutil
from PIL import Image,ImageDraw,ImageFont,ImageOps
W=Path(__file__).parent
R=Path('F:/CodexOutputs'); O=R/'日常小问题/Ju_Professor_Review_20261129'
T=O/'_tmp'; plates=T/'plates'
for d in [T,plates,T/'qa',T/'pdf',T/'render_input',T/'mpl']:d.mkdir(parents=True,exist_ok=True)
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf8')
os.environ['MPLCONFIGDIR']=str(T/'mpl')
sys.path.insert(0,str(R/'Sequential_Snapping_FigureLogic_20261128/_tmp/deps'))
J=R/'Main_Figures_Ju_Revision_20261128';sys.path.insert(0,str(J/'Code'))
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch,Rectangle
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.ticker import MaxNLocator
from width_sections import FrozenKinematics,draw_section
old=R/'日常小问题/Ju_Figure_Review_20261129'; base=R/'Sequential_Snapping_full_revision_2026-11-19/Revision_2026-11-22/Data'
ppt=R/'Main_SI_Figures_Approved_20261129/_tmp/media'; f2=R/'日常小问题/Figure2_Rebuilt_20261118/Data'
D=old/'Data'; proc=R/'Figure_S16_Event_Thresholds_20261128/data'
source=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-11-28')
ink='#203140';teal='#087984';wine='#9b3f70';gold='#b56b18';gray='#6e7e88';light='#d7dfe3';clr=[teal,'#c37722',wine,'#467858','#695299'];classcolors=['#3f73a1',teal,'#c98726','#467858','#bb5c56','#8464a0']
plt.rcParams.update({'font.family':'Arial','font.size':9.5,'axes.labelsize':10,'axes.labelweight':'bold','axes.titleweight':'bold','axes.titlesize':10,'xtick.labelsize':9,'ytick.labelsize':9,'axes.spines.right':False,'axes.spines.top':False,'axes.edgecolor':'#79848d','axes.linewidth':.9,'axes.labelcolor':ink,'text.color':ink,'xtick.color':ink,'ytick.color':ink,'lines.linewidth':1.7,'legend.fontsize':9,'legend.frameon':False,'mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'none'})
def rgb(p):
 im=Image.open(p).convert('RGBA');o=Image.new('RGB',im.size,'white');o.paste(im,mask=im.getchannel('A'));return o
def crop(im,bb):
 return im.crop(tuple(round(v*(im.width if j%2==0 else im.height)) for j,v in enumerate(bb)))
def png(n):return rgb(ppt/f'image{n}.png')
def fig(h):return plt.figure(figsize=(7.14,h),facecolor='white')
def box(f,x,y,w,h):return [x,1-y-h,w,h]
def ax(f,x,y,w,h):
 a=f.add_axes(box(f,x,y,w,h));a.tick_params(length=3,pad=2);return a
def photo(f,im,x,y,w,h):
 a=ax(f,x,y,w,h);a.imshow(im,interpolation='lanczos');a.set_axis_off();return a
def word(f,x,y,t,sz=10,**kw):
 opts=dict(ha='left',va='top',fontsize=sz);opts.update(kw);return f.text(x,1-y,t,**opts)
def letter(f,x,y,s):
 label=word(f,x,y,s,13,weight='bold',color='#141a1d');label.set_gid('outer-panel')
def ttl(f,x,y,lab,t=''):
 letter(f,x,y,lab)
 if t:word(f,x+.034,y+.003,t,10.2,weight='bold')
def save(f,n):
 name='Fig'+str(n);f.savefig(plates/(name+'.png'),dpi=440,facecolor='white');f.savefig(plates/(name+'.pdf'))
 labels=[]
 for txt in f.texts:
  if txt.get_gid()=='outer-panel':
   labels.append(dict(x=txt.get_position()[0],y=1-txt.get_position()[1],s=txt.get_text(),size=txt.get_fontsize()));txt.set_visible(False)
 (plates/(name+'_labels.json')).write_text(json.dumps(labels));f.savefig(plates/(name+'_art.svg'),dpi=290);f.savefig(plates/(name+'_art.png'),dpi=300);plt.close(f)
 im=rgb(plates/(name+'.png'));im.thumbnail((1100,1180));im.save(T/'qa'/(name+'.jpg'),quality=94)
 print('Figure',n,flush=True)
def jf(s):return next((J/'Data').glob('*_'+s))
def csv(s):return pd.read_csv(s)
def linesegs(a,d,x,y,**kw):
 if 'path_segment_id' in d:
  groups=[z for _,z in d.groupby('path_segment_id',sort=False)]
 elif 'sample_role' in d:
  pos=[0]+[j for j in np.where(d.sample_role.to_numpy()=='event_after')[0] if j]+[len(d)];groups=[d.iloc[p:q] for p,q in zip(pos,pos[1:])]
 else:groups=[d]
 for g in groups:a.plot(g[x],g[y],**kw)
def legend(f,items,n,x,y,size=9.1):
 h=[v[0] for v in items];l=[v[1] for v in items]
 return f.legend(h,l,ncol=n,loc='upper center',bbox_to_anchor=(x,1-y),fontsize=size,handlelength=1.6,columnspacing=1.05,handletextpad=.38,borderaxespad=0)
def handle(c,ls='-',m=None):return Line2D([],[],c=c,ls=ls,marker=m,ms=4.2,mfc='white',lw=1.8)
def one():
 # Use the unaltered source slide as the compositor for b, d and e, including all vector strokes.
 inv=json.loads((R/'Main_SI_Figures_Approved_20261129/Evidence/ppt_inventory.json').read_text('utf8'))['slides'][0]['shapes']
 def coords(j):
  b=next(v for v in inv if v['index']==j)['box'];return np.array([int(b['off']['x']),int(b['off']['y']),int(b['ext']['cx']),int(b['ext']['cy'])])/36576000
 # Slide pixels and text overlays share the original square slide coordinates.
 im=rgb(R/'Main_SI_Figures_Approved_20261129/_tmp/ppt_render/slide_1.png');ss=im.size[0]
 ar=np.array(im);ii=np.where(np.any(ar<235,axis=2));out=(min(ii[1])-10,min(ii[0])-10,max(ii[1])+10,max(ii[0])+10)
 l,t,rt,bt=out;fw=(rt-l)/ss;fh=(bt-t)/ss;f=fig(7.14*fh/fw)
 photo(f,im.crop(out),0,0,1,1)
 def slot(j):
  x,y,ww,hh=coords(j);return ((x-l/ss)/fw,(y-t/ss)/fh,ww/fw,hh/fh)
 x,y,ww,hh=slot(2);a=photo(f,png(1),x,y,ww,hh)
 for xx,yy,txt in [(.09,.87,'Robotic finger'),(.58,.91,'Axial input $U$'),(.56,.12,'Transverse motion')]:
  a.text(xx,yy,txt,transform=a.transAxes,size=10,weight='bold',color=ink,bbox=dict(facecolor='white',edgecolor='none',alpha=.86,pad=1.8))
 a.annotate('',xy=(.762,.568),xytext=(.68,.22),xycoords='axes fraction',arrowprops=dict(arrowstyle='->',lw=1.45,color=ink));a.text(.024,.96,'a',fontsize=13,weight='bold',transform=a.transAxes,va='top')
 a.annotate('Reaction $P$',xy=(.416,.498),xytext=(.17,.34),xycoords='axes fraction',fontsize=9.8,weight='bold',color=ink,bbox=dict(fc='white',ec='none',alpha=.86,pad=1),arrowprops=dict(arrowstyle='->',lw=1.3,color=ink))
 x,y,ww,hh=slot(7)
 cover=f.add_axes(box(f,x,y,ww,hh),facecolor='white');cover.set_xticks([]);cover.set_yticks([]);[sp.set_visible(False) for sp in cover.spines.values()]
 # Explicit note stays in the caption. Draw only the original force-stage concept here.
 a=ax(f,x+.078*ww,y+.12*hh,.89*ww,.66*hh)
 a.plot([0,.16,.26,.44,.96,1.00,1.09,1.85,1.90,1.98,2.77,2.82,2.91,3.66],[.02,.87,1,.65,.62,.58,.41,.40,.39,.28,.27,.25,.16,.15],c=teal,lw=2.1)
 for lo,hi,mu,k in [(1.09,1.85,.405,1),(1.98,2.77,.275,2),(2.91,3.66,.155,3)]:
  a.hlines(mu,lo,hi,color=gold,lw=2.6);a.text((lo+hi)/2,mu+.087,f'$S_{k}$',ha='center',fontsize=10.8,weight='bold')
 a.set(xlabel='Shortening $U$',ylabel='Force $P$',xticks=[],yticks=[],xlim=(0,3.75),ylim=(0,1.08));letter(f,x+.008,y+.004,'c')
 save(f,1)
def two():
 f=fig(8.55);ttl(f,.012,.004,'a','Reference geometry');ttl(f,.379,.004,'b','Slit lips');ttl(f,.697,.004,'c','Rotations')
 # Original source drawing from the earlier high-resolution deck. Crop exactly at its white perimeter.
 ori=rgb(W/'earlier_geometry_source.png');photo(f,crop(ori,(.054,.105,.260,.396)),.006,.038,.36,.27)
 # Reproduce one right-facing slit at legible scale, with positive x to the right.
 a=ax(f,.389,.062,.276,.187);a.set(xlim=(-.65,3.1),ylim=(-1.12,1.12),aspect='equal');a.axis('off')
 for j,sg in enumerate([1,-1]):
  S=(0,sg*.16);RR=(2.3,sg*.69);C=(1.47,sg*.60)
  a.plot([S[0],RR[0]],[S[1],RR[1]],c=[teal,wine][j],lw=2.4);a.plot([C[0],C[0]],[C[1],C[1]+sg*.22],c=ink,lw=2)
  for v,st,dx in [(S,'S',-.24),(C,'C',0),(RR,'R',.12)]:
   a.plot(*v,'o',ms=3.8,c=ink);a.text(v[0]+dx,v[1]+sg*.25,'$'+st+'_i^{'+('+' if sg==1 else '-')+'}$',ha='center',va='center',fontsize=10.5)
 a.annotate('',xy=(2.81,.67),xytext=(2.81,-.67),arrowprops=dict(arrowstyle='<->',color=ink));a.text(2.80,0,'$a_i$',ha='left',va='center',size=10)
 a=ax(f,.675,.062,.313,.203);a.set(xlim=(-1.05,1.65),ylim=(-.28,1.8),aspect='equal');a.axis('off')
 for ang,col,lbl,xy in [(113,wine,r'$\widehat{\psi}_e$',(-.79,1.23)),(79,teal,r'$\widehat{\phi}_C$',(.35,1.34)),(14,gold,r'$\widehat{\chi}_i^+$',(1.04,.56)),(0,gray,'$x$',(1.48,-.20))]:
  v=np.deg2rad(ang);a.annotate('',xy=(1.38*np.cos(v),1.38*np.sin(v)),xytext=(0,0),arrowprops=dict(arrowstyle='->',color=col,lw=1.65));a.text(xy[0],xy[1],lbl,color=col,size=10.8)
  if ang:
   t=np.linspace(0,v,40);rad={113:.34,79:.56,14:.82}[ang];a.plot(rad*np.cos(t),rad*np.sin(t),lw=1.3,c=col)
 a.text(-.15,-.15,'C',size=10.3)
 b=csv(f2/'branch_points_prepared.csv');path=csv(D/'selected_paths_prepared.csv');rr=csv(f2/'U20_representative_states.csv')
 for j,ar in enumerate(['RR','RL']):
  x=.098+j*.506;ttl(f,x-.085,.337,'de'[j],ar);a=ax(f,x,.385,.372,.223);case=ar+'_T8_B8'
  for typ in ['inadmissible','outside_domain','unstable','marginal','stable']:
   for _,z in b[(b.case==case)&(b.status==typ)].groupby('segment_id',sort=False):
    z=z.sort_values('order_in_trace')
    for i,col in [(1,teal),(2,wine)]:
     inad=typ in ['inadmissible','outside_domain'];a.plot(z.U,z['x'+str(i)],c='#b1b9c0' if inad else col,ls=':' if inad else '-' if typ=='stable' else '--',lw=.75 if inad else 1.05,alpha=.65)
  for _,g in path[path.case==case].groupby('path_segment_id',sort=False):
   for k,col in [(1,teal),(2,wine)]:a.plot(g.U,g['x'+str(k)],c=gold,lw=3.8);a.plot(g.U,g['x'+str(k)],c=col,lw=1.35)
  fe=csv(f2/(case+'_FEM.csv')).iloc[::18]
  for k,col in [(1,teal),(2,wine)]:a.plot(fe.U,fe['x'+str(k)],ls='',marker='o',ms=2.8,mec=col,mfc='white',mew=.7)
  a.axvline(20,lw=1.05,c=gray,ls='-.');a.axhline(0,c=gray,ls=':',lw=.8)
  events=json.loads((f2/(case+'__arc__fresh.json')).read_text())['events']
  for ev in events:
   if ev['event'] not in ['release_1','lambda','release_2']:continue
   u,v=ev['before'],ev['after']
   for obs,col in [(1,teal),(2,wine)]:
    key='x'+str(obs)
    if abs(u[key]-v[key])>.1:a.annotate('',xy=(v['U'],v[key]),xytext=(u['U'],u[key]),arrowprops=dict(arrowstyle='-|>',color=col,lw=1.15,mutation_scale=9,shrinkA=0,shrinkB=0))
   if ar=='RR' and ev['event']!='release_1':continue
   nm={('RR','release_1'):'E1',('RL','release_1'):'E2',('RL','lambda'):'F',('RL','release_2'):'E3'}.get((ar,ev['event']))
   if nm:
    loc={'E1':(2.7,17),'E2':(.4,17),'F':(6.0,-12),'E3':(10,28)}[nm]
    a.annotate(nm,(u['U'],u['x1']),xytext=loc,fontsize=8.4,weight='bold',bbox=dict(fc='white',ec='none',pad=.4,alpha=.9),arrowprops=dict(arrowstyle='-',color=ink,lw=.8))
  for row in rr[rr.case==case].itertuples():
   num=['CC','OC','CO','OO'].index(row.chart)+1;lab=('R' if ar=='RR' else 'L')+str(num);mk='*' if row.selected_at_U20 else 'x' if row.status=='inadmissible' else '^' if row.status=='unstable' else 'o';co=gold if row.selected_at_U20 else wine if row.status=='inadmissible' else ink
   for yy in [row.x1,row.x2]:a.plot(20,yy,marker=mk,ls='',ms=7 if mk=='*' else 4.4,mec=co,mfc=co if mk=='*' else 'white',mew=1,zorder=7)
   target={'RR':[-25,30,8,20],'RL':[-23,30,12,1]}[ar][num-1]
   a.annotate(lab,(20,row.x1),xytext=(22.1,target),fontsize=8,weight='bold',color=co,bbox=dict(fc='white',ec='none',alpha=.9,pad=.1),arrowprops=dict(arrowstyle='-',color=co,lw=.65))
  a.set(xlabel='$U$ (mm)',ylabel='$x_i$ (mm)',xlim=(0,24.6),ylim=(-34,34),xticks=[0,6,12,18,24],yticks=[-30,0,30])
  ttl(f,x-.085,.710,'fg'[j],ar+' at $U=20$ mm');model=FrozenKinematics(f2/(case+'_model.json'))
  for k,(_,z) in enumerate(rr[rr.case==case].iterrows()):
   aa=ax(f,x-.077+k*.118,.77,.112,.183);q=np.fromstring(z.q,sep=';')
   lcol=gold if z.selected_at_U20 else wine if z.status=='inadmissible' else '#496476'
   draw_section(aa,model,q,origin=model.ref['B']*model.S,facecolor='#f1d1a0' if z.selected_at_U20 else '#e7eef1',edgecolor=lcol,linewidth=.8,arm_width=1,marker_size=3)
   aa.set(xlim=(-39,40),ylim=(-4,106));aa.axis('off');aa.set_title(('R' if ar=='RR' else 'L')+str(k+1)+' · '+z.chart,fontsize=9.2,pad=1,color=lcol)
 legend(f,[(handle(teal),'Lower'),(handle(wine),'Upper'),(handle(gold),'Selected'),(handle(gray,'','o'),'FEM')],4,.52,.664,9.1)
 save(f,2)
def three():
 f=fig(8.05);head=csv(D/'Figure3_head_curves_plotted.csv')
 # The two end sketches at the top of the original source.
 source16=png(16);photo(f,crop(source16,(.139,.026,.361,.047)),.093,.005,.420,.049)
 word(f,.017,.060,'$U/D_0$',9,weight='bold')
 for k,lab in enumerate(['0','0.11','0.30']):word(f,.1025+k*.191,.071,lab,9.3,weight='bold',ha='center')
 for j,case in enumerate(['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']):
  y=.123+j*.208;ttl(f,.010,y-.031,chr(97+j),case.replace('_','–'));ttl(f,.606,y-.031,chr(101+j))
  im=rgb(base/f'M3_{chr(97+j)}_photos_{case}.png')
  ranges=[(10,266),(279,536),(550,806)] if j%2==0 else [(19,274),(289,545),(559,815)]
  for k,(lo,hi) in enumerate(ranges):photo(f,im.crop((lo,176 if j<2 else 179,hi,555 if j<2 else 557)),.011+k*.191,y,.183,.149)
  a=ax(f,.69,y+.001,.285,.123)
  for i,col in [(1,teal),(2,wine)]:
   for m in ['AN','FEM','EXP']:
    v=head[(head['case']=='EXP_'+case)&(head.method==m)&(head.observer==f'h{i}/D0')];a.plot(v.abscissa,v.value,c=col,ls='' if m=='EXP' else '--' if m=='FEM' else '-',lw=1.25,marker='o' if m=='EXP' else None,ms=3.5,mfc='white',markevery=max(1,len(v)//17))
  if j==0:
   a.axvspan(.114,.118,color=gold,alpha=.45);a.axvline(.192,c=gray,ls=':',lw=1.2);a.text(.146,.76,'Transfer',fontsize=8,color=ink)
  a.set(xlim=(0,.64),ylim=(-.08,.95),xticks=[0,.3,.6],yticks=[0,.4,.8],ylabel='$h_i/D_0$')
  if j==3:a.set_xlabel('$U/D_0$')
 legend(f,[(handle(teal),'Lower'),(handle(wine),'Upper'),(handle(ink,'','o'),'Experiment'),(handle(ink),'Model'),(handle(ink,'--'),'FEM')],5,.51,.966,9)
 save(f,3)
def four():
 f=fig(8.05);wd=csv(base/'state_words_578.csv');reg=csv(proc/'event_thresholds.csv');mom=csv(jf('interaction.csv'))
 wc=['#bbdedb','#dbafc6','#507e9b','#dfb264'];seq=['00>10','00>01','00>10>01','00>10>11']
 for j,(ar,wt) in enumerate([('RR',2),('RL',4)]):
  x=.11+j*.50;ttl(f,x-.099,.005,'ab'[j],ar+' opening sequence')
  # Fixed axes leave room underneath for the legend and the physical section.
  a=ax(f,x,.058,.335,.233);sub=wd[wd.architecture==ar].copy();sub['code']=sub.word_0p05.map(dict(zip(seq,range(4))));z=sub.pivot(index='wT_mm',columns='wB_mm',values='code').sort_index().sort_index(axis=1)
  assert z.size==289 and z.notna().all().all()
  a.pcolormesh(np.arange(1.75,10.26,.5),np.arange(1.75,10.26,.5),z,cmap=ListedColormap(wc),norm=BoundaryNorm(np.arange(-.5,4.5),4));a.axvline(8,c=ink,ls='--',lw=.8,alpha=.8);a.axhline(wt,c=ink,ls=':',lw=.9);a.scatter(8,8,s=79,c=gold,edgecolors=ink,marker='*',zorder=4);a.scatter(8,wt,s=55,c='white',edgecolors=ink,lw=1.5,marker='o');a.set(xlabel=r'$w_B$ (mm)',ylabel=r'$w_T$ (mm)',xticks=[2,4,6,8,10],yticks=[2,4,6,8,10])
 legend(f,[(Patch(fc=c),l) for c,l in zip(wc,['Lower only','Upper only','Lower → upper','Lower → both'])],4,.51,.365,9.3)
 ttl(f,.014,.424,'c','Terminal necks');ttl(f,.514,.424,'d','Upper contact moment rate')
 # Display both original FEM boundary outlines, neck widths dimensioned at true stations in panel c.
 for j,(ar,wt) in enumerate([('RR',2),('RL',4)]):
  g=json.loads(jf(f'{ar}_T{wt}_B8_F_A050_MN.json').read_text())['geometry'];xy=np.array(g['X']);lookup=dict(zip(g['labels'],xy));segments=[np.array([lookup[i],lookup[k]]) for i,k in g['boundary']]
  a=ax(f,.022+j*.23,.469,.209,.192);a.add_collection(LineCollection(segments,colors=ink,linewidths=.85));a.update_datalim(xy);a.autoscale_view();a.set_aspect('equal');a.axis('off')
  ylo=xy[:,1].min();yhi=xy[:,1].max()
  for end,yy,sym in [('T',137.5,wt),('B',22.5,8)]:
   xs=[]
   for line in segments:
    u,v=line
    if min(u[1],v[1])<=yy<max(u[1],v[1]):xs.append(u[0]+(v[0]-u[0])*(yy-u[1])/(v[1]-u[1]))
   if xs:
    lo,hi=min(xs),max(xs);assert abs(hi-lo-sym)<.02,(ar,end,yy,hi-lo,sym)
    a.plot([lo,hi],[yy,yy],color=gold,lw=3);a.annotate(r'$w_'+end+'$',xy=((lo+hi)/2,yy),xytext=(14,3 if end=='T' else -4),textcoords='offset points',fontsize=9,color=ink,arrowprops=dict(arrowstyle='-',lw=.8,color=gray))
  word(f,.125+j*.23,.668,ar+' '+str(wt)+'/8 mm',9,ha='center',weight='bold')
 a=ax(f,.626,.478,.342,.154);s=mom[(mom.U_mm==6)&(mom.wB==8)&(mom.wT.isin([3,5]))].sort_values(['family','wT'],ascending=[False,True]);assert len(s)==4
 for idx,(key,c,lab,mk) in enumerate([('frozen_lower',gray,'Direct','o'),('induced',teal,'Lower opening','s'),('total',wine,'Total','D')]):
  a.plot(np.arange(4)+(idx-1)*.14,s[key]*1e4,ls='',marker=mk,c=c,ms=5.5,label=lab)
 a.axhline(0,c=gray,lw=.8);a.set(xlim=(-.45,3.45),xticks=np.arange(4),xticklabels=[f'{v.family}\n{v.wT:g}/8' for v in s.itertuples()],ylabel=r'$10^4\,dp_2/dU$');a.set_yticks([-2,0,2])
 legend(f,[(Line2D([],[],c=c,marker=mk,ls='',ms=5.5),lab) for c,mk,lab in [(gray,'o','Direct'),(teal,'s','Lower opening'),(wine,'D','Total')]],3,.75,.673,8.7)
 for j,(ar,wt) in enumerate([('RR',2),('RL',4)]):
  x=.11+j*.5;ttl(f,x-.099,.726,'ef'[j],f'{ar}   $(w_T,w_B)=({wt},8)$ mm');a=ax(f,x,.781,.335,.133)
  case=reg[(reg.architecture==ar)&(reg.parameter=='wT')&(reg.parameter_value_mm==wt)].iloc[0].case_id;sim=csv(proc/'source_paths'/(case+'.csv'));fe=csv(jf(f'{ar}_T{wt}_B8_F_A050_MN.csv'))
  for k,c in [(1,teal),(2,wine)]:
   linesegs(a,sim,'U',f'A{k}',c=c,lw=1.55);a.plot(fe.U.iloc[::12],fe[f'A{k}'].iloc[::12],ls='',marker=['o','s'][k-1],ms=3.4,mfc='white',mec=c)
  a.set(xlabel='$U$ (mm)',ylabel='$A_i$',xlim=(0,24.4),ylim=(-.09,1.82),xticks=[0,8,16,24],yticks=[0,.8,1.6])
 legend(f,[(handle(teal),'Lower'),(handle(wine),'Upper'),(handle(ink),'Model'),(handle(ink,'','o'),'FEM')],4,.51,.966,8.8)
 save(f,4)
def model_axes(a,ar,c):
 sel=csv(D/'selected_paths_prepared.csv');z=sel[sel.case==ar+'_T8_B8'].copy();z['p']=z.reaction_model*1e4;z['e']=z.energy*100
 for k,col,ls in ([('U',ink,'-')] if c==0 else [('e',ink,'-')] if c==1 else [('x1',teal,'-'),('x2',wine,'--')]):
  for _,g in z.groupby('path_segment_id',sort=False):a.plot(g[k],g.p,c=col,ls=ls,lw=1.65)
  for ix in np.where(z.sample_role.to_numpy()=='event_after')[0]:
   if ix>0:
    q=z.iloc[ix-1:ix+1];a.plot(q[k],q.p,ls=':',c=col,lw=1.45)
    a.plot(q.iloc[0][k],q.iloc[0].p,marker='o',ms=4,mfc='white',mec=col,ls='')
    a.plot(q.iloc[1][k],q.iloc[1].p,marker='o',ms=3.8,mfc=col,mec=col,ls='')
 if c==0:a.set(xlabel='$U$ (mm)',xlim=(0,25),xticks=[0,12,24])
 elif c==1:a.set_xlabel(r'$10^2\,\Pi/E_*$')
 else:a.set_xlabel('$x_i$ (mm)');a.xaxis.set_major_locator(MaxNLocator(4))
 if c==0:a.set_ylabel(r'$10^4\,P/E_*$')
 if c==0 and ar=='RL':
  rr=csv(D/'recovery_complete_effect_sizes.csv');e=rr[np.isclose(rr.wT_mm,8)].iloc[0]
  a.plot([e.U2_mm,e.U2_mm,e.U3_mm],[e.P2_pre*1e4,e.P2_post*1e4,e.P3_pre*1e4],'o',ms=3.6,mfc='white',mec=gold)
  for x,y,lab,dx,dy in [(e.U2_mm,e.P2_pre*1e4,'$P_2^-$',8,7),(e.U2_mm,e.P2_post*1e4,'$P_2^+$',7,-10),(e.U3_mm,e.P3_pre*1e4,'$P_3^-$',11,8)]:
   a.annotate(lab,(x,y),xytext=(dx,dy),textcoords='offset points',fontsize=8.4,color=ink,weight='bold',bbox=dict(fc='white',ec='none',pad=.1,alpha=.87),arrowprops=dict(arrowstyle='-',color=gray,lw=.75))
def registered_frame(ar,frame):
 folder=base.parent/'Annotated_Individual_Videos/Metadata';meta=next(x for x in folder.glob(f'CC_TwoSlits_{ar}_*_EXP.json') if 'mapping' not in x.name);dt=json.loads(meta.read_text('utf8'));p=Path(dt['source_video'])
 # Use frame number as recorded, against the original stream.
 buf=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(p),'-vf',f'select=eq(n\\,{frame})','-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'])
 im=Image.open(io.BytesIO(buf)).convert('RGB');src=dt['source_crop_xyxy'];im=im.crop(src).transpose(Image.Transpose.ROTATE_180)
 points=csv(folder/(meta.stem+'_source_tracking.csv'));row=points[points.frame==frame].iloc[0];draw=ImageDraw.Draw(im);ft=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',37)
 for i,c in [(1,'#28b9cd'),(2,'#ffab51')]:
  assert row[f'P{i}_detected']==1
  x=src[2]-1-row[f'P{i}_x_px'];y=src[3]-1-row[f'P{i}_y_px'];draw.ellipse((x-7,y-7,x+7,y+7),outline=c,width=3)
  dx=13 if x<im.width*.65 else -56;draw.text((x+dx,y-21),f'P{i}',font=ft,fill=c,stroke_width=2,stroke_fill='#172127')
 return im
def five_a():
 f=fig(7.9);ttl(f,.012,.003,'a','Two-slit specimens')
 for j,(ar,frs) in enumerate([('RR',[180,1150]),('RL',[160,1280])]):
  word(f,.251+j*.50,.047,ar,10,ha='center',weight='bold')
  for k,fr in enumerate(frs):
   x=.036+j*.50+k*.215;photo(f,registered_frame(ar,fr),x,.08,.20,.18);word(f,x+.1,.266,['Reference','Loaded'][k],9.2,ha='center')
 for rr,ar in enumerate(['RR','RL']):
  for cc in range(3):
   x=.089+cc*.33;y=.347+rr*.186;ttl(f,x-.080,y-.048,chr(98+rr*3+cc),ar if cc==0 else '');a=ax(f,x,y,.225,.118);model_axes(a,ar,cc)
 legend(f,[(handle(teal),'Lower mouth'),(handle(wine,'--'),'Upper mouth')],2,.77,.718,8.8)
 cc=csv(D/'normalized_curves.csv');ws=[5,8,10];colors=[gold,teal,wine]
 for j,t in enumerate(['Force','Lower-neck stress']):
  x=.111+j*.497;ttl(f,x-.10,.761,'hi'[j],t);a=ax(f,x,.812,.34,.104)
  for ww,col in zip(ws,colors):
   for _,q in cc[cc.wB_mm==ww].groupby('segment',sort=False):a.plot(q.u_U_over_H,q.f_RF_over_P0*(10/ww if j else 1.),lw=1.55,c=col)
  a.set(xlabel='$U/H$',ylabel=r'$\widehat{\sigma}$' if j else '$P/P_0$',xlim=(0,.206),xticks=[0,.1,.2]);a.yaxis.set_major_locator(MaxNLocator(3))
 legend(f,[(handle(c),f'$w_B={i}$ mm') for c,i in zip(colors,ws)],3,.5,.968,9)
 save(f,'5a')
def five_b():
 f=fig(8.65);marks=csv(D/'verified_marker_observations.csv');means=csv(D/'specimen5_means_recomputed.csv')
 # Left, center and right columns have identical axes widths on both rows.
 ttl(f,.012,.003,'j','Five-slit specimens')
 for j,n in enumerate([2,3,5]):
  x=.061+j*.329;photo(f,rgb(base/f'Sample{n}_CommonInput_Photo.png'),x,.038,.229,.134);word(f,x+.115,.177,f'Specimen {n}',9.4,ha='center',weight='bold')
 for k in range(6):
  rr,cc=divmod(k,3);x=.083+cc*.33;y=.274+rr*.173
  ttl(f,x-.075,y-.041,chr(107+k),'Specimen '+str(k+1) if k<5 else 'Overlay')
  a=ax(f,x,y,.227,.102)
  for j in ([k] if k<5 else list(range(5))):
   d=csv(D/f'Sample{j+1}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=clr[j],lw=1.65 if k<5 else 1.5)
  if k<5:
   evs=csv(base/'experimental_event_force_drops.csv')
   for idx,v in enumerate(evs[evs['sample']==k+1].itertuples()):
    a.axvline(v.U_before_mm,ls=':',lw=.85,c=gray,alpha=.72)
    a.annotate('S'+str(v.slit_added),(v.U_before_mm,v.pre_force_median5_N),xytext=(v.U_before_mm+1.3,1.45-.38*(idx%2)),fontsize=8.2,weight='bold',va='center',bbox=dict(fc='white',ec='none',pad=.1),arrowprops=dict(arrowstyle='-',color=gray,lw=.78))
  if k==4:
   for v in means.itertuples():a.hlines(v.mean_N,v.U_start,v.U_end,color=gold,lw=2.4,linestyles='--')
  a.set(xlim=(0,16),ylim=(-.03,1.62),xticks=[0,8,16],yticks=[0,.8,1.6])
  if rr:a.set_xlabel('$U_{jaw}$ (mm)',labelpad=0)
  if cc==0:a.set_ylabel('$P$ (N)',labelpad=0)
 ttl(f,.011,.620,'q','Marker displacement');ttl(f,.513,.620,'r','Specimen 3')
 a=ax(f,.099,.671,.338,.121);a.axhline(0,c=gray,lw=.9,ls='--')
 for n,col in enumerate(clr,1):
  d=marks[marks['sample']==n];a.errorbar(d.Ujaw_mm,d.marker_dx_mm,yerr=d.dx_bound_mm,c=col,fmt=['o','s','D','^','v'][n-1],ms=3.8,mfc='white',capsize=2,lw=1,ls='none',label=str(n))
 a.set(xlim=(-.8,16),xticks=[0,8,16],xlabel='$U_{jaw}$ (mm)',ylabel='$x_M$ (mm)',yticks=[-20,0,10])
 frames=R/'MultiSlit_Experimental_Demo_and_Branches_20261028/QA/TrackingReview'
 for k,fr in enumerate([2100,2640]):
  m=marks[(marks['sample']==3)&(marks.native_frame==fr)].iloc[0];im=rgb(frames/f'Sample3_native_f{fr}.png').crop((275,62,635,536))
  dr=ImageDraw.Draw(im);x=m.x_native_px-275;y=m.y_native_px-62;dr.ellipse((x-8,y-8,x+8,y+8),outline='#e68b1c',width=3);dr.text((x+12,y-21),'M2',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',34),fill='#ffd278',stroke_width=2,stroke_fill='#382614')
  sx=.529+k*.231;photo(f,im,sx,.650,.209,.145);word(f,sx+.104,.800,f'{m.marker_dx_mm:+.2f} mm',9.2,ha='center',weight='bold')
 a.legend(ncol=5,loc='upper left',bbox_to_anchor=(-.04,1.05),fontsize=8.6,handlelength=.8,columnspacing=.47,handletextpad=.16,borderaxespad=0)
 # Physically independent photographs are displayed as the source visual analogy.
 t=png(14)
 for j,(lab,which) in enumerate([('Overhanging terrace',(0,.215,.455,1)),('Terraced cascade',(.545,.215,1,1))]):
  x=.012+j*.499;ttl(f,x,.851,'st'[j],lab);photo(f,crop(t,which),x+.012,.880,.460,.116)
 save(f,'5b')
def six():
 f=fig(8.1);sl=rgb(R/'Main_SI_Figures_Approved_20261129/_tmp/ppt_render/slide_5.png')
 # Get the complete geometry layout from the original slide bounding boxes.
 inv=json.loads((R/'Main_SI_Figures_Approved_20261129/Evidence/ppt_inventory.json').read_text('utf8'))['slides'][4]['shapes'];ds=[d['box'] for d in inv if d['index'] in [2,4,5,6,9]]
 xs=[int(q['off']['x'])/36576000 for q in ds];ys=[int(q['off']['y'])/36576000 for q in ds]
 xe=[x+int(q['ext']['cx'])/36576000 for x,q in zip(xs,ds)];ye=[y+int(q['ext']['cy'])/36576000 for y,q in zip(ys,ds)]
 ttl(f,.011,.004,'a','Lower and upper units');photo(f,crop(sl,(min(xs),min(ys),max(xe),max(ye))),.01,.041,.35,.223)
 mp=json.loads((R/'RL_Sequence_MainSI_Video_20261028/Sequence/Analysis/experimental16_motion_mapping.json').read_text('utf8'))['cells']
 ops=['$e$','$R_2$','$m_v$','$m_h$'];ttl(f,.38,.004,'b','Placements');a=ax(f,.408,.057,.182,.161)
 for m in mp:
  xx=m['column_upper']-1;yy=m['row_lower']-1;cl=m['orbit_letter'];a.add_patch(Rectangle((xx,yy),1,1,facecolor=classcolors[ord(cl)-65],alpha=.24,edgecolor='white'));a.text(xx+.5,yy+.5,cl,ha='center',va='center',size=9.5,weight='bold')
 a.set(xlim=(0,4),ylim=(4,0),aspect='equal',xticks=np.arange(4)+.5,yticks=np.arange(4)+.5,xticklabels=ops,yticklabels=ops);a.tick_params(length=0);[v.set_visible(False) for v in a.spines.values()]
 ttl(f,.646,.004,'c','Numerical force');a=ax(f,.728,.061,.247,.151)
 prov=json.loads(Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence\Final_Manuscript_Integration_20261021\Analysis\symmetry_0577_metric_provenance.json').read_text('utf8'));reps=['snap4_u0_l0','snap4_u0_lm1','snap4_u0_lr2','snap4_u0_lm2','snap4_ur2_l0','snap4_ur2_lm1']
 for mm in prov['rows']:
  cl=mm['orbit'];col=classcolors[ord(cl)-65]
  for name in mm['members'].split('; '):
   z=csv(D/(name+'_force.csv'));z=z[z.compression_disp<=15];a.plot(z.compression_disp,z.compression_force,c=col,lw=1.65 if name in reps else .85,alpha=1 if name in reps else .52)
 a.set(xlim=(0,15),xlabel='$U$ (mm)',ylabel='$P$ (N)',xticks=[0,5,10,15],yticks=[0,100,200]);a.legend([handle(c) for c in classcolors],list('ABCDEF'),ncol=3,fontsize=7.8,loc='upper left',handlelength=.65,handletextpad=.25,columnspacing=.35,borderaxespad=.1)
 ttl(f,.012,.296,'d','Ordered lower and upper placements');word(f,.57,.345,'Upper placement $g_U$',10,ha='center',weight='bold')
 src=png(19);xstarts=[85,356,626,896];ystarts=[59,218,377,535]
 for k in range(4):word(f,.195+k*.225,.380,ops[k],11,ha='center',weight='bold')
 # All 16 state strips and silhouettes are direct crops from the source; only their headers and common axes are reset.
 for m in mp:
  i=m['row_lower']-1;j=m['column_upper']-1;left=.081+j*.225;top=.411+i*.125;cw=.219;ch=.12
  if j==0:word(f,.042,top+.048,ops[i],10.8,ha='center',weight='bold')
  ff=ax(f,left,top,cw,ch);ff.set(xlim=(0,1),ylim=(0,1));ff.set_xticks([]);ff.set_yticks([])
  for v in ff.spines.values():v.set_visible(True);v.set_color('#afbac2');v.set_linewidth(.8)
  ff.text(.045,.925,m['orbit_letter'],size=10.6,weight='bold',va='top');ff.text(.94,.925,m['display'],size=9,weight='bold',ha='right',va='top',color=teal if m['display']=='EXP' else gray)
  x0=xstarts[j];y0=ystarts[i]
  def rect(x1,y1,x2,y2):return crop(src,(x1/1164,y1/800,x2/1164,y2/800))
  # Extract the original state strips between shared 0 and 15 mm endpoints and re-render at one common width.
  strip=rect(x0+16,y0+28,x0+181,y0+119);a1=ax(f,left+.012,top+.037,.129,.059);a1.imshow(strip,extent=[0,15,0,1],aspect='auto');a1.set(xlim=(0,15),xticks=[0,15],yticks=[]);a1.tick_params(length=2,pad=1,labelsize=8.2,labelbottom=i==3);a1.spines['left'].set_visible(False)
  silhouette=rect(x0+184,y0+16,x0+257,y0+137);photo(f,silhouette,left+.148,top+.030,.065,.08)
 word(f,.018,.666,'Lower placement $g_L$',9.5,ha='center',rotation=90,va='center',weight='bold')
 word(f,.53,.926,'Jaw travel $U$ (mm)',9.8,ha='center',weight='bold')
 legend(f,[(handle(c),'$S_'+str(j+1)+'$') for j,c in enumerate(['#1a73a9','#d77620','#31865b','#80579b'])]+[(handle(ink),'Rapid'),(handle(ink,'--'),'Passive')],6,.5,.966,9.1)
 save(f,6)
if __name__=='__main__':
 funcs={'1':one,'2':two,'3':three,'4':four,'5a':five_a,'5b':five_b,'6':six}
 for n in (sys.argv[1:] or list(funcs)):funcs[n]()
