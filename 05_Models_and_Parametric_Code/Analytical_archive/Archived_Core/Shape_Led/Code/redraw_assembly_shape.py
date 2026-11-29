"""Actual saved assembly shapes at common global strain; no solver or refitting.

All plotted node positions come directly from control_observables.json.
Only rigid horizontal display offsets are used; both axes retain mm.
"""
from pathlib import Path
import json,hashlib,shutil,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.text import Text

ROOT=Path(__file__).resolve().parents[1]
FIG=ROOT/'Figures';DATA=ROOT/'Data/Assembly_Shapes';QA=ROOT/'QA'
for d in [FIG,DATA,QA]:d.mkdir(parents=True,exist_ok=True)
BASE=Path('F:/codex/2026-09-14/create-an-image-of')
SOURCE=BASE/'outputs/Section5_CoreFindings_2026-09-16/control_observables.json'
AUDIT=BASE/'outputs/Section_Writing_Recovery_2026-10-05/Sources/prescribed_interface_exact_reproduction.json'
PREV=BASE/'outputs/Advanced_Science_Manuscript_2026-10-06'
COL=['#006D77','#8F2D56','#64518A','#C48726']
INK='#25232B';GREY='#AAA5AA'
for n in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf']:
    p=Path('C:/Windows/Fonts')/n
    if p.exists():fm.fontManager.addfont(str(p))
plt.rcParams.update({'font.family':'Times New Roman','font.size':9,'font.weight':'bold',
    'axes.labelsize':9,'axes.labelweight':'bold','axes.titlesize':10,'axes.titleweight':'bold',
    'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9,'axes.linewidth':.75,
    'axes.spines.top':False,'axes.spines.right':False,'lines.linewidth':1.35,
    'pdf.fonttype':42,'svg.fonttype':'none','mathtext.fontset':'stix'})
def record(p):
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def panel(a,l,title):a.set_title(f'({l}) {title}',loc='left',pad=7)
def zero(a):a.axhline(0,c=GREY,lw=.6,zorder=0)

def graph(a,b,nodes,offset,col,deformed=False):
    def xy(name):return np.asarray(nodes[name])+np.array([offset,0.])
    for n1,n2 in b['elastic_edges']:
        pts=np.array([xy(n1),xy(n2)])
        a.plot(pts[:,0],pts[:,1],c=col,lw=1.0)
    for c in range(1,b['copies']+1):
        pre=f'c{c}_'
        for i in [1,2]:
            for n1,n2 in [(f'R{2*i-1}',f'S{i}m'),(f'S{i}m',f'S{i}p'),(f'S{i}p',f'R{2*i}')]:
                pts=np.array([xy(pre+n1),xy(pre+n2)])
                a.plot(pts[:,0],pts[:,1],c=col,lw=1.0)
    if b['copies']==2:
        p=xy('c1_T');a.plot(*p,'o',c=col,ms=3)
        a.annotate('J',p,xytext=(4,1),textcoords='offset points',color=col,fontsize=9)
    if deformed:
        p=.5*(xy('c1_R3')+xy('c1_R4'))
        a.plot(*p,'o',mec=INK,mfc='white',ms=3,mew=.75)
        a.annotate('S2',p,xytext=(3,-10),textcoords='offset points',color=INK,fontsize=9)
        for name,dy in [('c1_B',-10),(f'c{b["copies"]}_T',4)]:
            p=xy(name);a.annotate('B' if name=='c1_B' else 'T',p,xytext=(3,dy),textcoords='offset points',fontsize=9,color=col)

d=json.loads(SOURCE.read_text(encoding='utf8'))
audit=json.loads(AUDIT.read_text(encoding='utf8'))
ids=['EXACT_N2_RL','EXACT_N4_RL_serial','EXACT_N4_RL_width16','EXACT_N4_RL_compact_H120']
labels=['Isolated','Serial','Section ×2','Compact']
f=plt.figure(figsize=(180/25.4,178/25.4))
gs=f.add_gridspec(3,2,height_ratios=[1.12,1,1])
ax=[f.add_subplot(gs[i//2,i%2]) for i in range(6)]
f.subplots_adjust(left=.105,right=.98,bottom=.125,top=.945,hspace=.64,wspace=.4)
selected=[];positions=[];arrays=[]

for k,(cid,col,lab) in enumerate(zip(ids,COL,labels)):
    b=d[cid]
    graph(ax[0],b,b['initial_nodes_mm'],k*58,col)
    ax[0].text(k*58,-21,['N2','N4','×2','H120'][k],ha='center',va='top',color=col,fontsize=9)
    ax[0].text(k*58,b['H_mm']+7,f'{b["H_mm"]:g}',ha='center',color=col,fontsize=9)
    r=min(b['rows'],key=lambda rr:abs(rr['strain']-.1))
    selected.append({'case':cid,'H_mm':b['H_mm'],'width_factor':b['width_factor'],'copies':b['copies'],
        'target_global_strain':.1,'selected_global_strain':r['strain'],'U_mm':r['U_mm'],
        'cell1_shortening_strain':r['cell1_shortening_strain'],'cell2_shortening_strain':r['cell2_shortening_strain'],
        'junction_rotation_rad':r['junction_rotation_rad'],'chart':r['chart'],'sample_role':r['sample_role'],
        'nodes_mm':r['nodes_mm'],'initial_nodes_mm':b['initial_nodes_mm'],'elastic_edges':b['elastic_edges']})
    graph(ax[1],b,r['nodes_mm'],k*67,col,True)
    for name,xy in r['nodes_mm'].items():positions.append({'case':cid,'node':name,'global_strain':r['strain'],'U_mm':r['U_mm'],'x_mm':xy[0],'y_mm':xy[1],'display_offset_mm':k*67})
    rr=b['rows'];u=np.array([x['strain'] for x in rr])
    if k:
        for child,ls in [(1,'-'),(2,'--')]:
            v=np.array([x[f'cell{child}_shortening_strain'] for x in rr]);ax[2].plot(u,v,c=col,ls=ls)
        ax[4].plot(u,[x['junction_rotation_rad'] for x in rr],c=col)
    mouth=np.array([x['mouth_displacements_over_H'][1]*b['H_mm'] for x in rr])
    ax[3].plot(u,mouth,c=col)
    ax[3].plot(r['strain'],r['mouth_displacements_over_H'][1]*b['H_mm'],'o',c=col,ms=3,mec='white',mew=.4)
    arrays.extend({'case':cid,**{key:val for key,val in x.items() if key!='nodes_mm'}} for x in rr)

ax[0].set(aspect='equal',ylim=(-38,262),xlim=(-25,213),ylabel='y [mm]')
ax[0].set_xticks([]);ax[0].spines['bottom'].set_visible(False);panel(ax[0],'a','Registered reference graph')
ax[1].set(aspect='equal',ylim=(-38,243),xlim=(-20,246),ylabel='y [mm]')
ax[1].set_xticks([]);ax[1].spines['bottom'].set_visible(False)
panel(ax[1],'b','Deformed graph: U/H = 0.10')
# Horizontal display offsets are stated in the caption.
ax[2].axhline(.09919896,c=GREY,ls=':',lw=.7)
ax[2].set(xlim=(0,.2),xlabel='Global shortening U/H',ylabel='Local shortening / cell H')
panel(ax[2],'c','Redistributed cell compression')
ax[2].text(.04,.97,'Solid: lower; dashed: upper',transform=ax[2].transAxes,va='top',fontsize=9)
zero(ax[3]);ax[3].set(xlim=(0,.2),xlabel='Global shortening U/H',ylabel='Lower-child mouth x₂ [mm]')
panel(ax[3],'d','Isolated reversal is suppressed')
ax[3].axvline(.10,c=GREY,ls=':',lw=.7)
zero(ax[4]);ax[4].set(xlim=(0,.2),xlabel='Global shortening U/H',ylabel='Interface rotation φJ [rad]')
panel(ax[4],'e','Free shared-interface rotation')
for i,col in enumerate(COL[:2]):
    rows=d[ids[0]]['rows'];u=np.array([r['U_mm'] for r in rows]);v=np.array([r['mouth_displacements_over_H'][i]*120 for r in rows])
    ax[5].plot(u,v,c=col)
    evu=np.array([r['U_cell_mm'] for r in audit['events']])
    ev1=np.array([r['mouth_x_mm'][i] for r in audit['events']]);ev2=np.array([r['mouth_x_mm'][i+2] for r in audit['events']])
    ax[5].scatter(evu,ev1,s=14,facecolors='none',edgecolors=col,lw=.7,zorder=3)
    ax[5].scatter(evu,ev2,s=11,marker='x',c=col,lw=.65,zorder=3)
zero(ax[5]);ax[5].set(xlim=(0,24.2),xlabel='Each-cell shortening U [mm]',ylabel='Mouth displacement xᵢ [mm]')
panel(ax[5],'f','Prescribed-interface consistency')
ax[5].text(.04,.95,'111 saved states',transform=ax[5].transAxes,va='top',fontsize=9)
ax[5].text(22.1,18.4,'S1',color=COL[0],fontsize=9);ax[5].text(22.1,-11.8,'S2',color=COL[1],fontsize=9)
f.legend([Line2D([],[],c=c) for c in COL],labels,ncol=4,frameon=False,loc='lower center',bbox_to_anchor=(.535,.015),columnspacing=1.1,handlelength=1.5)
for t in f.findobj(Text):
    if t.get_text():t.set_fontsize(max(9,t.get_fontsize()));t.set_fontweight('bold')
stem='Figure_06_Assembly_Actual_Shapes'
for ext in ['png','pdf','svg']:f.savefig(FIG/(stem+'.'+ext),dpi=600,facecolor='white')
f.savefig(QA/(stem+'_preview.png'),dpi=180,facecolor='white');plt.close(f)

caption=('Figure 6. Shared-node assembly changes the realized deformation. (a) Registered reference graphs of the isolated RL cell, serial repetition, section-stiffness control and compact assembly. '
'(b) Actual saved nodal graphs at the nearest global U/H=0.10, preserving the dimensional aspect ratio; only horizontal display offsets are applied. J is the shared interface and S2 identifies the upper mouth of the lower cell. These are registered reduced-model graphs, not continuum silhouettes or measured specimens. '
'(c–e) Cell shortening, mouth reversal and interface rotation explain why equal global strain does not impose equal cell strain or preserve isolated motion. Symbols in (d) identify the displayed states. '
'(f) Prescribing complete isolated interface translations, rotations and individual shortening reproduces the archived branch over 111 states (maximum mouth discrepancy 7.46×10⁻¹⁴ mm). This is an assembly-consistency check, not independent FEM validation. '
'Section ×2 multiplies EA by 2 and EI by 8 without widening the slit geometry. All controls retain the frozen identified RL law, including V; no refit or new solve is performed.')
assert len(caption.split())<=190,len(caption.split())
(ROOT/'caption_EN_Figure06_shapes.json').write_text(json.dumps({'figure':6,'caption_en':caption,'word_count':len(caption.split()),'files':{e:str(FIG/(stem+'.'+e)) for e in ['png','pdf','svg']}},ensure_ascii=False,indent=2),encoding='utf8')
pd.DataFrame(positions).to_csv(DATA/'Figure06_selected_deformed_nodes_mm.csv',index=False)
(DATA/'Figure06_selected_shapes.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf8')
(DATA/'Figure06_all_response_records.json').write_text(json.dumps(arrays,ensure_ascii=False,indent=2),encoding='utf8')
for src in [SOURCE,AUDIT]:shutil.copy2(src,DATA/src.name)
archive=ROOT/'Archive/Previous_Figure06';archive.mkdir(parents=True,exist_ok=True)
for ext in ['png','pdf','svg']:
    p=PREV/'Figures'/('Figure_06.'+ext)
    if p.exists():shutil.copy2(p,archive/p.name)
manifest={'sources':[record(SOURCE),record(AUDIT)],'display':'Saved nodes only, rigid x offsets, dimensional equal aspect',
          'solver_used':False,'fitting_used':False,'selected_cases':[{k:v for k,v in r.items()if k not in ['nodes_mm','initial_nodes_mm','elastic_edges']}for r in selected],
          'original_numeric_arrays_preserved':str(DATA/'control_observables.json'),
          'previous_figure_archived':str(archive),'caption':caption,
          'outputs':[record(FIG/(stem+'.'+e))for e in ['png','pdf','svg']]}
(DATA/'SOURCE_MANIFEST_FIGURE06_SHAPES.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print('Saved',stem,'caption words',len(caption.split()))
print(json.dumps(manifest['selected_cases'],indent=2))

