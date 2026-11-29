from pathlib import Path
import os, sys, json, shutil, hashlib
sys.dont_write_bytecode=True
ROOT=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
PRIOR=Path('F:/CodexOutputs/Slit_Mechanisms_FEM_Figures_20261128')
ROUND3=Path('F:/CodexOutputs/Sequential_Snapping_full_revision_2026-11-19/Revision_2026-11-22')
CLAUDE=Path('F:/CodexOutputs/日常小问题/Claude_Review_Implemented_20261112')
os.environ['MPLCONFIGDIR']=str(ROOT/'_tmp/mpl')
for sub in ['data','figures','code','_tmp']:(ROOT/sub).mkdir(exist_ok=True)
for p in (PRIOR/'data').iterdir():
 if p.is_file() and not (ROOT/'data'/p.name).exists():shutil.copy2(p,ROOT/'data'/p.name)
shutil.copy2(PRIOR/'code/width_sections.py',ROOT/'code/width_sections.py')
code=(PRIOR/'build_figures.py').read_text(encoding='utf-8').split("plt.rcParams.update")[0]
code=code.replace("ROOT=Path(__file__).resolve().parent", "ROOT=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')")
code=code.replace("ROOT/'FEM_key_case", "PRIOR/'FEM_key_case")
code=code.replace("if not p.exists():", "if str(p) in previous_sources or not p.exists():")
exec(compile(code,'preserved_data_loader','exec'),globals())
from width_sections import draw_section, section_data, verify_state
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Polygon, Circle, Patch
from matplotlib.text import Text
from PIL import Image
INK='#243640';BLUE='#167d88';PURPLE='#a14675';GOLD='#bd7b19';GRAY='#7b8991'
SITE={1:'#2478ad',2:'#d76a20',3:'#25876b',4:'#8053a1',5:'#ba4379'}
plt.rcParams.update({'font.family':'Arial','font.size':10.5,'font.weight':'bold','axes.labelsize':10.5,'axes.labelweight':'bold','axes.titlesize':11,'axes.titleweight':'bold','xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,'legend.frameon':False,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':1.15,'lines.linewidth':1.8,'lines.markersize':5,'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'stix','savefig.facecolor':'white'})
panels=[];qa_layout={};shape_checks=[]

def fig(title,h=8.7):
 f=plt.figure(figsize=(7.2,h));f.text(.07,.977,title,fontsize=13,weight='bold',va='top');return f
def ax(f,rect,letter='',title=''):
 a=f.add_axes(rect)
 if letter:a.set_title(f'({letter})  {title}',loc='left',pad=9)
 a.tick_params(width=1.1,length=4,pad=3)
 return a
def note(f,t):f.text(.07,.018,t,fontsize=10,va='bottom')
def save(f,name,caption,logic):
 f.canvas.draw();renderer=f.canvas.get_renderer();bad=[]
 for t in f.findobj(Text):
  if not t.get_visible() or not t.get_text().strip():continue
  if t.axes and not t.axes.axison and t in t.axes.get_xticklabels()+t.axes.get_yticklabels():continue
  b=t.get_window_extent(renderer)
  if b.x0<-1 or b.y0<-1 or b.x1>f.bbox.width+1 or b.y1>f.bbox.height+1:bad.append(t.get_text())
 qa_layout[name]={'outside_text':bad,'size_in':list(f.get_size_inches()),'minimum_base_font_pt':10}
 for ext in ['png','svg','pdf']:f.savefig(ROOT/'figures'/f'{name}.{ext}',dpi=350)
 f.savefig(ROOT/'_tmp'/f'{name}.png',dpi=150)
 panels.append({'file':name,'caption':caption,'logic':logic});plt.close(f);print(name,'outside:',bad,flush=True)
def zero(a):a.axhline(0,c=GRAY,lw=1,ls=':',zorder=0)
def dim(a,p,q,label,offset=(0,0)):
 a.annotate('',q,p,arrowprops=dict(arrowstyle='<->',lw=1.3,color=INK))
 xy=(np.array(p)+np.array(q))/2+offset;a.text(*xy,label,ha='center',va='center',fontsize=10,bbox=dict(fc='white',ec='none',pad=.2))
def romshape(a,ar,row,w=8,color=BLUE,origin=None):
 m=models[ar];q=np.fromstring(row.q,sep=';')
 d=draw_section(a,m,q,facecolor=color,edgecolor=color,alpha=.65,neck_widths=(8,w),linewidth=1,arm_width=1.6,marker_size=16,origin=origin)
 shape_checks.append(dict(case=ar,wT=w,U=float(row.U),**verify_state(m,q,row.U,[row.x1,row.x2])))
 a.axis('off');return d
def meshshape(a,ar,w,pos=None,color=INK):
 g=geom[ar,w]['geometry'];xy=np.array(g['X'] if pos is None else pos);look={n:xy[j] for j,n in enumerate(g['labels'])}
 seg=[np.array([look[i],look[j]]) for i,j in g['boundary']];a.add_collection(LineCollection(seg,colors=color,linewidths=1.1));a.update_datalim(xy);a.autoscale_view();a.set_aspect('equal');a.axis('off');return look
def states_below(f,rect,ar,w,r,Us,label,method='ROM'):
 x,y,ww,hh=rect
 hh=min(hh,.112);actual=[]
 for k,u in enumerate(Us):
  a=ax(f,[x+k*ww/len(Us),y,ww/len(Us)*.93,hh]);
  if method=='ROM':
   row=r.iloc[int(np.argmin(abs(r.U.values-u)))];romshape(a,ar,row,w,color=[GRAY,BLUE,PURPLE][k%3]);uv=row.U
  else:
   row=min(shapes[ar,w],key=lambda z:abs(z['U']-u));meshshape(a,ar,w,row['pos'],[GRAY,BLUE,PURPLE][k%3]);uv=row['U']
  actual.append(uv)
 f.text(x,y+hh+.014,method+': $U=$'+ ' / '.join(f'{u:.2f}' for u in actual)+' mm',fontsize=10)
 return
def event_pair(f,rect,w,letter):
 r=recovery_paths[w];e=recov[np.isclose(recov.wT_mm,w)].iloc[0];q=r[np.isclose(r.U,e.U3_mm,atol=1e-7,rtol=0)];assert len(q)==2
 x,y,ww,hh=rect;f.text(x,y+hh+.055,f'({letter})  $w_T={w:g}$ mm, upper release',fontsize=11)
 for k,(_,row) in enumerate(q.iterrows()):
  a=ax(f,[x+k*ww*.48,y,ww*.44,hh]);romshape(a,'RL',row,w,color=GRAY if k==0 else PURPLE)
  a.set_title(('Before' if k==0 else 'After')+f'\n$U={row.U:.3f}$',fontsize=10,pad=4)
  a.set_xlim(2,73);a.set_ylim(13,144)

def figure1():
 f=fig('Figure 1  Proposed sequential actuation',8.4)
 a=ax(f,[.06,.64,.38,.24],'a','Input and tracked region');meshshape(a,'RL',8)
 a.annotate('',(25,164),(25,183),arrowprops=dict(arrowstyle='->',lw=1.7));a.text(31,176,'$U$',fontsize=12)
 a.annotate('',(37,162),(37,145),arrowprops=dict(arrowstyle='->',lw=1.7));a.text(42,149,'$P$',fontsize=12);a.set_ylim(-5,185)
 a.annotate('$x_2$',(30,108),(56,106),arrowprops=dict(arrowstyle='->',lw=1.5,color=PURPLE),color=PURPLE,fontsize=12)
 a.set_xlim(3,70)
 a=ax(f,[.52,.64,.43,.24],'b','Three visited configurations');a.axis('off')
 for k,u in enumerate([2,10,20]):
  z=ax(f,[.50+k*.16,.65,.14,.20]);row=rl8.iloc[abs(rl8.U-u).argmin()];romshape(z,'RL',row,color=[GRAY,BLUE,PURPLE][k]);z.set_title(['I','II','III'][k],fontsize=12)
 f.text(.53,.606,'Illustrative model configurations',fontsize=10)
 a=ax(f,[.11,.30,.36,.20],'c','Load-bearing stages')
 for k,(lo,hi,p) in enumerate([(0,1,.9),(1.2,2.2,.62),(2.4,3.4,.37)]):
  a.plot([lo,hi],[p+.04,p-.04],c=BLUE,lw=2.4);a.hlines(p,lo,hi,color=GOLD,ls='--',lw=1.7);a.text((lo+hi)/2,p+.08,f'$\\bar P_{k+1}$',ha='center',fontsize=12)
 a.set(xlim=(-.05,3.5),ylim=(0,1.14),xlabel='Shortening $U$',ylabel='Reaction $P$',xticks=[],yticks=[])
 a=ax(f,[.60,.30,.35,.20],'d','Displacement threshold')
 a.plot([0,.65,1.2,2,2.15,3.4],[0,.4,.8,.85,.2,.05],c=PURPLE,lw=2.4);a.axhline(.5,c=GRAY,ls='--',lw=1.4);a.text(2.7,.54,'$x_{th}$',fontsize=12)
 a.set(xlim=(0,3.5),ylim=(-.1,1.15),xlabel='Shortening $U$',ylabel='Position $x$',xticks=[],yticks=[])
 f.text(.60,.21,'OFF       ON       OFF',fontsize=12,color=PURPLE)
 f.text(.10,.139,'Joint readout: (position bit, axial force, shortening)',fontsize=11)
 f.text(.10,.087,'OFF I and OFF III are different configurations.\nForce distinguishes them only if the measured ranges separate.',fontsize=10.5)
 save(f,'Figure1','Proposed actuation and readout. (a) Imposed grip shortening U, axial reaction P and tracked upper-mouth region. (b) Three configurations sampled from the selected RL model path illustrate advance and return. (c) A schematic of three loading windows; dashed segments denote decreasing stage means, not measured plateaux. (d) A schematic displacement threshold gives OFF–ON–OFF. The joint readout comprises the position bit, force and shortening; the two OFF configurations require experimentally separable force ranges to be distinguished. A robotic fingertip is a proposed application.','a 输入/输出定义 → b 形态顺序 → c 区间平均力 → d 位移阈值；应用仍为 proposal，示意曲线不冒充实验。')

def figure2():
 f=fig('Figure 2  A slit opens while its mouth returns',8.8)
 a=ax(f,[.12,.68,.34,.21],'a','Transverse displacement')
 a.plot(rl8.U,rl8.x1,c=BLUE,label='Lower S1');a.plot(rl8.U,rl8.x2,c=PURPLE,label='Upper S2');zero(a)
 a.set(xlabel='$U$ (mm)',ylabel='$x_i$ (mm)',xlim=(0,24.3));a.legend(loc='lower left')
 a=ax(f,[.62,.68,.33,.21],'b','Excess aperture')
 a.plot(rl8.U,rl8.A1,c=BLUE);a.plot(rl8.U,rl8.A2,c=PURPLE);a.set(xlabel='$U$ (mm)',ylabel='$A_i$',xlim=(0,24.3))
 for aa in f.axes:aa.axvline(mechanism['U_mm'],c=GRAY,ls='--',lw=1.1)
 # Event sections directly below the two histories.
 event_pair(f,[.08,.285,.37,.25],8,'c')
 a=ax(f,[.57,.33,.38,.21],'d','Lower-slit lip detail')
 for k,n in enumerate(nodepairs):
  col=[GRAY,BLUE][k]
  for rt,mo in [('S1m','R1'),('S1p','R2')]:a.plot([n[rt][0],n[mo][0]],[n[rt][1],n[mo][1]],c=col,lw=2.5,marker='o',ms=5)
  a.scatter(*((n['R1']+n['R2'])/2),s=50,c=col,marker='s')
 a.set(xlabel='Horizontal position (mm)',ylabel='Vertical position (mm)',aspect='equal')
 f.legend([Line2D([],[],c=GRAY,lw=2.5),Line2D([],[],c=BLUE,lw=2.5)],['Before','After'],loc='center',bbox_to_anchor=(.76,.25),ncol=2,fontsize=10,handlelength=1.2,columnspacing=1)
 f.text(.08,.202,'Lower mean mouth: −3.356 mm',color=BLUE,fontsize=12)
 f.text(.08,.159,'Excess aperture: +0.193',color=BLUE,fontsize=12)
 f.text(.57,.202,'$x_i$: mean translation\n$A_i$: change in lip separation',fontsize=11)
 f.text(.08,.098,'$\\Delta x_1 = -3.111_{root} - 0.246_{relative}$ mm',fontsize=12)
 f.text(.08,.048,'Upper contact releases; lower slit stays open.\nRoot motion supplies 92.7% of the return (kinematic decomposition).',fontsize=10.5)
 save(f,'Figure2_a_d','Transverse return at an upper-slit event in RL with wT = wB = 8 mm. (a,b) Mean-mouth translation and excess aperture along the same selected path; the dashed line marks U = 11.903875 mm. (c) Finite-width beam reconstructions immediately before and after upper contact release at equal U. (d) The corresponding lower-lip geometry, with circles at the two roots and mouth points and squares at the mean mouth. The lower mean mouth returns by 3.356 mm while A1 increases by 0.193. The finite-width ribbons retain model mechanical widths and are not FEM material sections.','a 位移与 b 开口先展示物理结果；c 紧贴曲线给事件截面；d 同一唇的局部放大解释 translation 和 separation 不同。')
 f=fig('Figure 2 continued  Geometry and mechanical tests',8.8)
 a=ax(f,[.07,.55,.38,.34],'e','Beam geometry');meshshape(a,'RL',8)
 dim(a,(8,25),(8,135),'$L=110$',(-7,0));dim(a,(20,146),(28,146),'$w_T$',(0,7));dim(a,(20,18),(28,18),'$w_B$',(0,-6));a.set_xlim(-8,62)
 a.text(39,104,'S2: L',color=PURPLE);a.text(39,65,'S1: R',color=BLUE)
 a=ax(f,[.56,.59,.39,.25],'f','Local variables');a.axis('off')
 for y,ang in [(-.8,-.12),(.8,.12)]:
  a.plot([0,8],[0+y,y+ang*8],c=INK,lw=3);a.scatter([0,8],[y,y+ang*8],c=[GOLD,BLUE],s=42)
 a.text(-.4,1.7,'Root $S_i^+$',fontsize=10);a.text(-.4,-2.7,'Root $S_i^-$',fontsize=10)
 a.text(6.8,2.1,'$R_i^+$',fontsize=12,ha='center',color=BLUE);a.text(6.8,-2.8,'$R_i^-$',fontsize=12,ha='center',color=BLUE)
 dim(a,(8,-1.76),(8,1.76),'$g_i$',(1.2,0));dim(a,(0,3.1),(8,3.1),'$d_i$',(0,.6));a.set(xlim=(-1,12),ylim=(-4,5))
 f.text(.55,.53,'$x_i=(u_x^++u_x^-)/2$\n$A_i=(g_i-g_{i0})/d_i$\n$\\theta_i$: angular contact clearance',fontsize=11,linespacing=1.7)
 a=ax(f,[.13,.21,.34,.23],'g','Release changes curvature')
 for k,row in mu.reset_index(drop=True).iterrows():
  a.plot([k-.15,k+.15],[row.mu_old_mm_minus2*1e5,row.mu_released_mm_minus2*1e5],c=GRAY,lw=1.5)
  a.scatter(k-.15,row.mu_old_mm_minus2*1e5,c=BLUE,marker='o',s=45);a.scatter(k+.15,row.mu_released_mm_minus2*1e5,c=PURPLE,marker='s',s=45)
 zero(a);a.set(xticks=range(len(mu)),xticklabels=['RR S1','RL S1','RL S2'],ylabel='$10^5\\mu$ (mm$^{-2}$)')
 a=ax(f,[.62,.20,.33,.24],'h','Two independent tests');a.axis('off')
 for j,t in enumerate(['Contact: $p_i\\geq0$', 'Clearance: $\\theta_i\\geq0$', '$p_i\\theta_i=0$', 'Stability: admissible', 'energy curvature', 'L2: positive curvature,', 'but $p_2<0$']):a.text(0,1-j*.15,t,fontsize=11,va='top')
 f.text(.12,.105,'● Old contact constraints     ■ Released motion admitted',fontsize=10)
 note(f,'Negative released curvature establishes local energetic instability.');
 save(f,'Figure2_e_h','Geometry and separate mechanical tests. (e) Physical RL mesh outline with core length and terminal-neck widths; the lower slit faces right and the upper faces left. (f) Enlarged slit schematic defining two root and mouth points, depth di, current separation gi, mean-mouth translation xi and excess aperture Ai. The contact variable theta_i is an angular clearance, not Ai. (g) Curvature evaluated before and after admitting the released motion in three selected events, with a common metric. (h) Nonpenetration, compressive contact and stability must be checked independently. The L2 equilibrium has positive curvature but requires p2 < 0 and is therefore inadmissible. Full branch projections, rotation definitions and equilibrium-state catalogues remain in Figures S2–S4.','e 截面与 f 观测/接触量定义 → g 释放可改变允许方向的稳定性 → h L2 反例；不将负曲率单独写成有限 snap 的证明。')

def figure3_photos():
 heads=readcsv(ROUND3/'Data/Figure3_head_curves_plotted.csv')
 cases=['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']
 for page in range(2):
  f=fig('Figure 3  End geometry changes the sequence',7.8)
  for col in range(2):
   j=page*2+col;case=cases[j];x=.11+col*.48
   a=ax(f,[x,.57,.35,.28],chr(97+j),case.replace('_','–'))
   for i in [1,2]:
    for method in ['EXP','AN','FEM']:
     d=heads[(heads['case']=='EXP_'+case)&(heads.method==method)&(heads.observer==f'h{i}/D0')]
     a.plot(d.abscissa,d.value,c=BLUE if i==1 else PURPLE,ls='--' if method=='FEM' else '-',lw=1.4 if method=='EXP' else 1.8,marker='o' if method=='EXP' else None,ms=4,mfc='white',markevery=max(1,len(d)//12))
   a.set(xlim=(0,.64),ylim=(-.08,.97),xticks=[0,.3,.6],yticks=[0,.4,.8],xlabel='$U/D_0$',ylabel='$h_i/D_0$')
   photo=Image.open(source(ROUND3/'Data'/f'M3_{chr(97+j)}_photos_{case}.png')).convert('RGB')
   bounds=[(10,266),(279,536),(550,806)] if j%2==0 else [(19,274),(289,545),(559,815)]
   f.text(x-.025,.443,f'({chr(101+j)})  Configurations at $U/D_0$',fontsize=11)
   for k,(lo,hi) in enumerate(bounds):
    p=ax(f,[x-.025+k*.137,.16,.128,.23]);p.imshow(photo.crop((lo,176 if j<2 else 179,hi,555 if j<2 else 557)));p.axis('off');p.set_title(['0','0.11','0.30'][k],fontsize=11,pad=6)
  f.legend([Line2D([],[],c=BLUE),Line2D([],[],c=PURPLE),Line2D([],[],c=INK,marker='o',mfc='white',ls=''),Line2D([],[],c=INK),Line2D([],[],c=INK,ls='--')],['Lower','Upper','Experiment','Model','FEM'],ncol=3,loc='lower center',bbox_to_anchor=(.5,.025),columnspacing=1.2)
  save(f,'Figure3_'+('a_b_e_f' if page==0 else 'c_d_g_h'),'Physical end exchange. '+('(a,b)' if page==0 else '(c,d)')+' Head trajectories for '+('RR' if page==0 else 'RL')+'–TrBc and –TcBr: experimental circles, beam-model solid lines and FEM dashed lines. Lower and upper heads use teal and magenta. '+('(e,f)' if page==0 else '(g,h)')+' The corresponding photographed configurations are placed directly below each history, at U/D0 = 0, 0.11 and 0.30. D0 is the initial separation of the tracked root markers; these head observables differ from the mean-mouth coordinates of Figure 2. TrBc means rectangular top/crossbar bottom, and TcBr exchanges these end geometries. RR–TrBc transfers at U/D0 = 0.114–0.118 experimentally and near 0.192 in the model. Both end arrangements contributed to family identification.','每个case的实验/模型/FEM曲线下直接放同case照片；两个case一页保证曲线和真实物件都清楚，不用缩小文字挤进一页。')

def figure3_design():
 words=['00>10','00>01','00>10>01','00>10>11'];colors=['#c5ded9','#d6a8bd','#4a7e9b','#d7a954']
 sd=readcsv(ROUND3/'Data/state_words_578.csv')
 f=fig('Figure 3 continued  Widths act through shared bending',8.8)
 for j,ar in enumerate(['RR','RL']):
  a=ax(f,[.13+j*.48,.67,.32,.23],'ij'[j],ar+' opening sequence')
  s=sd[sd.architecture==ar].copy();s['code']=s.word_0p05.map(dict(zip(words,range(4))));z=s.pivot(index='wT_mm',columns='wB_mm',values='code').sort_index().sort_index(axis=1)
  a.pcolormesh(np.arange(1.75,10.26,.5),np.arange(1.75,10.26,.5),z,cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,4.5),4));a.set(xlabel='$w_B$ (mm)',ylabel='$w_T$ (mm)',aspect='equal',xticks=[2,6,10],yticks=[2,6,10]);a.scatter(8,8,marker='*',s=115,c='white',edgecolors=INK,linewidths=1.1)
  a=ax(f,[.15+j*.48,.38,.29,.19]);meshshape(a,ar,8);dim(a,(20,145),(28,145),'$w_T$',(10,6));dim(a,(20,20),(28,20),'$w_B$',(10,-5));a.set_xlim(-4,66)
 f.legend([Patch(fc=c) for c in colors],['Lower only','Upper only','Transfer','Both persist'],loc='center',bbox_to_anchor=(.53,.605),ncol=2)
 a=ax(f,[.16,.11,.76,.17],'k','Contact-moment rate on the same OC state')
 b=interaction[(interaction.U_mm==6)&(interaction.wB==8)&(interaction.wT.isin([3,5]))].sort_values(['family','wT'])
 for key,col,mk,lab in [('frozen_lower',GRAY,'o','Direct shortening'),('induced',BLUE,'s','Lower opening'),('total',PURPLE,'D','Sum')]:
  a.plot(np.arange(4),b[key]*1e4,c=col,marker=mk,label=lab,ls='none',ms=7)
 zero(a);a.set(xticks=range(4),xticklabels=[f'{r.family} {r.wT:g}/8' for r in b.itertuples()],ylabel='$10^4 dp_2/dU$');a.legend(loc='lower center',bbox_to_anchor=(.5,1.30),ncol=3,fontsize=10,handlelength=1)
 note(f,'OC: lower slit open, upper contact closed. $p_2$ is a contact moment.');
 save(f,'Figure3_i_k','Rectangular-neck controls and their mechanism. (i,j) Complete detectable-opening sequences of 289 designs per independently calibrated RR/RL family, followed to U = 24.2 mm with Ai >= 0.05. Stars identify 8/8-mm necks; the physical cross-section immediately below each map defines wT and wB. The RR/RL families have different upper-slit heights and fitted local laws. (k) At U = 6 mm on the stable OC branch, the upper-contact moment rate is decomposed into direct shortening and lower-opening contributions for wT = 3 or 5 mm and wB = 8 mm. Values retain the source energy normalization. The total can reverse sign while the opening-induced contribution retains its family-specific sign. A zero rate is not release; p2 must reach zero.','i/j 保留真实 wT/wB 参数图并下接对应截面；k 用原 dp2/dU 分解解释选择来源。检测bit、接触状态、失稳判据分别定义。')
 f=fig('Figure 3 continued  Two geometry checks against FEM',8.8)
 for row,(ar,w) in enumerate([('RR',2),('RL',4)]):
  y=.68-row*.44;r=rom[ar,w];d=fem[ar,w]
  for col,ks,yl,title in [(0,['x1','x2'],'$x_i$ (mm)','Mouth translation'),(1,['A1','A2'],'$A_i$','Excess aperture')]:
   a=ax(f,[.13+col*.48,y,.33,.20],chr(108+row*2+col),f'{ar} {w}/8: '+title)
   for i,k in enumerate(ks):
    a.plot(r.U,r[k],c=[BLUE,PURPLE][i]);a.plot(d.U.iloc[::10],d[k].iloc[::10],ls='',marker=['o','s'][i],ms=4.5,mfc='white',mec=[BLUE,PURPLE][i],mew=1.1)
   zero(a);a.set(xlabel='$U$ (mm)',ylabel=yl,xlim=(0,24.5),xticks=[0,12,24])
  states_below(f,[.11,y-.205,.35,.12],ar,w,r,[0,20],f'{ar} {w}/8: model sections')
  states_below(f,[.60,y-.205,.35,.12],ar,w,r,[0,20],f'{ar} {w}/8: FEM sections',method='FEM')
 f.legend([Line2D([],[],c=BLUE),Line2D([],[],c=PURPLE),Line2D([],[],c=INK),Line2D([],[],c=INK,marker='o',mfc='white',ls='')],['S1','S2','Model','FEM'],loc='lower center',bbox_to_anchor=(.51,.004),ncol=4)
 save(f,'Figure3_l_o','Continuum checks at two existing geometries. (l,m) RR with wT/wB = 2/8 mm and (n,o) RL with wT/wB = 4/8 mm. Mean-mouth translation and excess aperture use identical fixed mouth-pair definitions in the beam model (lines) and FEM (open symbols). Model and native FEM sections are placed directly below each pair of curves at the displayed shortening. The FEM images are unit-scale in-plane material boundaries; the model images are finite-width beam reconstructions. No local laws are refitted. Full RR/RL width series and force comparisons are provided in the revised SI.','l–o 两个代表几何把ROM和FEM放同轴；每行下方实际模型截面与FEM边界对应同一U；保留不一致。')

def figure4():
 f=fig('Figure 4  Return does not determine later force',8.8)
 for j,(key,yl,ttl) in enumerate([('reaction_model','$P/P_2^-$','Loss and recovery'),('x2','$x_2$ (mm)','Upper-mouth return')]):
  a=ax(f,[.13+j*.48,.69,.33,.20],'ab'[j],ttl)
  for k,w in enumerate([6.78125,8.]):
   r=recovery_paths[w];e=recov[np.isclose(recov.wT_mm,w)].iloc[0];c=[BLUE,PURPLE][k];v=r[key]/e.P2_pre if j==0 else r[key];a.plot(r.U,v,c=c,label=f'{w:g} mm')
   if j==0:
    a.plot([e.U2_mm,e.U2_mm,e.U3_mm],[1,e.P2_post/e.P2_pre,e.P3_pre/e.P2_pre],'o',c=c,mfc='white',ms=5)
  a.set(xlabel='$U$ (mm)',ylabel=yl,xlim=(0,24.5),xticks=[0,12,24]);zero(a)
  if j==0:a.legend(title='$w_T$',loc='lower right',title_fontsize=10)
 e=recov[np.isclose(recov.wT_mm,6.78125)].iloc[0];a=f.axes[0];post=e.P2_post/e.P2_pre
 a.annotate('',(5,1),(5,post),arrowprops=dict(arrowstyle='<->',color=BLUE,lw=1.4));a.text(5.2,.76,'$D_2$',color=BLUE,fontsize=12)
 a.annotate('',(18,e.P3_pre/e.P2_pre),(18,post),arrowprops=dict(arrowstyle='<->',color=BLUE,lw=1.4));a.text(17,.77,'$C_2$',color=BLUE,fontsize=12)
 a.hlines(post,e.U2_mm,18,colors=BLUE,linestyles=':',lw=1.1);a.hlines(e.P3_pre/e.P2_pre,18,e.U3_mm,colors=BLUE,linestyles=':',lw=1.1)
 event_pair(f,[.08,.29,.39,.26],6.78125,'c');event_pair(f,[.56,.29,.39,.26],8,'d')
 f.text(.09,.199,'$P_3^- /P_2^- -1 = +6.39\\%$',color=BLUE,fontsize=12)
 f.text(.56,.199,'$P_3^- /P_2^- -1 = -9.80\\%$',color=PURPLE,fontsize=12)
 f.text(.09,.119,'$D_2=P_2^- - P_2^+$     $C_2=P_3^- - P_2^+$',fontsize=12)
 f.text(.09,.058,'$P_3^- -P_2^- = C_2-D_2$     (endpoint identity)',fontsize=12)
 save(f,'Figure4_a_d','Same sequence and transverse return with different later forces in the reduced model. (a) Reaction normalized by each design’s force immediately before the OC fold, P2−. The instantaneous event loss D2 and subsequent net recovery C2 are endpoint differences on the same curve. (b) Upper mean-mouth translation on the same paths. Only wT differs; wB = 8 mm. (c,d) Full finite-width model sections immediately before and after upper release, directly below the curves, at U = 23.69791 and 11.903875 mm. Both retain upper-mouth return and the same release–fold–release itinerary. Relative to the preceding pre-fold force, the later pre-release force rises by 6.39% or falls by 9.80%. The identity C2 − D2 gives that change; it is not an independently fitted law.','a 力与b位移为同组几何、同U轴；c/d在正下方给真实q重构的事件前后截面；结论来自两个端点力差，不将回程写成力下降的原因。')
 f=fig('Figure 4 continued  The force prediction tested',8.8)
 for row,w in enumerate([6.78125,8.]):
  y=.69-row*.44;r=recovery_paths[w];d=fem['RL',w]
  a=ax(f,[.13,y,.33,.20],chr(101+row*2),f'$w_T={w:g}$ mm: force')
  a.plot(r.U,r.reaction_model*fscale['RL'],c=INK,label='Model');a.plot(d.U,d.F,c=GOLD,lw=1,alpha=.5);a.plot(d.U.iloc[::10],d.F.iloc[::10],'o',c=GOLD,mfc='white',ms=4.5,mew=1,ls='',label='FEM 12 s')
  if w<7:a.plot(ratefem.U.iloc[::20],ratefem.F.iloc[::20],'.',c=PURPLE,ms=4,label='FEM 24 s')
  a.set(xlabel='$U$ (mm)',ylabel='$P$ (N)',xlim=(0,24.5),xticks=[0,12,24]);a.legend(fontsize=10,loc='lower right')
  a=ax(f,[.61,y,.33,.20],chr(102+row*2),'Upper-mouth displacement')
  a.plot(r.U,r.x2,c=PURPLE);a.plot(d.U.iloc[::10],d.x2.iloc[::10],'s',c=PURPLE,mfc='white',ms=4.5,ls='');zero(a);a.set(xlabel='$U$ (mm)',ylabel='$x_2$ (mm)',xlim=(0,24.5),xticks=[0,12,24])
  event=keyresults['wT6.78125_T12' if w<7 else 'wT8_T12']['2']['last_contact_U_mm']
  states_below(f,[.10,y-.207,.36,.13],'RL',w,r,[event-.35,event+.6],'Native FEM event bracket',method='FEM')
  states_below(f,[.60,y-.207,.35,.13],'RL',w,r,[0,event+.6],'Reference and FEM return',method='FEM')
 note(f,'FEM retains return; the rising-force prediction remains unconfirmed.');
 save(f,'Figure4_e_h','Continuum checks of the force-ordering example. (e,f) RL wT = 6.78125 mm; (g,h) RL wT = 8 mm, with wB = 8 mm throughout. Force and upper mean-mouth translation compare the existing model with native FEM records and sections at the displayed U. The model force uses the fixed material conversion at unit out-of-plane thickness. The narrow-neck FEM retains upper opening and return but does not reproduce the model’s rising later pre-event force. Last-positive-contact frames give force changes −10.45% and −10.48% for 12-s and 24-s loading; these dynamic pre-release measurements differ from the model’s fold-to-release metric. RL 8/8 contributed to calibration. The check does not establish mesh-converged equilibrium thresholds; contact and energy histories are retained in SI.','e–h 显式检验Figure4预测，曲线下是原始FEM截面；承认narrow-neck的力趋势未被FEM复现，避免以局部运动吻合作整体验证。')
 f=fig('Figure 4 continued  Two separate experimental results',8.8)
 a=ax(f,[.13,.68,.34,.22],'i','Specimen 3: axial force');a.plot(exp3.Ujaw_mm,exp3.P_global_N,c=INK);a.set(xlabel='$U_{jaw}$ (mm)',ylabel='$P$ (N)')
 a=ax(f,[.61,.68,.34,.22],'j','Specimen 3: marker M2');mm=marks[marks['sample']==3];a.errorbar(mm.Ujaw_mm,mm.marker_dx_mm,yerr=mm.dx_bound_mm,fmt='o',c=PURPLE,capsize=4,lw=1.3,ms=6);zero(a);a.set(xlabel='$U_{jaw}$ (mm)',ylabel='$x_{M2}$ (mm)')
 # Same specimen photographs immediately beneath the two records.
 for k,s in enumerate([3,5]):
  p=ax(f,[.09+k*.45,.36,.38,.18]);im=Image.open(source(ROUND3/'Data'/f'Sample{s}_CommonInput_Photo.png'));p.imshow(im);p.axis('off');p.set_title(f'({"kl"[k]})  Specimen {s}',fontsize=11,pad=5)
 a=ax(f,[.14,.10,.76,.19],'m','Specimen 5: stage-average force');a.plot(exp5.Ujaw_mm,exp5.P_global_N,c=INK)
 for k,r in means.iterrows():
  a.axvspan(r.U_start,r.U_end,color=[BLUE,PURPLE,GOLD][k],alpha=.12);a.hlines(r.mean_N,r.U_start,r.U_end,color=[BLUE,PURPLE,GOLD][k],lw=2.8);a.text((r.U_start+r.U_end)/2,r.mean_N+.05,f'{r.mean_N:.3f} N',ha='center',fontsize=11,color=[BLUE,PURPLE,GOLD][k])
 a.set(xlabel='$U_{jaw}$ (mm)',ylabel='$P$ (N)')
 note(f,'Specimen 3: reference crossing. Specimen 5: decreasing stage means.');
 save(f,'Figure4_i_m','Separate experimental observations. (i,j) The force record of specimen 3 and six manually verified positions of its ink marker M2, with image-picking bounds. The marker crosses its initial transverse position across the interval containing S1 opening and a force drop; the rapid trajectory is not resolved. (k,l) Actual specimen-3 and specimen-5 photographs at approximately the same jaw travel identify the physical layouts; they are separate specimens. (m) The complete force record of specimen 5 with shaded integration windows and displacement-weighted mean forces 0.6114, 0.3076 and 0.2095 N. The windows are 4.39022–5.78258, 6.21687–10.28244 and 10.70586–14.79372 mm. Local rises remain visible. One specimen was tested per layout. The full five-specimen records remain in SI.','i/j specimen3只支持墨点跨初始位置且横跨力降区间；k/l给真实物件；m specimen5独立支持stage mean下降，不把两者拼成同一器件验证。')

def five_section(a,arch,y2=32.4,y4=49.2,labels=True):
 a.add_patch(Rectangle((-5,0),10,80,fc='#e2eaee',ec=INK,lw=1.2))
 for i,(y,ch) in enumerate(zip([16,y2,40,y4,64],arch),1):
  s=1 if ch=='R' else -1;head=-s*(5-1.02137834-.57862166);mouth=s*5
  a.plot([head,mouth],[y,y],c='white',lw=3.1);a.plot([head,mouth],[y,y],c=SITE[i],lw=1.2);a.add_patch(Circle((head,y),.57862166,fc='white',ec=INK,lw=.75))
  if labels:a.text(mouth+s*3,y,f'S{i}',ha='left' if s>0 else 'right',va='center',fontsize=10,color=SITE[i])
 for y in [-2,80]:a.add_patch(Rectangle((-7,y),14,2,fc=GRAY,ec=INK,lw=1))
 a.set(xlim=(-22,22),ylim=(-7,88),aspect='equal');a.axis('off')

def figure5():
 base=Path('F:/CodexOutputs/日常小问题/Manuscript_Coherent_Reanalysis_20261109/Data')
 common=readjson(base/'common_results_resolved.json');refs=readjson(base/'common_refs.json');by={z['case_id']:z for z in common};examples=readjson(N5/'common_examples_refined.json')
 pal={'S1':SITE[1],'S2':SITE[2],'S3':SITE[3],'S4':SITE[4],'S5':SITE[5],'S2+S4':INK,'S1+S5':INK,'NE':'#f4e5c4','NS':'#bcc3c6'};keys=list(pal)
 f=fig('Figure 5  Positions and orientations select release',9.0)
 for j,z in enumerate(examples):
  y=.704-j*.285;ar=z['arch'];a=ax(f,[.07,y-.01,.28,.20],chr(97+2*j),ar);five_section(a,ar);dim(a,(-20,0),(-20,z['y2']),'$y_2$',(-5,0));dim(a,(20,0),(20,z['y4']),'$y_4$',(5,0));a.set_xlim(-30,30)
  a=ax(f,[.48,y,.43,.18],chr(98+2*j),'First-releasing contact')
  rr=[by[t['case_id']] for t in refs if t['group']=='position' and by[t['case_id']]['arch']==ar];xs=sorted(set(r['y2'] for r in rr));ys=sorted(set(r['y4'] for r in rr));zz=np.full((len(ys),len(xs)),np.nan)
  for r in rr:zz[ys.index(r['y4']),xs.index(r['y2'])]=keys.index(r['first'])
  a.pcolormesh(xs,ys,zz,shading='nearest',cmap=ListedColormap(list(pal.values())),norm=BoundaryNorm(np.arange(-.5,len(keys)),len(keys)))
  a.plot(z['y2'],z['y4'],'o',ms=7,mfc='white',mec=INK,mew=1.4);a.set(xlabel='$y_2$ (mm)',ylabel='$y_4$ (mm)',xticks=[20,28,36],yticks=[44,52,60])
  f.text(.06,y-.04,f'{z["first"]} at {z["Uc"]:.3f} mm',fontsize=10.5,color=pal[z['first']])
 f.legend([Patch(fc=pal[k]) for k in ['S1','S2','S3','S4','S5','S2+S4','NE','NS']],['S1','S2','S3','S4','S5','Joint','No release','No prepared state'],loc='lower center',bbox_to_anchor=(.5,.005),ncol=4,fontsize=10)
 save(f,'Figure5_a_f','Five-slit position controls with unchanged local laws. (a,c,e) The three actual reference layouts RLRLR, RRLRR and RRRRR at y = [16, 32.4, 40, 49.2, 64] mm. The core has L = 80 mm, W = 10 mm and t = 16 mm, and both ends constrain rotation and transverse translation. (b,d,f) Sampled first-release sites as y2 and y4 vary, using 729 designs per orientation pattern. White circles identify the layouts on the left, whose first release occurs at S3, S2 and S1 at U = 7.014, 7.784 and 11.576 mm. The maps start from a checked all-closed prepared state at U = 4 mm and do not establish the virgin-to-prepared route. No matching-ratio variable is introduced into this comparison.','每行一个真实朝向：左侧几何定义y2/y4，右侧原参数结果选择first contact；先固定局部定律再讨论方向。旧matching系数图留SI。')
 f=fig('Figure 5 continued  Geometry sets the return interval',9.0)
 a=ax(f,[.13,.69,.34,.20],'g','Opening, snap and return');dd=D[D.panel=='a']
 for key,col,mk,lab in [('first_opening_U_mm',BLUE,'x','Opening'),('first_snap_U_mm',GOLD,'s','First snap'),('first_snap_back_U_mm',PURPLE,'o','S3 return')]:a.plot(dd.parameter_value_mm,dd[key],c=col,marker=mk,ms={'x':7,'s':8,'o':11}[mk],mfc='none',mew=1.6,zorder={'x':5,'s':4,'o':3}[mk],label=lab)
 a.set(xlabel='$y_2$ (mm)',ylabel='Event $U$ (mm)',xticks=[33.6,34.8,36]);a.legend(loc='upper left',fontsize=10)
 a=ax(f,[.61,.69,.34,.20],'h','Remaining S2 contact')
 for yy,col in zip([34.8,35.2,36.0],[GRAY,BLUE,PURPLE]):
  s=stages[(stages.y2_mm==yy)&(stages.step_mm==.0625)&(stages.chart=='CCOOC')];a.plot(s.U_mm,s.p2*1e4,c=col,label=f'{yy:g}')
 zero(a);a.set(xlabel='$U$ (mm)',ylabel='$10^4 p_2$ (model units)');a.legend(title='$y_2$ (mm)',title_fontsize=10)
 f.text(.075,.592,'(i)  Every sampled S2 position; $y_4=59.2$ mm',fontsize=11)
 for k,yy in enumerate([33.6,34.0,34.4,34.8,35.2,35.6,36.0]):
  a=ax(f,[.067+k*.131,.38,.125,.19]);five_section(a,'RLRLR',yy,59.2,False);a.set_title(f'{yy:g}',fontsize=10,pad=4)
 a=ax(f,[.13,.105,.34,.20],'j','Intermediate-stage span');s=readcsv(N5/'stage_extension_results.csv');a.plot(s.y2_mm,s.duration_mm,'o-',c=BLUE,mfc='white',ms=6);a.set(xlabel='$y_2$ (mm)',ylabel='$\\Delta U$ (mm)',xticks=[33.6,34.8,36])
 a=ax(f,[.61,.105,.34,.20],'k','Force through the stage')
 for yy,col in zip([34.0,35.2,36.0],[GRAY,BLUE,PURPLE]):
  d=stages[(stages.y2_mm==yy)&(stages.step_mm==.0625)];a.plot(d.U_mm,d.reaction_N,c=col,label=f'{yy:g}')
 a.set(xlabel='$U$ (mm)',ylabel='$P_{ref}$ (N)',xlim=(4,11),xticks=[4,6,8,10]);a.legend(title='$y_2$ (mm)',title_fontsize=10)
 note(f,'Model predictions from the prepared state; five-slit FEM is not available.');
 save(f,'Figure5_g_k','Local position series RLRLR with y = [16, y2, 40, 59.2, 64] mm. (g) First opening, first finite snap and first S3 return from the existing parametric study. (h) The retained S2 contact moment on the intermediate CCOOC stage, shown for three y2 values; its zero locates the later release. (i) A reference cross-section for every sampled y2 point is placed below the event and moment curves. Slit gaps are enlarged for visibility. (j) Intermediate-stage spans: no finite CCOOC stage at 33.6, 34.0 or 34.4 mm, and spans 0.903–3.548 mm over 34.8–36.0 mm. (k) Full reference-scaled force paths for three designs. The local model study does not provide five-slit continuum validation; full spacing controls, stability checks and former coefficient sensitivity maps remain in SI.','g事件输入对y2 → h剩余接触p2机制 → i每个点对应截面 → j阶段跨度 → k阶段承载；物理变量主导，first opening/snap/return不混用。')

def figure6():
 seq=Path('F:/CodexOutputs/RL_Sequence_MainSI_Video_20261028/Sequence/Analysis');mp=readjson(seq/'experimental16_motion_mapping.json');cells=mp['cells'];nat={c['orbit_letter']:c for c in cells if c['display']=='EXP'}
 cls={'A':BLUE,'B':'#aa5333','C':'#846ea2','D':'#318675','E':GOLD,'F':'#506777'};ops=['e','r_2','m_v','m_h']
 f=fig('Figure 6  Equivalent placements of slit units',8.5)
 a=ax(f,[.10,.56,.82,.32],'a','Transform the complete reference unit');a.axis('off')
 base=np.array([[0,0],[.15,.9],[-.15,1.8],[.1,2.7]])
 for k,(sx,sy) in enumerate([(1,1),(-1,-1),(-1,1),(1,-1)]):
  pts=base*[sx,sy]+[k*2,1.4 if sy==1 else 4.1];a.plot(*pts.T,c=INK,lw=12,solid_capstyle='butt')
  for yy,sg in [(.7,1),(2.,-1)]:
   xx=np.interp(yy,base[:,1],base[:,0]);a.plot([k*2+xx*sx,k*2+(xx+.22*sg)*sx],[1.4+yy,1.4+yy] if sy==1 else [4.1-yy,4.1-yy],c='white',lw=2)
  a.text(k*2,4.6,f'${ops[k]}$',ha='center',fontsize=15)
 a.set(xlim=(-1,7),ylim=(.5,5.1))
 a=ax(f,[.17,.13,.72,.31],'b','Six classes among sixteen placements');a.set(xlim=(0,4),ylim=(4,0),xticks=np.arange(4)+.5,yticks=np.arange(4)+.5,xticklabels=[f'${o}$' for o in ops],yticklabels=[f'${o}$' for o in ops],xlabel='Upper placement $g_U$',ylabel='Lower placement $g_L$')
 for c in cells:
  x=c['column_upper']-1;y=c['row_lower']-1;letter=c['orbit_letter'];isexp=c['display']=='EXP';a.add_patch(Rectangle((x,y),1,1,fc=cls[letter],alpha=.14,ec=INK,lw=1.1));a.text(x+.5,y+.34,letter,color=cls[letter],ha='center',va='center',fontsize=16);a.text(x+.5,y+.69,'Measured' if isexp else 'Transform',ha='center',fontsize=10,color=INK)
 note(f,'Equivalent boundaries are required for the whole-assembly symmetry.');
 save(f,'Figure6_a_b','Assembly equivalence. (a) Four placements of a complete reference two-slit unit: identity e, half-turn r2 and reflections mv and mh. The mouth sides and unequal carrier geometry transform together. The drawings indicate the operations rather than computed deformed shapes. (b) All sixteen ordered lower/upper placements classified into six classes under equivalent boundaries. Six measured representatives are distinguished from ten transformed records. This table retains the measured placement mapping of the previous full catalogue, whose photographs and event windows remain in SI.','a变换完整物件 → b16到6的明确映射；实测和变换分开。不把相同slit word当同一组装。')
 f=fig('Figure 6 continued  Six measured representatives',9.2)
 base=Path('F:/CodexOutputs/日常小问题/Manuscript_Coherent_Reanalysis_20261109/Data')
 for j,letter in enumerate('ABCDEF'):
  row,col=divmod(j,2);x=.13+col*.48;y=.77-row*.285;c=nat[letter];d=readcsv(base/(c['source_case']+'_tracking.csv'));u=d.u2_compression_mm;v=d.load_N
  a=ax(f,[x,y,.32,.12],chr(99+j),f'{letter}: (${ops[c["row_lower"]-1]}$, ${ops[c["column_upper"]-1]}$)');a.plot(u,v/v.max(),c=cls[letter],lw=1.9);a.set(xlim=(0,15.3),ylim=(-.03,1.1),xticks=[0,5,10,15],yticks=[0,1],xlabel='$U_{jaw}$ (mm)',ylabel='$P/P_{max}$')
  p=ax(f,[x+.02,y-.125,.13,.07]);path=source(c['terminal_photo']['native_png']);im=Image.open(path).convert('RGB').crop(c['terminal_photo']['crop_xyxy_native_px']);p.imshow(im);p.axis('off');f.text(x+.18,y-.105,'$U_{jaw}$\n≈ 15 mm',fontsize=10)
 note(f,'Each force trace is normalized by its own maximum; one specimen per class.');
 save(f,'Figure6_c_h','Six measured representatives. (c–h) Complete force histories for classes A–F, normalized independently by each record’s maximum. Each actual terminal photograph is placed beneath its force history and retains its original aspect ratio. The photos were acquired near 15 mm jaw travel; no physical scale is inferred from a crop. A = (e,e), B = (mh,r2), C = (mh,mv), D = (r2,mv), E = (e,r2), F = (e,mh). The separate numerical covariance test and the full sixteen-placement image/event catalogue remain in SI.','c–h每个实测试件力曲线下方放同试件照片；归一化只比较形状。额外10个变换不冒充新实验。')

if __name__=='__main__':
 for fn in [figure1,figure2,figure3_photos,figure3_design,figure4,figure5,figure6]:fn()
 (ROOT/'data/panel_manifest.json').write_text(json.dumps(panels,ensure_ascii=False,indent=2),encoding='utf-8')
 (ROOT/'data/figure_layout_audit.json').write_text(json.dumps(qa_layout,indent=2))
 (ROOT/'data/shape_checks.json').write_text(json.dumps(shape_checks,indent=2))
 (ROOT/'data/source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 shutil.copy2(__file__,ROOT/'code/redraw_main.py')
