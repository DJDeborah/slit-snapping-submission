"""Shape-led Figure 4 from saved physical-field/node/energy records only.

No solver, eigensolver, constitutive refit or surrogate CAD boundary is used.
Run: E:/anaconda/python.exe -X utf8 Code/redraw_shape_led_figure04.py
"""
from pathlib import Path
import json, hashlib, shutil, os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.text import Text

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Figures'; DATA=ROOT/'Data/Figure04'; RAW=DATA/'Source_Snapshots'; QA=ROOT/'QA/Figure04'
for p in [OUT,DATA,RAW,QA]:p.mkdir(parents=True,exist_ok=True)
BASE=Path('F:/codex/2026-09-14/create-an-image-of/outputs/Section4_Energy_Package/research/modes')
CC=Path('H:/OneDriveTemp/D2/Research/slide6/2026-9-18 Full Mathematical Derivation/CC_RR_RL_Bifurcation_2026-09-22')
COL=['#006D77','#8F2D56','#64518A','#C48726']; INK='#25232B'; GRAY='#AAA5AA'
DIV=LinearSegmentedColormap.from_list('Budapest_div',['#6F2347','#D48BA7','#F9EDDA','#74B7AE','#005E68'])
SEQ=LinearSegmentedColormap.from_list('Budapest',['#FFF4DD','#E1B068','#B94F64','#582D66'])
for name in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf']:
    p=Path('C:/Windows/Fonts')/name
    if p.exists():fm.fontManager.addfont(str(p))
plt.rcParams.update({'font.family':'Times New Roman','font.size':9.5,'font.weight':'bold',
 'axes.labelsize':10,'axes.labelweight':'bold','axes.titlesize':10,'axes.titleweight':'bold',
 'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9,'axes.linewidth':.75,
 'axes.spines.top':False,'axes.spines.right':False,'xtick.direction':'out','ytick.direction':'out',
 'xtick.major.size':3,'ytick.major.size':3,'lines.linewidth':1.4,'lines.markersize':3,
 'mathtext.fontset':'custom','mathtext.rm':'Times New Roman','mathtext.it':'Times New Roman:italic',
 'mathtext.bf':'Times New Roman:bold','pdf.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white','legend.frameon':False})
SOURCES=[]
def source(p,role):
    p=Path(p);h=hashlib.sha256(p.read_bytes()).hexdigest();q=RAW/(h[:12]+'_'+p.name)
    if not q.exists():shutil.copyfile(p,q)
    SOURCES.append({'source':str(p),'sha256':h,'snapshot':str(q.relative_to(ROOT)),'role':role})
    return p
def load(name):return pd.read_csv(source(BASE/name,'saved full-system physical field / diagnostic'))
def title(a,letter,t):a.set_title(f'({letter}) {t}',loc='left',pad=8)
def mark(a,node,lab,color=INK,offset=(4,3)):
    a.plot(node[0],node[1],'o',c=color,ms=2.8)
    a.annotate(lab,node,xytext=offset,textcoords='offset points',color=color,fontsize=9,
               bbox=dict(facecolor='white',edgecolor='none',pad=.15,alpha=.85))

events=json.loads(source(BASE/'event_mechanics.json','saved event mechanics').read_text())
fields=load('event_mode_fields.csv'); nodes=load('event_node_snapshots.csv')
curv=load('event_mode_curvature_components.csv'); ener=load('event_energy_components.csv')
source(BASE/'verification.json','archived state/energy/geometry verification')
source(BASE/'physical_metric_verification.json','archived physical-metric definition and checks')
source(BASE/'portable_model.py','physical-field reconstruction definition; not executed')
source(BASE/'compute_event_mechanics.py','saved state / mode field extraction provenance; not executed')
chosen=[next(e for e in events if e['case']==c and e['event']==k) for c,k in [
 ('RR_T8_B8','release_1'),('RL_T8_B8','lambda'),('RL_T8_B8','release_2')]]
selected_ids=[e['id'] for e in chosen]
for table,name in [(fields,'selected_physical_fields.csv'),(nodes,'selected_node_states.csv'),
                   (curv,'selected_all_curvature_blocks.csv'),(ener,'selected_all_energy_blocks.csv')]:
    table[table.id.isin(selected_ids)].to_csv(DATA/name,index=False)
qstates=[]
for c in ['RR_T8_B8','RL_T8_B8']:
    modelp=BASE/(c+'_model.json');source(modelp,'frozen 29-coordinate finite-director identified V law')
    ep=BASE/(c+'_events_archived.json');certs=json.loads(source(ep,'saved event generalized-coordinate states').read_text())['certificates']
    for e in chosen:
        if e['case']!=c:continue
        cert=next(r for r in certs if r['event']==e['event'] and abs(float(r['before']['U'])-e['U_mm'])<1e-6)
        qstates.append({'event_id':e['id'],'source':cert['before'],'same_U_candidate':cert['after'],
                        'critical_point':cert.get('critical_point'),'mechanics':e})
(DATA/'selected_states_q_and_event_certificates.json').write_text(json.dumps(qstates,indent=2),encoding='utf8')

def nodedict(e,role):
    d=nodes[(nodes.id==e['id'])&(nodes.role==role)]
    return {r.node:np.array([r.x_mm,r.y_mm]) for r in d.itertuples()}

def plot_fields(a,e,role='before',mode=False,alpha=3.,labels=False):
    d=fields[fields.id==e['id']]
    for _,g in d.groupby('element',sort=False):
        if mode:
            xy=g[['x_mm','y_mm']].to_numpy()+alpha*g[['mode_dx_mm','mode_dy_mm']].to_numpy()
            color=COL[0] if e['event']=='lambda' or e['case']=='RR_T8_B8' else COL[1];ls='-';lw=1.4
        elif role=='before':xy=g[['x_mm','y_mm']].to_numpy();color=GRAY;ls='--';lw=1.1
        else:
            xy=g[['landing_x_mm','landing_y_mm']].to_numpy()
            color=COL[int(g.region.iloc[0][4])-1] if 'slit' in g.region.iloc[0] else COL[2]
            ls='-';lw=1.7
        a.plot(xy[:,0],xy[:,1],c=color,ls=ls,lw=lw,zorder=3 if mode else 2)
    n=nodedict(e,role)
    if not mode:
        for i in [1,2]:
            for k in [0,1]:
                c=n[f'C{2*i-1+k}'];r=n[f'R{2*i-1+k}']
                a.plot(*np.vstack([c,r]).T,c=GRAY if role=='before' else COL[3],ls=':',lw=.8)
            # The S−–S+ connector is already retained in the saved assembled geometry.
            sm=n[f'S{i}m'];sp=n[f'S{i}p']
            a.plot(*np.vstack([sm,sp]).T,c=GRAY if role=='before' else COL[i-1],ls='--' if role=='before' else '-',lw=1.2)
    if labels:
        for name in ['B','T']:mark(a,n[name],name,offset=(5,5) if name=='B' else (-10,4))
        for i in [1,2]:
            r=(n[f'R{2*i-1}']+n[f'R{2*i}'])/2
            mark(a,r,f'R{i}',COL[i-1],(-17,4) if i==2 else (4,5))
        for i in [1,2]:
            s=(n[f'S{i}m']+n[f'S{i}p'])/2
            a.plot(*s,'D',c=COL[i-1],ms=2.8)
        a.set(xlabel='x [mm]',ylabel='y [mm]')

fig=plt.figure(figsize=(180/25.4,185/25.4))
gs=fig.add_gridspec(2,3,height_ratios=[1.65,1.],width_ratios=[1.04,1,1])
fig.subplots_adjust(left=.10,right=.98,bottom=.105,top=.895,wspace=.43,hspace=.36)
names=['RR: continuous release','RL E2: interior fold','RL E3: contact release']
for j,(e,name) in enumerate(zip(chosen,names)):
    a=fig.add_subplot(gs[0,j]);plot_fields(a,e,'before');plot_fields(a,e,'after',labels=True)
    ns=nodedict(e,'before');na=nodedict(e,'after')
    for site in [1,2]:
        rb=(ns[f'R{2*site-1}']+ns[f'R{2*site}'])/2;ra=(na[f'R{2*site-1}']+na[f'R{2*site}'])/2
        a.plot(*rb,'o',mfc='white',mec=COL[site-1],ms=3,mew=.8,zorder=5)
        if np.linalg.norm(ra-rb)>1e-6:
            a.annotate('',xy=ra,xytext=rb,arrowprops=dict(arrowstyle='->',color=COL[site-1],lw=.85),zorder=4)
    a.set_aspect('equal');a.set(xlim=(-1,63),ylim=(15,144),xticks=[0,20,40,60],yticks=[20,60,100,140])
    title(a,'abc'[j],name)
    a.text(.02,.025,f'U = {e["U_mm"]:.5f} mm',transform=a.transAxes,fontsize=9)
    a.text(.97,.965,f'{e["source_chart"]} → {e["landing_chart"]}',transform=a.transAxes,fontsize=9,va='top',ha='right')
    # Each inset is a local view of the saved incipient displacement field, never a finite landing.
    mi=a.inset_axes([.54,.62,.43,.235]);plot_fields(mi,e,'before');plot_fields(mi,e,mode=True,alpha=3.)
    source_n=nodedict(e,'before');site=2 if e['event']=='release_2' else 1
    lips=np.array([source_n[f'S{site}m'],source_n[f'S{site}p'],source_n[f'R{2*site-1}'],source_n[f'R{2*site}']])
    center=lips.mean(axis=0);mi.set(xlim=(center[0]-8.5,center[0]+8.5),ylim=(center[1]-6.3,center[1]+6.3))
    mi.set_aspect('equal');mi.set_xticks([]);mi.set_yticks([])
    mi.spines[['top','right']].set_visible(True)
    mi.set_title('3 mm RMS mode',fontsize=9,pad=2,color=COL[0] if j<2 else COL[1])
    r=(source_n[f'R{2*site-1}']+source_n[f'R{2*site}'])/2
    s=(source_n[f'S{site}m']+source_n[f'S{site}p'])/2
    mark(mi,r,f'R{site}',COL[site-1],(-15,4) if site==1 else (-13,-11));mark(mi,s,f'S{site}',COL[site-1],(-11,-12))
    # A true same-U displacement field uses no magnification.
    rms=e['landing_field_RMS_mm'];desc='No finite jump' if j==0 else f'Finite field RMS\n{rms:.3f} mm'
    a.text(.56,.11,desc,transform=a.transAxes,fontsize=9,ha='center',va='bottom',color=COL[2])

parts=[];terms=[];checks=[]
for e in chosen:
    p=e['mode_participation'];parts.append([p['neck_bottom']+p['carrier0']+p['slit1_lips'],p['carrier1'],p['carrier2']+p['slit2_lips']+p['neck_top']])
    q=curv[curv.id==e['id']];tt=[q[~q.component.str.contains('enrichment|geometric_closure')].physical_metric_rayleigh.sum(),q[q.component.str.contains('enrichment')].physical_metric_rayleigh.sum(),q[q.component=='geometric_closure'].physical_metric_rayleigh.sum()]
    terms.append(tt+[sum(tt)]);checks.append({'event':e['id'],'full_curvature_sum':sum(tt),'stored_full_curvature':e['physical_metric_eigen'],'error':sum(tt)-e['physical_metric_eigen']})
    assert abs(checks[-1]['error'])<1e-12
arr=np.array(terms).T*1e5
gd=gs[1,0].subgridspec(2,1,height_ratios=[4,3],hspace=.45)
a=fig.add_subplot(gd[0]);lim=np.max(abs(arr));a.imshow(arr,cmap=DIV,aspect='auto',vmin=-lim,vmax=lim)
a.set_xticks([]);a.set_yticks(range(4),['Quadratic','V','Constraint','Total']);a.spines[:].set_visible(False);title(a,'d','Full curvature ×10⁵')
for (r,c),v in np.ndenumerate(arr):a.text(c,r,'0.00' if abs(v)<1e-8 else f'{v:+.2f}',ha='center',va='center',color='white' if abs(v)>lim*.60 else INK,fontsize=9)
a.text(.5,-.15,'Physical RMS metric: W*/mm²',transform=a.transAxes,ha='center',fontsize=9)
pa=pd.DataFrame(np.array(parts).T*100,columns=['RR','RL_E2','RL_E3'],index=['Lower','Middle','Upper'])
pa.to_csv(DATA/'physical_mode_participation_percent.csv')
a=fig.add_subplot(gd[1]);part=pa.to_numpy();a.imshow(part,cmap=SEQ,aspect='auto',vmin=0,vmax=100)
a.set_xticks(range(3),['RR','RL E2','RL E3']);a.set_yticks(range(3),pa.index);a.spines[:].set_visible(False)
for (r,c),v in np.ndenumerate(part):a.text(c,r,f'{v:.1f}',ha='center',va='center',color='white' if v>55 else INK,fontsize=9)
a.set_title('Physical participation [%]',loc='left',fontsize=9,pad=2)
pd.DataFrame(arr,columns=['RR','RL_E2','RL_E3'],index=['Quadratic_including_direct_cross','V','Constraint','Total']).to_csv(DATA/'curvature_display_matrix.csv')

def ledger(a,e,letter,name,scale):
    z=ener[ener.id==e['id']].copy()
    z['group']=z.component.map(lambda x:'Axial' if x.endswith('_axial') else 'Bending' if x.endswith('_bending') else 'Alignment' if 'alignment' in x else 'Opening' if 'opening' in x else 'Cross' if x=='direct_coupling' else 'V')
    v=z.groupby('group').delta_after_minus_before.sum().reindex(['Axial','Bending','Alignment','Opening','Cross','V'])
    delta=float(v.sum());assert abs(delta-(e['energy_after']-e['energy_before']))<1e-12
    v.to_csv(DATA/(name.replace(' ','_')+'_all_grouped_energy.csv'))
    a.plot(range(6),v.to_numpy()*scale,'o-',c=COL[1],lw=1.2,label='Block ΔW')
    a.plot(range(6),v.cumsum().to_numpy()*scale,'s--',c=INK,lw=1.1,label='Cumulative ΔW')
    a.axhline(0,c=GRAY,lw=.65,zorder=0);a.set_xticks(range(6),v.index,rotation=55,ha='right')
    a.set_ylabel(f'10{chr(0x2076) if scale==1e6 else chr(0x2074)} ΔW');title(a,letter,name)
    a.text(.02,1.015,f'Total ΔW = {delta:.3e}',transform=a.transAxes,fontsize=9,va='bottom')
    a.set_title(f'({letter}) {name}',loc='left',pad=20)
    checks.append({'event':e['id'],'all_energy_blocks_sum':delta,'stored_energy_change':e['energy_after']-e['energy_before']})
ledger(fig.add_subplot(gs[1,1]),chosen[1],'e','E2 full-energy balance',1e6)
ledger(fig.add_subplot(gs[1,2]),chosen[2],'f','E3 full-energy balance',1e4)
fig.legend(handles=[Line2D([],[],c=GRAY,ls='--',label='Source / critical state'),Line2D([],[],c=COL[2],label='Same-U stable candidate'),Line2D([],[],c=COL[0],label='S1: lower'),Line2D([],[],c=COL[1],label='S2: upper')],ncol=2,loc='upper center',bbox_to_anchor=(.54,.998),columnspacing=1.4,handlelength=2)
fig.legend(handles=[Line2D([],[],c=COL[1],marker='o',label='Block ΔW'),Line2D([],[],c=INK,ls='--',marker='s',label='Cumulative ΔW')],ncol=2,loc='lower center',bbox_to_anchor=(.67,.003),columnspacing=1.1,handlelength=1.5)
for t in fig.findobj(Text):
    if t.get_text():t.set_fontsize(max(9,t.get_fontsize()));t.set_fontweight('bold')
for ext in ['png','pdf','svg']:fig.savefig(OUT/('Figure_04.'+ext),dpi=600)
fig.savefig(QA/'Figure_04_preview.png',dpi=180)
plt.close(fig)
caption=('Figure 4. Equilibrium deformation, initial instability and finite energy redistribution in the frozen identified 29-coordinate RR/RL 8/8-mm finite-director model, including V. '
'(a–c) Saved source and same-shortening stable candidate fields for RR first release (U=2.47482 mm), the RL interior fold E2 (3.01451 mm), and RL upper release E3 (11.90388 mm). The reconstructed carriers and slit arms are drawn at equal physical aspect ratio with no finite-displacement magnification; they are model physical fields, not continuum CAD silhouettes. R1/R2 are lower/upper physical mouth midpoints, S1/S2 denote the algebraic roots, and B/T the constrained grip nodes. Gold dotted C–R connections are retained rigid offsets, not extra elastic/contact elements. Local insets show the saved incipient mode at an explicitly magnified 3-mm physical RMS amplitude, rather than a landing trajectory. RR release has a 2.10×10⁻¹¹-mm finite field difference; E2 and E3 candidates have 0.895- and 8.921-mm differences. '
'(d) Signed quadratic, V and constraint-curvature contributions, whose sum is the full constrained second variation normalized by physical-field RMS. Quadratic includes every direct cross coefficient; near-zero E2 curvature is an interior-fold result. The graph norm is not a mass norm. '
'(e,f) Complete E2 and E3 finite-energy block changes and cumulative sum; separate vertical scales preserve their different magnitudes. Axial, bending, alignment, opening, direct cross and V terms are all included. E3 releases bending energy while its opening and cross energies increase. A lower-energy same-U stable candidate and an incipient mode do not alone establish a unique dynamic landing. Native dynamic continuum shapes are compared independently in Figure 2. This identified cohort must not be pooled with current N3/N4 V=0 comparisons.')
(DATA/'full_caption_EN.txt').write_text(caption,encoding='utf8')
short_caption=('Figure 4. Deformation, incipient instability and finite energy redistribution in the frozen identified 29-coordinate RR/RL 8/8-mm finite-director model including V. '
'(a–c) Saved source and same-shortening stable candidate fields: RR continuous release at U=2.47482 mm; RL fold E2 at 3.01451 mm; RL upper release E3 at 11.90388 mm. Carriers and slit arms are model physical-field reconstructions, not CAD silhouettes. Finite shapes use scale 1 and equal physical aspect ratio; local incipient-mode insets use 3-mm physical RMS amplitude. Arrows indicate finite mouth differences, not trajectories. R1/R2 denote lower/upper mouth midpoints, S1/S2 algebraic roots and B/T constrained grips. Dotted gold C–R offsets are rigid, without added elastic/contact energy. '
'(d) Signed quadratic, V and constraint-curvature contributions sum to the full second variation under the physical-field RMS metric; quadratic includes direct cross terms. Physical participation resolves lower/middle/upper regions. '
'(e,f) Complete E2/E3 finite-energy changes and cumulative sums, including axial, bending, alignment, opening, direct cross and V blocks; vertical scales differ. E3 bending release accompanies increased opening/cross energy. Candidates are not uniquely verified dynamic landings; native FEM shapes are separate in Figure 2. The graph metric is not a mass metric, and this cohort is distinct from N3/N4 V=0.')
meta={'figure_number':4,'figure_png':'Figures/Figure_04.png','caption_en':short_caption,'full_caption_en':caption,
 'width_mm':180,'height_mm':185,'shape_area_fraction_design':.62,'caption_word_count':len(short_caption.split()),'panel_map':{'a':'RR continuous-release source/candidate and local incipient mode','b':'RL E2 fold source/candidate and local incipient mode','c':'RL E3 contact-release source/candidate and local incipient mode','d':'full signed constrained curvature','e':'E2 all-block finite-energy balance','f':'E3 all-block finite-energy balance'},
 'model_family':'frozen 29-coordinate finite-director identified V; no N3/N4 V=0','processing':'Only saved physical/node/derivative/energy arrays; no new solver, mode recomputation or refit','checks':checks,
 'source_paths':[s['source'] for s in SOURCES]}
(ROOT/'caption_EN_Figure04_shape_led.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
source(Path(__file__),'new data-only rendering code')
(DATA/'SOURCE_HASH_MANIFEST.json').write_text(json.dumps(SOURCES,indent=2),encoding='utf8')
print(json.dumps({'figure':4,'energy_checks':checks,'files':[str(OUT/('Figure_04.'+x)) for x in ['png','pdf','svg']]},indent=2))
