from pathlib import Path
P=Path(__file__).parent/'rebuild_review_figures.py'
exec(P.read_text('utf8').split('# Six main groups')[0])
sources={**json.loads((O/'Evidence/source_manifest.json').read_text('utf8')),**sources}
assets=json.loads((O/'Evidence/assets.json').read_text('utf8'))
plt.rcParams.update({'font.size':9,'axes.labelsize':9,'axes.titlesize':9.4,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':1.1,'lines.linewidth':1.9,'mathtext.fontset':'dejavusans','mathtext.default':'regular'})
F=O/'Figures/Source_Layout';F.mkdir(exist_ok=True)
registry=[]
def panel(name,w,h,draw):
 f=plt.figure(figsize=(w,h));draw(f);f.canvas.draw()
 for ext in ['png','svg','pdf']:f.savefig(F/(name+'.'+ext),dpi=400,facecolor='white')
 plt.close(f);return Image.open(F/(name+'.png')).convert('RGB')
def axs(f,r,lab='',title=''):
 a=f.add_axes(r);a.set_title((lab+'  '+title).strip(),loc='left',pad=5,fontweight='bold');a.tick_params(pad=2,length=3,width=1)
 return a
def slide(n):return read(OLD/f'_tmp/ppt_render/slide_{n}.png',trim=False).resize((4800,4800),Image.Resampling.LANCZOS)
def put(im,img,box,name):
 x,y,w,h=box;bb=tuple(round(v*4800) for v in [x,y,w,h]);im.paste(img.resize((bb[2],bb[3]),Image.Resampling.LANCZOS),(bb[0],bb[1]));registry.append({'slot':name,'x_y_w_h_slide_fraction':box,'placement':'Source slide slot retained'})
def erase(im,box):
 x,y,w,h=box;ImageDraw.Draw(im).rectangle(tuple(round(v*4800) for v in [x,y,x+w,y+h]),fill='white')
def shape_box(s,j):
 inv=json.loads((OLD/'Evidence/ppt_inventory.json').read_text('utf8'));v=next(v for v in inv['slides'][s-1]['shapes'] if v['index']==j);b=v['box'];return [int(b['off']['x'])/36576000,int(b['off']['y'])/36576000,int(b['ext']['cx'])/36576000,int(b['ext']['cy'])/36576000]
def save(n,im):
 # Remove outer blank margins only. No whitespace compaction within the figure.
 ar=np.asarray(im);yy,xx=np.where(np.any(ar<240,axis=2));im=im.crop((max(0,xx.min()-22),max(0,yy.min()-22),min(im.width,xx.max()+23),min(im.height,yy.max()+23)))
 p=O/'Figures'/f'Main_Original_Layout_{n}.png';im.save(p,dpi=(450,450));fit(im,1250).save(O/f'_tmp/previews/Main_Original_Layout_{n}.jpg',quality=94);assets[f'Main_Original_Layout_{n}']={'file':str(p),'size':list(im.size)}

# 1: unchanged a/b/d pictures, force-stage graph and displacement readout in their existing slots.
im=slide(1)
def force1(f):
 a=axs(f,[.17,.16,.79,.70],'c','Load-bearing stages');u=[0,.45,.8,1,1,2,2,3,3,4];p=[0,2.9,1.8,1.7,1.5,1.4,.9,.85,.5,.46];a.plot(u,p,c=TEAL,lw=2.1)
 for lo,hi,v,lab in [(1,2,1.45,'1'),(2,3,.875,'2'),(3,4,.48,'3')]:a.hlines(v,lo,hi,color=GOLD,lw=3);a.text((lo+hi)/2,v+.12,lab,ha='center')
 a.text(.45,.85,'Gold: stage means',transform=a.transAxes,fontsize=9);a.set(xlabel='Axial shortening U',ylabel='Axial reaction P',xticks=[],yticks=[])
put(im,panel('F1_c',3.5,2.53,force1),shape_box(1,7),'F1 c')
def readout(f):
 a=axs(f,[.10,.19,.36,.65],'','Displacement threshold');a.plot([0,1,2,2,3,4],[.1,.35,.75,.2,.13,.06],c=TEAL);a.axhline(.4,c=GRAY,ls='--',lw=1.3);a.text(2.9,.44,'x*');a.set(xlabel='Shortening U',ylabel='Position x',xticks=[],yticks=[])
 b=axs(f,[.63,.19,.33,.65],'','Position signal');b.plot([0,1.125,1.125,2,2,4],[0,0,1,1,0,0],c=TEAL);b.set(xlabel='Shortening U',xticks=[],yticks=[0,1],yticklabels=['OFF','ON'],ylim=(-.1,1.2));b.text(.05,.35,'Early',transform=b.transAxes,fontsize=8);b.text(.7,.35,'Later',transform=b.transAxes,fontsize=8)
 f.text(.5,.015,'Read P at the same U to distinguish the two OFF configurations.',ha='center',fontsize=7.7)
put(im,panel('F1_e',3.5,1.67,readout),(.505,.589,.464,.173),'F1 e');save(1,im)

# 2: the approved three-by-three panel topology, at the source image's exact slot.
im=slide(2);put(im,read(F2/'Figures/Figure_2_Rebuilt.png',trim=False),shape_box(2,2),'F2 all nine original slots');save(2,im)

# 3: keep the wide three-part layout in source slide 4. Replot inside its original image.
base=read(OLD/'_tmp/media/image16.png',(0,0,1,.97464),trim=False);base=base.resize((4800,3509),Image.Resampling.LANCZOS)
def local(img,box):
 x,y,w,h=box;ww,hh=base.size;base.paste(img.resize((round(w*ww),round(h*hh)),Image.Resampling.LANCZOS),(round(x*ww),round(y*hh)))
bd=ImageDraw.Draw(base)
for x,y,w,h in [(.377,.026,.235,.943),(.616,.345,.384,.655),(.478,.967,.076,.030)]:bd.rectangle((round(x*base.width),round(y*base.height),round((x+w)*base.width),round((y+h)*base.height)),fill='white')
heads=csv(BASE/'Figure3_head_curves_plotted.csv')
for j,case in enumerate(['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']):
 def drawhead(f,j=j,case=case):
  a=axs(f,[.21,.23,.74,.60],chr(101+j),['Transfer to upper slit','Lower-only opening','Lower-only opening','Opening accumulation'][j])
  for i,c in [(1,TEAL),(2,WINE)]:
   for method in ['AN','FEM','EXP']:
    d=heads[(heads['case']=='EXP_'+case)&(heads.method==method)&(heads.observer==f'h{i}/D0')]
    a.plot(d.abscissa,d.value,c=c,ls='' if method=='EXP' else '--' if method=='FEM' else '-',lw=1.6,marker='o' if method=='EXP' else None,ms=3,mfc='white',markevery=max(1,len(d)//14))
  a.set(xlabel='$U/D_0$',ylabel='$h_i/D_0$',xlim=(0,.64),ylim=(-.08,.97),xticks=[0,.3,.6],yticks=[0,.4,.8])
 local(panel(f'F3_{chr(101+j)}',2.45,1.57,drawhead),(.387,.033+j*.233,.225,.226))
step=Path(r'F:\CodexOutputs\Step_Shape_Negative_Stiffness_20261124\Revision_20261127\Evidence');cc=csv(step/'normalized_curves.csv');met=csv(step/'all_9_response_metrics.csv');colors={5:GOLD,8:TEAL,10:WINE}
def widthdraw(which):
 def draw(f):
  a=axs(f,[.16,.23,.79,.60],'klm'[which],['Force per lower-neck area','Force and signed mouth translation','Force trend after the final transition'][which])
  if which<2:
   for w in [2,3,4,6,7,9,5,8,10]:
    d=cc[cc.wB_mm==w];c=colors.get(w,'#aab4b9');lw=1.9 if w in colors else .9
    for _,g in d.groupby('segment',sort=False):
     for k,ls in ([('u_U_over_H','-')] if which==0 else [('xi_lower_over_H','-'),('xi_upper_over_H','--')]):a.plot(g[k],g.f_RF_over_P0*10/w,c=c,lw=lw,ls=ls)
   a.set(xlabel='$U/H$' if which==0 else '$x_i/H$',ylabel=r'$\hat\sigma$')
   if which==0:a.legend(handles=[Line2D([],[],c=colors[w],label=f'$w_B/W={w/10:g}$') for w in colors],fontsize=7,ncol=3,loc='upper right',handlelength=1,columnspacing=.6)
   else:a.legend(handles=[Line2D([],[],c=INK,label='Lower'),Line2D([],[],c=INK,ls='--',label='Upper')],fontsize=7,ncol=2,loc='upper right',handlelength=1,columnspacing=.6)
  else:
   d=met.sort_values('wB_mm');a.plot(d.wB_mm/10,d.shared_postevent_K_fit_df_du*10/d.wB_mm,'o-',c=TEAL,ms=3);zero(a);a.set(xlabel='$w_B/W$',ylabel=r'$d\hat\sigma/d(U/H)$');a.text(.33,.89,'U = 12–24.2 mm',transform=a.transAxes,fontsize=8)
 return draw
for j,(yy,hh) in enumerate([(.358,.224),(.588,.218),(.810,.187)]):local(panel('F3_'+'klm'[j],4.0,1.7 if j<2 else 1.5,widthdraw(j)),(.621,yy,.379,hh))
im=slide(4);put(im,base,shape_box(4,10),'F3 original full figure slot');save(3,im)

# 4: source slide 3, preserving every visible block and every covered region.
im=slide(3)
for j in [6,11,12,13]:erase(im,shape_box(3,j))
for bb in [(.449,.020,.527,.335),(.478,.345,.502,.25),(.080,.589,.278,.25),(.655,.819,.345,.181),(.349,.823,.304,.014)]:erase(im,bb)
sel=csv(F2/'Data/selected_paths_prepared.csv')
def projections(f):
 for rr,ar in enumerate(['RR','RL']):
  d=sel[sel['case']==ar+'_T8_B8'].reset_index(drop=True)
  for c,(key,xlabel) in enumerate([('U','$U$ (mm)'),('energy',r'$\Pi/E_*$'),('x1','$x_i$ (mm)')]):
   a=axs(f,[.095+c*.326,.61-rr*.46,.22,.28],chr(98+rr*3+c),ar)
   for ky,co,ls in ([('x1',TEAL,'-'),('x2',WINE,'--')] if c==2 else [(key,TEAL if rr==0 else WINE,'-')]):
    starts=[0]+list(np.flatnonzero(d.sample_role.values=='event_after'))+[len(d)]
    for lo,hi in zip(starts[:-1],starts[1:]):a.plot(d[ky].iloc[lo:hi],d.reaction_model.iloc[lo:hi]*1e4,c=co,ls=ls,lw=1.8)
    for ix in starts[1:-1]:a.plot(d[ky].iloc[ix-1:ix+1],d.reaction_model.iloc[ix-1:ix+1]*1e4,c=co,ls=':',lw=1.2)
   a.set(xlabel=xlabel,ylabel='$10^4P/E_*$' if c==0 else '')
   if c==1:a.ticklabel_format(axis='x',style='sci',scilimits=(0,0))
   if rr==1 and c==0:
    e=rec[np.isclose(rec.wT_mm,8)].iloc[0]
    a.annotate('$D_2$',xy=(e.U2_mm,e.P2_post*1e4),xytext=(5.5,.75),fontsize=8.5,color=GOLD,arrowprops=dict(arrowstyle='-',lw=1,color=GOLD))
    a.annotate('$C_2$',xy=((e.U2_mm+e.U3_mm)/2,(e.P2_post+e.P3_pre)*.5e4),xytext=(15,2.7),fontsize=8.5,color=GOLD,arrowprops=dict(arrowstyle='-',lw=1,color=GOLD))
put(im,panel('F4_b_g',5.2,3.2,projections),(.50,.031,.455,.300),'F4 b-g original two rows / three columns')
means=csv(BASE/'specimen5_means_recomputed.csv');cols=[TEAL,GOLD,'#368869','#c87b39',WINE]
def records(f):
 for k in range(5):
  r,c=divmod(k,3);a=axs(f,[.08+c*.326,.59-r*.46,.23,.29],chr(105+k),f'Specimen {k+1}');d=csv(BASE/f'Sample{k+1}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=cols[k]);a.set(xlim=(0,16),ylim=(0,1.7),xticks=[0,8,16],yticks=[0,.8,1.6],xlabel='$U$ (mm)',ylabel='$P$ (N)' if c==0 else '')
  if k==4:
   for _,v in means.iterrows():a.hlines(v.mean_N,v.U_start,v.U_end,color=GOLD,lw=2.5)
put(im,panel('F4_i_m',5.2,2.95,records),(.517,.37,.437,.22),'F4 five force records original slot')
marks=csv(BASE/'verified_marker_observations.csv')
def markers(f):
 a=axs(f,[.23,.24,.72,.61],'n','All five material markers')
 for s,c in zip(range(1,6),cols):
  d=marks[marks['sample']==s];a.errorbar(d.Ujaw_mm,d.marker_dx_mm,yerr=d.dx_bound_mm,fmt='o',c=c,capsize=2,ms=3,label=str(s))
 zero(a);a.set(xlabel='$U$ (mm)',ylabel='$x_M$ (mm)');a.legend(ncol=3,fontsize=7,loc='lower left',handlelength=.8,columnspacing=.5)
put(im,panel('F4_n',2.5,2.5,markers),(.105,.604,.25,.216),'F4 marker slot')
def normfig(f):
 for j,(factor,lab) in enumerate([(False,'Specific force'),(True,'Lower-neck nominal stress')]):
  a=axs(f,[.12+j*.50,.22,.35,.63],'op'[j],lab)
  for w,c in colors.items():
   d=cc[cc.wB_mm==w]
   for _,g in d.groupby('segment',sort=False):a.plot(g.u_U_over_H,g.f_RF_over_P0*(10/w if factor else 1),c=c)
  a.set(xlabel='$U/H$',ylabel=r'$\hat\sigma$' if factor else '$P/P_0$')
 f.legend([Line2D([],[],c=colors[w]) for w in colors],[f'$w_B={w}$ mm' for w in colors],ncol=3,loc='upper center',fontsize=8,handlelength=1.2,columnspacing=1)
put(im,panel('F4_o_p',5.4,2.5,normfig),shape_box(3,3),'F4 two normalizations exact source slot')
def overlay(f):
 a=axs(f,[.16,.25,.80,.61],'q','Five complete force records')
 for s,c in zip(range(1,6),cols):
  d=csv(BASE/f'Sample{s}_Machine_PU.csv');a.plot(d.Ujaw_mm,d.P_global_N,c=c,label=str(s))
 a.set(xlabel='$U$ (mm)',ylabel='$P$ (N)');a.legend(ncol=3,fontsize=7,handlelength=.9,columnspacing=.6)
put(im,panel('F4_q',3.4,1.52,overlay),shape_box(3,4),'F4 five-curve overlay exact source slot')
dr=ImageDraw.Draw(im);dr.text((round(.107*4800),round(.12*4800)),'a',font=font(46),fill=INK);dr.text((round(.115*4800),round(.37*4800)),'h',font=font(46),fill=INK);dr.text((round(.351*4800),round(.824*4800)),'r',font=font(46),fill=INK)
save(4,im)

# 5: keep all source positions, including the four operation silhouettes and full matrix.
im=slide(5)
classcols=dict(A='#467fac',B=TEAL,C=GOLD,D='#48896c',E='#bc5a55',F='#8963a5')
def matdraw(f):
 a=axs(f,[.16,.17,.79,.76],'b','Six classes');matrix=[list('AEBF'),list('CADB'),list('BFAE'),list('DBCA')]
 for r in range(4):
  for c in range(4):
   cl=matrix[r][c];a.add_patch(Rectangle((c,3-r),1,1,fc=classcols[cl],alpha=.25,ec='white',lw=2));a.text(c+.5,3.5-r,cl,ha='center',va='center',fontsize=12)
 a.set(xlim=(0,4),ylim=(0,4),xticks=np.arange(4)+.5,yticks=np.arange(4)+.5,xticklabels=['e','$R_2$','$m_v$','$m_h$'],yticklabels=['$m_h$','$m_v$','$R_2$','e'],aspect='equal');a.tick_params(length=0)
 for sp in a.spines.values():sp.set_visible(False)
put(im,panel('F5_b',2.6,2.27,matdraw),shape_box(5,7),'F5 matrix exact source slot')
prov=js(Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence\Final_Manuscript_Integration_20261021\Analysis\symmetry_0577_metric_provenance.json'))
def native(f):
 a=axs(f,[.18,.21,.77,.65],'c','Native force histories');reps=dict(A='snap4_u0_l0',B='snap4_u0_lm1',C='snap4_u0_lr2',D='snap4_u0_lm2',E='snap4_ur2_l0',F='snap4_ur2_lm1')
 for rr in prov['rows']:
  cl=rr['orbit']
  for case in rr['members'].split('; '):
   d=csv(Path(prov['raw_folder'])/(case+'_force.csv'));d=d[d.compression_disp<=15];a.plot(d.compression_disp,d.compression_force,c=classcols[cl],lw=1.8 if case==reps[cl] else .8,alpha=1 if case==reps[cl] else .4)
 a.set(xlabel='$U$ (mm)',ylabel='$P$ (N)',xlim=(0,15),ylim=(-3,240),xticks=[0,5,10,15]);a.legend(handles=[Line2D([],[],c=classcols[k],label=k) for k in classcols],ncol=3,fontsize=7,loc='upper left',handlelength=.9,columnspacing=.5);a.text(.04,.53,'RMS: 0.577%\nA incomplete',transform=a.transAxes,fontsize=8)
put(im,panel('F5_c',3.1,2.17,native),shape_box(5,16),'F5 force exact source slot')
dr=ImageDraw.Draw(im);dr.text((360,570),'a',font=font(48),fill=INK);dr.text((600,2010),'d',font=font(48),fill=INK);dr.text((1390,4330),'Horizontal axes: jaw travel U (mm)',font=font(37),fill=INK)
save(5,im)

# 6: top map, section inset and photos are untouched; both bottom plots are redrawn in situ.
im=slide(6);d=paths[6.78125];eref=9*(2/.153846)*(2*.130872)/(3*(2/.153846)+2*.130872);scale=eref/models['RL'].emod
for k,(field,ff,ylabel,letter,title,j) in enumerate([('reaction_model','F','$P$ (N)','d','Force transfer to FEM',11),('x2','x2','$x_2$ (mm)','e','Transverse return in FEM',12)]):
 def femdraw(f,field=field,ff=ff,ylabel=ylabel,letter=letter,title=title):
  a=axs(f,[.19,.20,.76,.65],letter,title);a.plot(d.U,d[field]*(scale if field=='reaction_model' else 1),c=INK,label='Model',lw=2.1)
  for dur,c,ls in [(12,GOLD,'-'),(24,WINE,'--')]:
   z=csv(ju_file('RL_T6p78125_B8_F_A050_MN'+('_T24' if dur==24 else '')+'.csv'));a.plot(z.U,z[ff],c=c,lw=1.3,ls=ls,label=f'FEM {dur} s')
  a.set(xlabel='$U$ (mm)',ylabel=ylabel,xlim=(0,24.5));a.legend(fontsize=8,loc='lower right' if field=='reaction_model' else 'lower left');zero(a)
 put(im,panel('F6_'+letter,3.6,2.7,femdraw),shape_box(6,j),'F6 '+letter+' exact source slot')
# Only replace the panel letter d in the map header; the plotted map and covered content are unchanged.
erase(im,(.060,.335,.315,.028));ImageDraw.Draw(im).text((round(.075*4800),round(.338*4800)),'a  Single-slit opening regimes',font=font(48),fill=INK)
ImageDraw.Draw(im).text((round(.393*4800),round(.315*4800)),'b',font=font(42),fill=INK);ImageDraw.Draw(im).text((round(.526*4800),round(.316*4800)),'c',font=font(44),fill=INK)
save(6,im)
(O/'Evidence/source_layout_slots.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2),encoding='utf8')
(O/'Evidence/assets.json').write_text(json.dumps(assets,indent=2),encoding='utf8')
(O/'Evidence/source_manifest.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copy2(__file__,O/'Code'/Path(__file__).name)
print('Restored six source layouts; replacement curves occupy original slots',flush=True)
