from pathlib import Path
import os,sys,json,shutil,hashlib,re,io,math
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129')
P=Path(r'F:\CodexOutputs\日常小问题\Sequential_Snapping_Submission_20261129')
J=Path(r'F:\CodexOutputs\日常小问题\Ju_Professor_Review_20261129')
V=Path(r'F:\CodexOutputs\Snapback_ForceDrop_Correspondence_20261129\Video_Overlay_Revision')
PRE=Path(r'F:\CodexOutputs\Snapback_Slit_Black_MainSI_20261129')
SRC=J/'_tmp/source'
D=Path(r'F:\CodexOutputs\日常小问题\Ju_Figure_Review_20261129\Data')
os.environ['MPLCONFIGDIR']=str(O/'_tmp/mpl')
import numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter,MaxNLocator
from matplotlib.lines import Line2D
import fitz
INK='#203140';TEAL='#087984';WINE='#9b3f70';GOLD='#b56b18';GRAY='#6e7e88'
SPEC=[TEAL,'#c37722',WINE,'#467858','#695299']
CLASS=['#3f73a1',TEAL,'#c98726','#467858','#bb5c56','#8464a0']
SITE=['#1a73a9','#d77620','#31865b','#80579b']
plt.rcParams.update({'font.family':'Arial','font.size':14,'axes.labelsize':15,'axes.labelweight':'normal','axes.titleweight':'bold','xtick.labelsize':12,'ytick.labelsize':12,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GRAY,'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'pdf.fonttype':42,'svg.fonttype':'path'})
W=6000
MAN={'figures':{},'pages':{},'colors':{'lower_upper':[TEAL,WINE],'specimens_1_to_5':SPEC,'classes_A_to_F':CLASS,'sites_1_to_4':SITE},'source':str(P),'notation_checks':[]}
FONT=lambda n,b=False:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf',round(n))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sci(a,which,power):
 fm=ScalarFormatter(useMathText=True);fm.set_scientific(True);fm.set_powerlimits((power,power));fm.set_useOffset(False)
 getattr(a,which+'axis').set_major_formatter(fm)
 getattr(a,which+'axis').get_offset_text().set_fontsize(12)
def savefig(f,name,dpi=330):
 for ext in ['pdf','svg','png']:f.savefig(O/'Panels'/f'{name}.{ext}',dpi=dpi,facecolor='white')
 plt.close(f);return O/'Panels'/f'{name}.pdf'
def thumb(p,dest,maxsize=(1600,2200)):
 im=Image.open(p).convert('RGB');im.thumbnail(maxsize);im.save(dest)
def sourcecopy():
 for n in range(1,7):
  shutil.copy2(P/f'02_Figures/Main/Figure_{n}.pdf',O/f'Data/Source_Figure_{n}.pdf')
 for n in ['selected_paths_prepared.csv','normalized_curves.csv','verified_marker_observations.csv','specimen5_means_recomputed.csv','Figure3_head_curves_plotted.csv']:
  shutil.copy2(D/n,O/'Data'/n)
 for n in range(1,6):shutil.copy2(D/f'Sample{n}_Machine_PU.csv',O/'Data'/f'Sample{n}_Machine_PU.csv')
 for n in ['event_correspondence.csv','all_frame_force_correspondence.csv','selected_frame_manifest.json']:
  shutil.copy2(PRE/'Data'/n,O/'Data'/n)
 shutil.copy2(P/'08_Index/variables.csv',O/'Data/Original_variables.csv')
 shutil.copy2(P/'07_Models/Root_checks/E2_RR_RL_model_metadata.json',O/'Data/model_metadata.json')
 shutil.copy2(SRC/'earlier_geometry_source.png',O/'Code/earlier_geometry_source.png')
 s=(SRC/'tonight_plates.py').read_text('utf-8').replace("O=R/'日常小问题/Ju_Professor_Review_20261129'",f"O=Path({str(O)!r})")
 s=s.replace("['$e$','$R_2$','$m_v$','$m_h$']","['$e$','$r_2$','$m_{\\mathrm{v}}$','$m_{\\mathrm{h}}$']")
 s=s.replace("sys.path.insert(0,str(R/'Sequential_Snapping_FigureLogic_20261128/_tmp/deps'))",'')
 (O/'Code/tonight_plates.py').write_text(s,encoding='utf-8')
 s=(SRC/'standard_figures.py').read_text('utf-8').replace("'rpi':'R_2'","'rpi':'r_2'")
 (O/'Code/standard_figures.py').write_text(s,encoding='utf-8')
 shutil.copy2(SRC/'tonight_one_force.py',O/'Code/tonight_one_force.py')

def patch1():
 # Preserve the approved art; redraw only notation labels and conceptual stage tags.
 src=Image.open(P/'02_Figures/Main/Figure_1.png').convert('RGB');ww,hh=src.size
 dr=ImageDraw.Draw(src)
 def rect(x0,y0,x1,y1,fill='white'):dr.rectangle((round(x0*ww),round(y0*hh),round(x1*ww),round(y1*hh)),fill=fill)
 def txt(x,y,s,size,b=False,fill=INK):dr.text((x*ww,y*hh),s,font=FONT(size*ww/1100,b),fill=fill,anchor='mm')
 for x,y,t in [(.202,.711,'I'),(.311,.747,'II'),(.413,.782,'III')]:
  rect(x-.017,y-.023,x+.018,y+.02);txt(x,y,t,20)
 for x,t,u in [(.596,'I: before trigger','1'),(.758,'II: snap','2'),(.912,'III: snap-back','3')]:
  rect(x-.072,.494,x+.075,.553,fill='#e8eff2');txt(x,.512,t,13.4,True);txt(x,.537,'U = U'+{'1':'₁','2':'₂','3':'₃'}[u],12.2)
 rect(.542,.777,.565,.813);txt(.552,.797,'P',17,True,'#101010')
 src.save(O/'Figures/Figure_1.png',dpi=(440,440))
 pdf=fitz.open();pg=pdf.new_page(width=514.08,height=514.08*hh/ww);pg.insert_image(pg.rect,stream=io.BytesIO((O/'Figures/Figure_1.png').read_bytes()).getvalue());pdf.save(O/'Figures/Figure_1.pdf',deflate=True,garbage=4);pdf.close()

def basefigs():
 sourcecopy();sys.path.insert(0,str(O/'Code'));import tonight_plates as q;import standard_figures as st
 original_save=q.save
 def save(f,n):
  for a in f.axes:
   for meth in ['xlabel','ylabel']:
    t=getattr(a,'get_'+meth)().replace('w_T',r'w_{\mathrm{T}}').replace('w_B',r'w_{\mathrm{B}}')
    getattr(a,'set_'+meth)(t)
   if str(n)=='4' and 'dp_2' in a.get_ylabel():
    for l in a.lines:l.set_ydata(np.asarray(l.get_ydata())*1e-4)
    lo,hi=a.get_ylim();a.set_ylim(lo*1e-4,hi*1e-4);a.set_yticks(np.array([-2,0,2])*1e-4)
    a.set_ylabel(r'$\mathrm{d}(p_2/E_*)/\mathrm{d}U$ (mm$^{-1}$)',fontsize=9)
    sci(a,'y',-4)
  if str(n)=='6':
   for t in f.texts:
    t.set_text(t.get_text().replace('Jaw travel $U$ (mm)',r'Jaw travel $U_{\mathrm{jaw}}$ (mm)'))
  original_save(f,n)
 q.save=save
 st.two();st.four();st.six()
 patch1()
 for n in [2,4,6]:
  for ext in ['pdf','png']:shutil.copy2(O/f'_tmp/plates/Fig{n}.{ext}',O/f'Figures/Figure_{n}'+Path('.') if False else O/f'Figures/Figure_{n}.{ext}')
 for ext in ['pdf','png']:shutil.copy2(P/f'02_Figures/Main/Figure_3.{ext}',O/f'Figures/Figure_3.{ext}')
 print('BASE FIGURES READY',flush=True)

def load_atlas():
 # Read old code without modifying its assets or cache directory.
 code=(V/'Code/build_atlas.py').read_text('utf-8').replace("os.environ['MPLCONFIGDIR']=str(R/'_tmp/mpl')",'')
 import types
 sys.path.insert(0,str(V/'Code'));m=types.ModuleType('atlas_source');exec(compile(code,str(V/'Code/build_atlas.py'),'exec'),m.__dict__)
 return m
A=None;C=None

def data(cid):
 c=C[cid];q=pd.read_csv(PRE/'Data/all_frame_force_correspondence.csv');q=q[q['case']==cid].reset_index(drop=True)
 if c['kind']=='five':
  d=pd.read_csv(O/'Data'/f'{cid}_Machine_PU.csv')
  return q,{'U':d.Ujaw_mm.to_numpy(),'F':d.P_global_N.to_numpy(),'end':d.Ujaw_mm.max()}
 if c['kind']=='four':
  rec=A.records(c);window=rec.loc[c['frames'][0]:c['frames'][-1]]
  old_scale=float(window.load_N.max());scale=float(rec.load_N.max());q['F']=q.F*old_scale/scale
  mp=A.read(A.SEQ/'experimental16_motion_mapping.json');cell=next(v for v in mp['cells'] if v['source_case']==f"4slit_{c['num']}" and v['display']=='EXP');D0=cell['source_D0_px']
  xs=np.array([window[f'P{i}_dx_px'].to_numpy()/D0 for i in [4,3,2,1]]).T
  pd.DataFrame([{'case':cid,'full_record_peak_archived_units':scale,'early_window_peak_archived_units':old_scale,'D0_px':D0}]).to_csv(O/'Data'/f'{cid}_normalization.csv',index=False)
  q.to_csv(O/'Data'/f'{cid}_frame_force.csv',index=False)
  return q,{'U':window.u2_compression_mm.to_numpy(),'F':window.load_N.to_numpy()/scale,'xs':xs,'end':float(window.u2_compression_mm.iloc[-1])}
 return q,{}

def numbered(ax,q,xc,cid,col):
 valid=q[q.paired.astype(bool)]
 for z in valid.itertuples():
  filled=C[cid]['kind']=='five' and z.label>1 and int(z.label)%2==1
  ax.scatter(float(getattr(z,xc)),z.F,s=38,fc=col if filled else 'white',ec=col,lw=1.2,zorder=6)
 ax.figure.canvas.draw();rend=ax.figure.canvas.get_renderer();used=[];patch=ax.get_window_extent(rend)
 for j,z in enumerate(valid.itertuples()):
  xy=(float(getattr(z,xc)),z.F);best=None
  for dx,dy in [(7,9),(7,-17),(-17,9),(-17,-17),(0,21),(0,-25),(22,0),(-27,0),(24,20),(-30,20),(25,-24),(-30,-24)]:
   t=ax.annotate(str(int(z.label)),xy,xytext=(dx,dy),textcoords='offset points',fontsize=11,weight='bold',color=col)
   bb=t.get_window_extent(rend).expanded(1.2,1.15);outside=max(0,patch.x0-bb.x0)+max(0,bb.x1-patch.x1)+max(0,patch.y0-bb.y0)+max(0,bb.y1-patch.y1)
   score=sum(bb.overlaps(b) for b in used)*1000+outside*8+.03*(abs(dx)+abs(dy));t.remove()
   if best is None or score<best[0]:best=(score,dx,dy,bb)
  _,dx,dy,bb=best;used.append(bb)
  ax.annotate(str(int(z.label)),xy,xytext=(dx,dy),textcoords='offset points',fontsize=11,weight='bold',color=col,bbox=dict(fc='white',ec='none',alpha=.92,pad=.1),zorder=8)

def correspondence(cid,letters):
 c=C[cid];q,d=data(cid);five=c['kind']=='five';co=SPEC[c['n']-1] if five else CLASS[ord(c['letter'])-65]
 f=plt.figure(figsize=(18,4.02));f.text(.012,.945,letters[0]+'  '+c['title'].replace(' > ',' → '),fontsize=16,weight='bold',color=co)
 f.text(.592,.945,letters[1]+'  Force and shortening',fontsize=15,weight='bold')
 f.text(.815,.945,letters[2]+'  Force and motion',fontsize=15,weight='bold')
 nf=len(c['frames']);pw=.515/nf
 for j,fr in enumerate(c['frames']):
  a=f.add_axes([.012+j*pw,.205,pw-.005,.625]);im=Image.open(V/'B_Slit_Only/Frames'/f'{cid}_f{fr:06d}_overlay.png');a.imshow(im);a.axis('off');a.set_title(str(j+1),color=co,fontsize=12,weight='bold',pad=5)
  u=q.iloc[j].U_mm;a.text(.5,-.043,f'{u:.2f}' if np.isfinite(u) else 'Ref.',ha='center',va='top',transform=a.transAxes,fontsize=10.5)
 a=f.add_axes([.592,.225,.174,.59]);b=f.add_axes([.815,.225,.173,.59]);a.plot(d['U'],d['F'],color=co,lw=1.8)
 a.set(xlabel=r'$U_{\mathrm{jaw}}$ (mm)',ylabel='$P$ (N)' if five else r'$P/P_{\max}$',xlim=(0,d['end']*1.025));b.set_ylabel('$P$ (N)' if five else r'$P/P_{\max}$')
 b.axvline(0,c='#acb4bb',lw=.7,ls=':')
 if five:
  obs=q.observer.iloc[0];b.set_xlabel(r'$x_{\mathrm{M}'+obs[1:]+r'}$ (mm)')
  b.errorbar(q.x,q.F,xerr=q.picking_bound_mm,fmt='none',color='#a2acb3',lw=.8,capsize=2)
  b.plot(q.x,q.F,c=co,ls=':',lw=.8,alpha=.5)
  for k in range(1,len(q),2):
   p,z=q.iloc[k],q.iloc[k+1];a.axvspan(p.U_mm,z.U_mm,color=co,alpha=.12)
   for ax,x0,x1 in [(a,p.U_mm,z.U_mm),(b,p.x,z.x)]:ax.annotate('',xy=(x1,z.F),xytext=(x0,p.F),arrowprops=dict(arrowstyle='-|>',color=co,lw=1.4,ls='--'),zorder=4)
  b.set_xlim(min(-1,q.x.min()-3),max(1,q.x.max()+3))
  if cid=='Sample5':
   means=pd.read_csv(O/'Data/specimen5_means_recomputed.csv')
   for j,z in means.iterrows():a.hlines(z.mean_N,z.U_start,z.U_end,color=GOLD,lw=2.5,ls='--')
  note=r'Photographs: $U_{\mathrm{jaw}}$ (mm). Numbers identify the same measured frames; dashed arrows span sampled intervals.'
  if cid=='Sample3':note='States 4 → 5: P decreases by 0.201 N; M2 crosses zero (−8.226 → +6.382 mm) over 0.833 s.'
  if cid=='Sample5':note+='  Gold stage means: 0.611, 0.308, 0.209 N.'
  scol=co
 else:
  oi=int(q.observer.iloc[0][1:])-1;scol=SITE[oi]
  b.plot(d['xs'][:,oi],d['F'],c=scol,lw=1.7);b.set_xlabel('$h_{'+str(oi+1)+'}/D_0$');b.margins(x=.2)
  b.text(.02,.97,'Site '+q.observer.iloc[0],color=scol,fontsize=11,weight='bold',va='top',transform=b.transAxes)
  note=r'Photographs: $U_{\mathrm{jaw}}$ (mm). Force color = class; motion color = named site. $P_{\max}$ is the full-record peak.'
 ymax=max(float(np.nanmax(d['F'])),q.F.max());ymin=min(0,float(np.nanmin(d['F'])))
 for ax in [a,b]:
  ax.set_ylim(ymin-.04*ymax,ymax*1.2);ax.tick_params(labelsize=11,pad=3);ax.xaxis.label.set_size(12);ax.yaxis.label.set_size(12);ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(4))
 numbered(a,q,'U_mm',cid,co);numbered(b,q,'x',cid,scol)
 f.text(.012,.041,note,fontsize=11,color='#4d5d68')
 return savefig(f,'row_'+cid)

def model_page():
 f=plt.figure(figsize=(18,12.6));d=pd.read_csv(O/'Data/selected_paths_prepared.csv')
 f.text(.012,.971,'a  Two-slit video states',fontsize=17,weight='bold')
 for rr,cid in enumerate(['RR','RL']):
  q,_=data(cid);ix=[0,2,len(C[cid]['frames'])-1];top=.917-rr*.325
  f.text(.015,top,cid,fontsize=16,weight='bold')
  for j,k in enumerate(ix):
   z=q.iloc[k];a=f.add_axes([.032+j*.090,top-.259,.083,.234]);a.imshow(Image.open(V/'B_Slit_Only/Frames'/f'{cid}_f{int(z.frame):06d}_overlay.png'));a.axis('off');a.set_title(str(int(z.label)),fontsize=11,pad=4)
   a.text(.5,-.032,f'{z.U_image_mm:.2f}',ha='center',transform=a.transAxes,fontsize=11)
 f.text(.02,.302,r'Photographs: $U_{\mathrm{img}}$ (mm)',fontsize=12)
 f.text(.02,.282,'RR/RL video and model are separate cohorts.',fontsize=11,color=GRAY)
 for rr,ar in enumerate(['RR','RL']):
  z=d[d.case==ar+'_T8_B8'].reset_index(drop=True)
  ids=([0,int((z.U-2.47481565).abs().idxmin()),int((z.U-12.).abs().idxmin()),len(z)-1] if ar=='RR' else [int(z.index[np.isclose(z.U,2.984615234756752)&(z.sample_role=='event_before')][0]),int(z.index[np.isclose(z.U,3.0145100540352523)&(z.sample_role=='event_after')][0]),*z.index[np.isclose(z.U,11.90387548)].tolist()])
  for cc in range(3):
   left=.379+cc*.216;bottom=.699-rr*.315;ax=f.add_axes([left,bottom,.161,.218]);lab=chr(98+rr*3+cc);f.text(left-.05,bottom+.264,lab+'  '+(ar if cc==0 else ''),fontsize=17,weight='bold')
   for xx,co,ls in ([('U',INK,'-')] if cc==0 else [('energy',INK,'-')] if cc==1 else [('x1',TEAL,'-'),('x2',WINE,'--')]):
    for _,g in z.groupby('path_segment_id',sort=False):ax.plot(g[xx],g.reaction_model,c=co,ls=ls,lw=1.9)
    for k in z.index[z.sample_role=='event_after']:
     if k>0:ax.plot(z[xx].iloc[k-1:k+1],z.reaction_model.iloc[k-1:k+1],c=co,ls=':',lw=1.4)
    for j,k in enumerate(ids):
     h=z.iloc[k];ax.plot(h[xx],h.reaction_model,'o',ms=4.8,mec=co,mfc=co if ar=='RL' and j in [1,3] else 'white',zorder=5)
     if xx=='x2':continue
     text=('R' if ar=='RR' else 'L')+str(j+1)
     offsets=([(5,6),(-8,7),(0,-14),(-15,6)] if ar=='RR' else [(-17,8),(5,-16),(-8,8),(5,-14)])
     ax.annotate(text,(h[xx],h.reaction_model),xytext=offsets[j],textcoords='offset points',fontsize=11,weight='bold',bbox=dict(fc='white',ec='none',alpha=.85,pad=.1))
   ax.set_ylim(-.12e-4,3.25e-4);ax.set_yticks(np.array([0,1,2,3])*1e-4);sci(ax,'y',-4);ax.set_ylabel(r'$P/E_*$ (mm$^{-1}$)',fontsize=12)
   if cc==0:ax.set(xlabel='$U$ (mm)',xlim=(-.6,26),xticks=[0,12,24])
   elif cc==1:ax.set(xlabel=r'$\Pi/E_*$',xlim=(-.13e-3,5.9e-3),xticks=np.array([0,2,4])*1e-3);sci(ax,'x',-3)
   else:ax.set(xlabel='$x_i$ (mm)',xlim=(-15,29),xticks=[-10,0,10,20])
   if ar=='RL' and cc==0:
    h=z[np.isclose(z.U,3.0145100540352523)&(z.sample_role=='event_before')].iloc[0]
    ax.plot(h.U,h.reaction_model,'o',ms=4.4,mec=INK,mfc='white');ax.annotate('$P_2^-$',(h.U,h.reaction_model),xytext=(8.,3.00e-4),fontsize=11,arrowprops=dict(arrowstyle='-',color=GRAY,lw=.8))
 f.legend([Line2D([],[],color=TEAL,lw=2),Line2D([],[],color=WINE,lw=2,ls='--')],['Lower mouth','Upper mouth'],ncol=2,loc='upper center',bbox_to_anchor=(.78,.337),frameon=False,fontsize=12)
 f.text(.37,.302,r'$D_2=P_2^- - P_2^+,\quad C_2=P_3^- - P_2^+$',fontsize=13)
 f.text(.37,.282,r'$L_2: P_2^+;\quad L_3: P_3^-$. Axis multipliers apply to tick values.',fontsize=11,color=GRAY)
 cur=pd.read_csv(O/'Data/normalized_curves.csv')
 for j in range(2):
  ax=f.add_axes([.15+j*.46,.073,.33,.147]);f.text(.025+j*.49,.246,'hi'[j]+'  '+['Normalized force','Nominal lower-neck stress'][j],fontsize=17,weight='bold')
  for wd,col in [(5,GOLD),(8,TEAL),(10,WINE)]:
   for _,g in cur[cur.wB_mm==wd].groupby('segment',sort=False):ax.plot(g.u_U_over_H,g.f_RF_over_P0*(10/wd if j else 1),c=col,lw=1.9)
  ax.set(xlabel='$U/H$',ylabel=r'$\widehat{\sigma}$' if j else '$P/P_0$',xlim=(0,.207),xticks=[0,.1,.2]);ax.yaxis.set_major_locator(MaxNLocator(3))
 f.legend([Line2D([],[],c=c,lw=2) for c in [GOLD,TEAL,WINE]],[r'$w_{\mathrm{B}}=5$ mm',r'$w_{\mathrm{B}}=8$ mm',r'$w_{\mathrm{B}}=10$ mm'],ncol=3,loc='lower center',bbox_to_anchor=(.53,.003),frameon=False,fontsize=12)
 return savefig(f,'Figure_5_part1')

def controls_page():
 f=plt.figure(figsize=(18,9.5));ev=pd.read_csv(O/'Data/event_correspondence.csv')
 for j,n in enumerate([1,4]):
  x=.09+j*.335;a=f.add_axes([x,.615,.256,.264]);f.text(x-.072,.927,'st'[j]+'  Specimen '+str(n),fontsize=17,weight='bold',color=SPEC[n-1]);d=pd.read_csv(O/'Data'/f'Sample{n}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=SPEC[n-1],lw=1.8)
  for z in ev[ev.specimen==f'Sample{n}'].itertuples():a.axvspan(z.U_before_mm,z.U_after_mm,color=SPEC[n-1],alpha=.13);a.annotate('S3',(z.U_before_mm,z.F_before_N),xytext=(z.U_before_mm+2,1.35),fontsize=13,arrowprops=dict(arrowstyle='-',color=GRAY))
  a.set(xlabel=r'$U_{\mathrm{jaw}}$ (mm)',ylabel='$P$ (N)',xlim=(0,17.2),ylim=(-.04,1.65),xticks=[0,8,16],yticks=[0,.8,1.6])
 a=f.add_axes([.754,.615,.231,.264]);f.text(.684,.927,'u  All five force records',fontsize=17,weight='bold')
 for n,co in enumerate(SPEC,1):
  d=pd.read_csv(O/'Data'/f'Sample{n}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=co,lw=1.7,label=str(n))
 a.set(xlabel=r'$U_{\mathrm{jaw}}$ (mm)',ylabel='$P$ (N)',xlim=(0,17.2),ylim=(-.04,1.65),xticks=[0,8,16],yticks=[0,.8,1.6]);a.legend(ncol=5,fontsize=11,loc='upper right',handlelength=.8,columnspacing=.5,frameon=False)
 f.text(.018,.491,'v  Registered marker displacement',fontsize=17,weight='bold');a=f.add_axes([.09,.172,.256,.238]);a.axhline(0,c=GRAY,ls='--',lw=.9);marks=pd.read_csv(O/'Data/verified_marker_observations.csv')
 for n,co in enumerate(SPEC,1):
  z=marks[marks['sample']==n];a.errorbar(z.Ujaw_mm,z.marker_dx_mm,yerr=z.dx_bound_mm,c=co,fmt=['o','s','D','^','v'][n-1],mfc='white',ms=4.8,capsize=2,lw=1,label=str(n))
 a.set(xlabel=r'$U_{\mathrm{jaw}}$ (mm)',ylabel=r'$x_{\mathrm{M}i}$ (mm)',xlim=(-.9,17.2),xticks=[0,8,16],yticks=[-20,0,10]);a.legend(ncol=5,fontsize=10,loc='upper left',handlelength=.8,columnspacing=.4,frameon=False)
 im=Image.open(Path(r'F:\CodexOutputs\Main_SI_Figures_Approved_20261129\_tmp\media\image14.png')).convert('RGB')
 for j,(lab,bb) in enumerate([('Overhang',(0,.215,.455,1)),('Cascade',(.545,.215,1,1))]):
  x=.391+j*.306;f.text(x,.491,'wx'[j]+'  '+lab,fontsize=17,weight='bold');a=f.add_axes([x,.153,.288,.291]);a.imshow(im.crop(tuple(round(v*(im.width if k%2==0 else im.height)) for k,v in enumerate(bb))));a.axis('off')
 f.text(.018,.067,'Specimen colors and marker identities are preserved across all force and displacement panels.',fontsize=12,color=GRAY)
 f.text(.018,.031,'Bars in v are image-picking and registration bounds. The terrace photographs are visual analogies.',fontsize=12,color=GRAY)
 return savefig(f,'Figure_5_part3')

def combine(parts,dest,width=1296,gap=18):
 sources=[fitz.open(p) for p in parts];heights=[width*x[0].rect.height/x[0].rect.width for x in sources]
 doc=fitz.open();page=doc.new_page(width=width,height=sum(heights)+gap*(len(parts)-1));y=0
 for d,h in zip(sources,heights):page.show_pdf_page(fitz.Rect(0,y,width,y+h),d,0);y+=h+gap;d.close()
 doc.save(dest,deflate=True,garbage=4);doc.close();return dest

def render(p,dest,width=W):
 d=fitz.open(p);pg=d[0];pix=pg.get_pixmap(matrix=fitz.Matrix(width/pg.rect.width,width/pg.rect.width),alpha=False);pix.save(dest);d.close();thumb(dest,Path(dest).with_name(Path(dest).stem+'_preview.png'))

def build_rest():
 global A,C
 A=load_atlas();C={c['id']:c for c in A.CS}
 plt.rcParams.update({'font.family':'Arial','font.size':14,'axes.labelsize':15,'axes.labelweight':'normal','xtick.labelsize':12,'ytick.labelsize':12,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':GRAY,'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'pdf.fonttype':42,'svg.fonttype':'path','legend.frameon':False})
 p1=model_page();p2=combine([correspondence(c,l) for c,l in [('Sample2',['j','k','l']),('Sample3',['m','n','o']),('Sample5',['p','q','r'])]],O/'Panels/Figure_5_part2.pdf');p3=controls_page()
 combine([p1,p2,p3],O/'Figures/Figure_5.pdf',gap=24);render(O/'Figures/Figure_5.pdf',O/'Figures/Figure_5.png')
 MAN['pages']['5']=[str(p.relative_to(O)) for p in [p1,p2,p3]]
 core=O/'Panels/Figure_6_part1.pdf';shutil.copy2(O/'Figures/Figure_6.pdf',core)
 groups=[]
 for k,letters in enumerate(['ABC','DEF']):
  rows=[]
  for cl in letters:
   i=ord(cl)-65;labs=[chr(101+3*i+j) for j in range(3)];rows.append(correspondence('Class_'+cl,labs))
  groups.append(combine(rows,O/f'Panels/Figure_6_part{k+2}.pdf'))
 combine([core,*groups],O/'Figures/Figure_6.pdf',gap=24);render(O/'Figures/Figure_6.pdf',O/'Figures/Figure_6.png')
 MAN['pages']['6']=[str(p.relative_to(O)) for p in [core,*groups]]
 for n in range(1,7):
  fp=O/f'Figures/Figure_{n}.png';thumb(fp,fp.with_name(fp.stem+'_preview.png'))
  if str(n) not in MAN['pages']:MAN['pages'][str(n)]=[f'Figures/Figure_{n}.pdf']
  MAN['figures'][str(n)]={'png':str(fp.relative_to(O)),'pdf':f'Figures/Figure_{n}.pdf','size':list(Image.open(fp).size),'sha256_png':sha(fp)}
 (O/'Data/build_manifest.json').write_text(json.dumps(MAN,ensure_ascii=False,indent=2),encoding='utf-8')
 print('ALL SIX FIGURES BUILT',flush=True)

if __name__=='__main__':
 mode=sys.argv[1] if len(sys.argv)>1 else 'all'
 if mode in ['base','all']:basefigs()
 if mode in ['rest','all']:build_rest()


