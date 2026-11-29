"""Replot frozen carrier-kinematics controls; no refit or new continuation."""
from pathlib import Path
import csv, json, hashlib, shutil, sys, importlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text

sys.stdout.reconfigure(encoding='utf-8')
OUT=Path(__file__).resolve().parent
SRC=Path('F:/CodexOutputs/Sequential_Snapping_Submission_20261025/07_Analytical/Archived_Core/Derivation/Midpoint_Model_Evidence_20261014')
for name in ['Sources','Data','Code','Figures']:(OUT/name).mkdir(parents=True,exist_ok=True)
manifest=[]
def freeze(rel):
    source=SRC/rel; target=OUT/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,target)
    sha=hashlib.sha256(target.read_bytes()).hexdigest()
    assert sha==hashlib.sha256(source.read_bytes()).hexdigest()
    manifest.append(dict(original=str(source),local=rel,sha256=sha))

CASES=['RL_T8_B8','RR_T8_B8','RR_T2_B4']
VARS=['full','one_element','straight']
for case in CASES:
    freeze(f'Sources/{case}_model.json')
    for v in VARS:
        freeze(f'Data/{case}_{v}_h0.1.json')
        freeze(f'Data/{case}_{v}_events.json')
for v in VARS:freeze(f'Data/RL_T8_B8_{v}_h0.05.json')
freeze('Data/RR_T2_B4_straight_h0.05.json')
for p in ['Sources/portable_model.py','Code/ablation.py','Code/refine_events.py','Data/critical_events.csv','manuscript_manifest.json']:
    freeze(p)
sys.path.insert(0,str(OUT/'Sources'))
sys.path.insert(0,str(OUT/'Code'))
from portable_model import Model
from ablation import restrictions

def data(case,v,step='.1'):
    return json.loads((OUT/'Data'/f'{case}_{v}_h0{step}.json').read_text(encoding='utf-8'))
def events(case,v):
    return json.loads((OUT/'Data'/f'{case}_{v}_events.json').read_text(encoding='utf-8'))['events']
def upper(case,v):
    return next((e for e in events(case,v) if e['kind']=='release' and e['slit']==2),None)

# Recompute algebraic checks on the archived states, with no equilibrium solves.
audit=[]
for case in CASES:
    m=Model(case)
    for v in VARS:
        d=data(case,v); R,P=restrictions(m,v)
        assert d['status']=='complete' and d['umax']==24.2
        assert len(d['states'])==243
        assert P.shape[1]==d['dimension_before_closure']
        assert np.allclose(R,np.asarray(d['restriction_matrix']).reshape(-1,m.N),rtol=0,atol=1e-15)
        q=np.array([s['q'] for s in d['states']])
        restriction=float(np.max(abs(q@R.T))) if R.size else 0.
        energy_error=max(abs(m.energy(np.array(s['q']))[0]-s['energy']) for s in d['states'])
        closure_error=max(np.max(abs(m.geometry(np.array(s['q']),s['U'])[0])) for s in d['states'])
        eigenvalues=[s['lambda_min'] for s in d['states']]
        residual=max(s['residual'] for s in d['states'])
        assert max(restriction,energy_error,closure_error)<2e-8
        assert min(eigenvalues)>-1e-10 and residual<2e-9
        evs=events(case,v)
        assert all(e['accepted'] and e['target_valid'] for e in evs)
        audit.append(dict(case=case,variant=v,dimension_before_closure=P.shape[1],
            states=len(d['states']),completed_U_mm=d['states'][-1]['U'],
            maximum_restriction_residual=restriction,
            maximum_frozen_energy_recalculation_error=energy_error,
            maximum_geometric_closure_residual=closure_error,
            maximum_KKT_residual=residual,minimum_saved_chart_eigenvalue=min(eigenvalues),
            upper_release_U_mm=upper(case,v)['U_mm'] if upper(case,v) else None,
            scope='Algebraic verification of archived equilibria; no re-fit, re-solve or dynamic path.') )

evrows=[]
for case in CASES:
    for v in VARS:
        for e in events(case,v):
            evrows.append(dict(case=case,variant=v,kind=e['kind'],slit=e['slit'],U_mm=e['U_mm'],
                source_chart=e['source']['chart'],target_chart=e['target']['chart'],
                delta_x1_mm=e['delta_x_mm'][0],delta_x2_mm=e['delta_x_mm'][1],
                delta_energy_model_units=e['delta_energy'],
                augmented_residual=e['augmented_residual'],target_valid=e['target_valid']))
with (OUT/'Data/Carrier_Event_Verification.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(evrows[0]));w.writeheader();w.writerows(evrows)

diffs=[]
for case in CASES:
    full=[e for e in events(case,'full') if e['kind']!='contact']
    one=[e for e in events(case,'one_element') if e['kind']!='contact']
    assert [(e['kind'],e['slit']) for e in full]==[(e['kind'],e['slit']) for e in one]
    for a,b in zip(full,one):
        diffs.append(dict(case=case,event=a['kind'],slit=a['slit'],
            full_U_mm=a['U_mm'],one_element_U_mm=b['U_mm'],
            one_minus_full_mm=b['U_mm']-a['U_mm']))
with (OUT/'Data/One_Element_Event_Differences.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(diffs[0]));w.writeheader();w.writerows(diffs)
full_rl=upper('RL_T8_B8','full')['U_mm'];straight_rl=upper('RL_T8_B8','straight')['U_mm']
one_rl=upper('RL_T8_B8','one_element')['U_mm']
maxdiff=max(abs(r['one_minus_full_mm']) for r in diffs)
assert np.isclose(full_rl,11.903875479526379,atol=1e-11)
assert np.isclose(straight_rl,8.948816250469983,atol=1e-11)
assert np.isclose(maxdiff,0.082000550483071,atol=1e-10)
assert upper('RR_T2_B4','straight') is None

checks=[]
for case,v in [('RL_T8_B8',v) for v in VARS]+[('RR_T2_B4','straight')]:
    coarse=data(case,v);fine=data(case,v,'.05');a=coarse['states'];b=fine['states'][::2]
    assert np.allclose([x['U'] for x in a],[x['U'] for x in b])
    assert fine['status']=='complete'
    mask=np.ones(len(a),dtype=bool)
    for tr in coarse['transitions']+fine['transitions']:
        mask &= abs(np.array([s['U'] for s in a])-np.mean(tr['bracket_U_mm']))>.15
    err=np.max(abs(np.array([s['x_mm'] for s in a])[mask]-np.array([s['x_mm'] for s in b])[mask]))
    checks.append(dict(case=case,variant=v,steps_mm=[.1,.05],
        maximum_common_U_mouth_difference_outside_0p15mm_event_neighborhood=err,
        number_of_compared_states=int(mask.sum()),
        fine_end_chart=fine['states'][-1]['chart'],
        fine_end_U_mm=fine['states'][-1]['U']))

contract={
    'source_case_scope':'Rectangular terminal-neck RR/RL model families, not physical EXP_TcBr/TrBc specimens.',
    'within_case_fixed':['reference nodes and carrier lengths','slit coefficients including nonquadratic local energy',
                         'contact lower bounds','terminal energies','prescribed end shortening/closure'],
    'between_case':'RR and RL remain separately calibrated; this is a within-case kinematic intervention.',
    'full':'29 coordinates before closure: two curved elastic elements per each of the three intact carrier spans.',
    'one_element':'20 coordinates before closure: the two halves are constrained to one quadratic director field and one axial stretch per intact span; curvature is retained.',
    'straight':'14 coordinates before closure: director values throughout each intact span are equal and the two stretches equal; each span can rotate and stretch, but its curvature is suppressed.',
    'restriction_source':'Code/ablation.py restrictions(); original matrices are stored in every path JSON.',
    'boundary':'Same end position/shortening closure and unchanged compliant terminal energy in each comparison. Core110 mm plus two5-mm terminal necks; reference vertical endpoint span120 mm.',
    'control_does_not_isolate':'Changing admissible kinematics changes the entire relaxed equilibrium path, including initial seating and force distribution; the straight variant does not preserve the full variant’s early event itinerary.',
    'finite_events':'Exact event states from augmented equilibrium equations; source/target at identical U. The target is a locally continued stable candidate, not a uniquely selected physical dynamic landing.',
    'geometry_continuum':'Carrier axes and local slit laws are a reduced model; no new continuum solve, mesh convergence or independent experiment is presented.',
}
summary=dict(RL_upper_release_full_mm=full_rl,RL_upper_release_straight_mm=straight_rl,
    RL_straight_advance_mm=full_rl-straight_rl,
    RL_upper_release_one_element_mm=one_rl,
    RL_one_minus_full_mm=one_rl-full_rl,
    maximum_one_element_event_input_abs_difference_mm=maxdiff,
    max_difference_case='RL_T8_B8 upper release',
    RR_T2_B4_upper_full_mm=upper('RR_T2_B4','full')['U_mm'],
    RR_T2_B4_upper_one_element_mm=upper('RR_T2_B4','one_element')['U_mm'],
    RR_T2_B4_straight_upper_release=None,
    RR_T2_B4_straight_computed_end_mm=24.2,
    rounding_note='0.082 mm is the rounded maximum0.08200055048 mm, not a strict tolerance of0.08200000000 mm.',
    contract=contract,algebraic_state_checks=audit,archived_step_checks=checks)
(OUT/'Data/Carrier_Control_Verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

INK='#253640';GRAY='#72808A'
COL={'full':'#226D9C','one_element':'#238C6B','straight':'#C66D32'}
STYLE={'full':'-','one_element':(0,(3,1.5)),'straight':(0,(5,2,1,2))}
LABEL={'full':'Full curved carriers','one_element':'One curved element per span','straight':'Curvature suppressed'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.2,'axes.labelsize':10.2,
    'axes.titlesize':11.2,'xtick.labelsize':9,'ytick.labelsize':9,
    'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.75,
    'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,
    'pdf.fonttype':42,'svg.fonttype':'none','savefig.facecolor':'white'})

fig,axs=plt.subplots(2,2,figsize=(9.2,6.15))
fig.subplots_adjust(left=.082,right=.981,bottom=.103,top=.876,hspace=.65,wspace=.50)
handles=[Line2D([],[],c=COL[v],ls=STYLE[v],lw=1.8,label=LABEL[v]) for v in VARS]
fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.53,.991),ncol=3,
    frameon=False,fontsize=9.2,columnspacing=1.45,handlelength=2.7)

p_ref=max(s['contact_resistance'][1] for s in data('RL_T8_B8','full')['states'])
def scalar(s,what):
    return s['contact_resistance'][1]/p_ref if what=='p' else s['x_mm'][1]

def segments(ax,case,v,what):
    states=data(case,v)['states'];evs=events(case,v)
    lower=-1.;previous=None
    for e in evs+[None]:
        upper_u=e['U_mm'] if e else 25.
        segment=([previous] if previous else [])+[s for s in states if lower<s['U']<upper_u]+([e['source']] if e else [])
        if len(segment)>1:ax.plot([s['U'] for s in segment],[scalar(s,what) for s in segment],c=COL[v],ls=STYLE[v],lw=1.55)
        if e:
            a,b=e['source'],e['target']
            if abs(scalar(a,what)-scalar(b,what))>1e-7:
                ax.plot([e['U_mm']]*2,[scalar(a,what),scalar(b,what)],c=COL[v],ls=':',lw=1.2)
            if e['kind']=='release' and e['slit']==2:
                ax.plot(e['U_mm'],scalar(a,what),'o',mfc='white',mec=COL[v],ms=4.5,mew=1.0,zorder=5)
                ax.plot(e['U_mm'],scalar(b,what),'o',mfc=COL[v],mec=COL[v],ms=3.4,zorder=5)
            lower=e['U_mm'];previous=e['target']

for v in ['straight','full','one_element']:
    segments(axs[0,0],'RL_T8_B8',v,'p');segments(axs[0,1],'RL_T8_B8',v,'x')
axs[0,0].set(xlim=(0,14),ylim=(-.035,1.95),xticks=[0,4,8,12],yticks=[0,.5,1,1.5],
    xlabel='Shortening $U$ (mm)',ylabel='Upper contact moment $p_2/p_{ref}$')
axs[0,0].set_title('h  Upper contact moment reaches zero',loc='left',fontweight='bold',pad=8)
axs[0,0].axhline(0,c=GRAY,lw=.7,zorder=-1)
axs[0,0].text(.04,.92,'RL, $w_T=w_B=8$ mm',transform=axs[0,0].transAxes,fontsize=9.5)
axs[0,1].set(xlim=(0,16),ylim=(-14,10),xticks=[0,4,8,12,16],yticks=[-12,-6,0,6],
    xlabel='Shortening $U$ (mm)',ylabel='Upper mean-mouth motion $x_2$ (mm)')
axs[0,1].set_title('i  Return persists after suppression',loc='left',fontweight='bold',pad=8)
axs[0,1].axhline(0,c=GRAY,lw=.7,zorder=-1)
axs[0,1].annotate('8.949 mm',xy=(straight_rl,2.0),xytext=(4.2,6.5),color=COL['straight'],fontsize=9.1,
    arrowprops=dict(arrowstyle='-',color=COL['straight'],lw=.7))
axs[0,1].annotate('11.904 mm',xy=(full_rl,2.0),xytext=(15.9,6.5),ha='right',color=COL['full'],fontsize=9.1,
    arrowprops=dict(arrowstyle='-',color=COL['full'],lw=.7))

ax=axs[1,0]
labels=['RL 8/8','RR 2/4'];cases=['RL_T8_B8','RR_T2_B4']
for row,case in enumerate(cases):
    for dv,v in zip([.22,0,-.22],VARS):
        e=upper(case,v);yy=1-row+dv
        if e:
            ax.plot(e['U_mm'],yy,'o',c=COL[v],ms=5.7,zorder=5)
            ax.text(e['U_mm']+.45,yy,f"{e['U_mm']:.3f}",fontsize=8.6,color=COL[v],va='center')
        else:
            ax.plot([.1,24.2],[yy,yy],c=COL[v],ls=(0,(2,2)),lw=.8)
            ax.plot(24.2,yy,'>',mfc='white',mec=COL[v],ms=5)
            ax.text(22.9,yy+.12,'No release',fontsize=8.6,color=COL[v],ha='right')
ax.set(xlim=(0,25.1),ylim=(-.42,1.46),xticks=[0,6,12,18,24],yticks=[0,1],yticklabels=labels[::-1],
       xlabel='Upper-contact release input $U$ (mm)')
ax.set_title('j  Curvature controls event timing',loc='left',fontweight='bold',pad=8)
ax.text(.02,-.31,'Neck labels give $w_T/w_B$ in mm.',transform=ax.transAxes,fontsize=8.5,color=GRAY)

ax=axs[1,1]
display=[(r,('RL: lower release' if r['case']=='RL_T8_B8' and r['slit']==1 else
               'RL: OC fold' if r['case']=='RL_T8_B8' and r['event']=='fold' else
               'RL: upper release' if r['case']=='RL_T8_B8' else
               'RR 8/8: lower release' if r['case']=='RR_T8_B8' else
               'RR 2/4: upper release')) for r in diffs]
for i,(r,lab) in enumerate(display):
    y=len(display)-1-i;x=r['one_minus_full_mm']
    ax.plot([0,x],[y,y],c=COL['one_element'],lw=2)
    ax.plot(x,y,'o',c=COL['one_element'],ms=5)
    ax.text(x-.004,y,f'{x:+.4f}',ha='right',va='center',fontsize=8.7,color=COL['one_element'])
ax.axvline(0,c=GRAY,lw=.75)
ax.set(xlim=(-.127,.015),ylim=(-.6,4.7),xticks=[-.12,-.08,-.04,0],
       yticks=np.arange(5),yticklabels=[lab for _,lab in display][::-1],
       xlabel='$U_{one\ element}-U_{full}$ (mm)')
ax.tick_params(axis='y',labelsize=8.4)
ax.set_title('k  Event shifts with curved reduction',loc='left',fontweight='bold',pad=8)

fig.canvas.draw();ren=fig.canvas.get_renderer();width,height=fig.canvas.get_width_height()
outside=[]
for text in fig.findobj(match=Text):
    if not text.get_visible() or not text.get_text().strip():continue
    bb=text.get_window_extent(ren)
    if bb.x0 < -1 or bb.y0 < -1 or bb.x1 > width+1 or bb.y1 > height+1:
        outside.append(dict(text=text.get_text(),bbox=list(bb.bounds)))
assert not outside,outside
stem=OUT/'Figures/SI_S7_continued_carrier_control'
for ext in ['png','pdf','svg']:fig.savefig(stem.with_suffix('.'+ext),dpi=320)
fig.savefig(stem.with_name(stem.name+'_preview').with_suffix('.png'),dpi=140)
plt.close(fig)

caption='''Figure S7 (continued). Carrier curvature changes release timing under fixed local laws. h,i, Upper contact moment and mean-mouth displacement for the RL model with 8-mm upper and lower terminal necks. The three variants share reference geometry, slit coefficients, contact bounds, terminal energies and imposed end shortening. Full curved carriers use two elastic elements per intact span; the one-element restriction retains a single quadratic director field per span; the straight restriction suppresses curvature while allowing each span to rotate and stretch. The same reference moment p_ref, the maximum upper contact moment of the full RL path over0–24.2 mm, normalizes all curves in h. Upper release occurs at U=11.904,11.822 and8.949 mm for the full, one-element and straight variants, respectively. Open and filled symbols mark source and candidate states at the same event input; dotted links show endpoint changes, not a resolved dynamic trajectory. The straight variant still undergoes upper-mouth return, while its earlier seating/opening history differs from the full path. j, Upper-contact release inputs for RL8/8 and RR2/4; the neck labels give upper/lower width in mm. The straight RR2/4 path has no upper release over the computed0–24.2-mm interval. k, Changes in non-contact event inputs when the full model is restricted to one curved element per span: three RL8/8 events, the RR8/8 lower release and the RR2/4 upper release. The largest absolute change is0.0820 mm. These are fixed-parameter kinematic controls within separately calibrated RR and RL families, not additional experiments or physical TcBr/TrBc comparisons.'''
main='''A fixed-parameter kinematic control shows what the curved beam contributes. Suppressing curvature in the three intact carrier spans advances upper release in the RL8/8 model from11.904 to8.949 mm, while upper-mouth return persists. Retaining one curved element per span recovers the full model’s five compared event inputs to a maximum difference of0.0820 mm (Figure S7h–k). Curvature therefore changes the loading of the still-closed slit and the timing of its release; the existence of return does not require an independently free midpoint coordinate.'''
si='''Carrier-kinematics control. We reanalyse the archived RL8/8, RR8/8 and RR2/4 paths using nested restrictions of each case’s frozen29-coordinate model. The reference nodes, local slit coefficients and nonquadratic energy, terminal energy, unilateral-contact bounds and imposed end-shortening closure are unchanged within a case. In the full model, each of the three intact spans comprises two elastic elements. The20-coordinate one-element restriction ties the two halves to one quadratic director field and one uniform axial stretch over the span. The14-coordinate straight restriction additionally sets all director values on each span equal, suppressing its curvature while retaining its rigid rotation and axial stretch. No parameters are re-fitted. RR and RL keep their independently calibrated parameter sets.

The exact event equations give upper-release inputs11.90387548 mm (full),11.82187493 mm (one element) and8.94881625 mm (straight) for RL8/8. Thus the straight restriction advances release by2.95505923 mm. All three exhibit a negative upper mean-mouth displacement change at this event, but the straight model does not retain the full model’s early seating and lower-release/fold itinerary. For RR2/4, the full and one-element upper releases occur at7.56026510 and7.56420401 mm and change the contact chart fromOC toCO; no upper release occurs in the straight path through24.2 mm. The maximum one-element/full difference across these two cases and the RR8/8 lower release is0.08200055 mm, conventionally reported as0.0820 mm. This comparison shows that curvature changes release timing and selected pathways, while an independent midpoint degree of freedom is not necessary for these particular events.

The present supplement adds no new equilibrium solve. All saved states were checked against the original restriction matrices and frozen-model energy/closure functions, and the accepted source/candidate event records are retained. Available0.1/0.05-mm input-step histories are compared at common inputs away from0.15-mm event neighbourhoods; the events themselves are located by augmented stationary equations. Finite jumps join stationary source and locally reached stable candidates at equal input. They do not establish a unique dynamic landing, global branch completeness, or independent experimental/continuum validation.'''
for name,txt in [('Caption_S7_continued.txt',caption),('Main_Section3_Insert.txt',main),('SI_Carrier_Control_Insert.txt',si)]:
    for old,new in [('over0','over 0'),('from11','from 11'),('to8','to 8'),('by2','by 2'),
                    ('non-contact event inputs','release and fold inputs'),
                    ('of0','of 0'),('is0','is 0'),('inputs11','inputs 11'),('at7','at 7'),
                    ('and7','and 7'),('by2','by 2'),('through24','through 24'),
                    ('frozen29','frozen 29'),('The20','The 20'),('The14','The 14'),
                    ('available0','available 0'),('Available0','Available 0'),('from0','from 0'),
                    ('RL8/8','RL 8/8'),('RR8/8','RR 8/8'),('RR2/4','RR 2/4'),
                    ('U=','U = '),('11.904,11.822','11.904, 11.822'),('and8.949','and 8.949'),
                    ('computed0','computed 0'),('(full),11','(full), 11'),('and8.948','and 8.948'),
                    ('fromOC','from OC'),('toCO','to CO'),('as0','as 0')]:
        txt=txt.replace(old,new)
    (OUT/name).write_text(txt+'\n',encoding='utf-8')
(OUT/'Data/source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
result=dict(figure=str(stem.with_suffix('.png')),panel_labels='h–k, continuing existingS7a–g',
    caption='Caption_S7_continued.txt',main_insert='Main_Section3_Insert.txt',si_insert='SI_Carrier_Control_Insert.txt',
    registered_sources=len(manifest),no_new_equilibrium_solve=True,qa_outside_canvas_text=outside,
    p_reference_model_energy_units=p_ref,summary_file='Data/Carrier_Control_Verification.json')
(OUT/'Carrier_Control_Delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
