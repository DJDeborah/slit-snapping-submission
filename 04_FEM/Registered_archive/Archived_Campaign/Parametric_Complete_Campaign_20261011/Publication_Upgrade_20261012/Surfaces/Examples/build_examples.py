"""Full-path controlled comparisons for manuscript Figures P2 and P3."""
from pathlib import Path
import csv
import hashlib
import html
import json
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent.parent
SOURCE=ROOT/'FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json'
COLORS=['#0072B2','#009E73','#D55E00','#CC79A7']
SLIT_STYLES=['solid','dashed',(0,(1,1.2))]
GROUPS=[
 dict(name='width',cases=['N3_S1_W8_G0p03_P0','N3_S1_W10_G0p03_P0','N3_S1_W12_G0p03_P0'], labels=['W = 8 mm','W = 10 mm','W = 12 mm'],title='Carrier width',condition='N3-S1 · g₀ = 0.03 mm · p = 0',words='0.50-mm words: S1 / S1 / S3'),
 dict(name='gap',cases=['N3_S2_W10_G0p03_P0','N3_S2_W10_G0p06_P0','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p24_P0'],labels=['g₀ = 0.03 mm','g₀ = 0.06 mm','g₀ = 0.12 mm','g₀ = 0.24 mm'],title='Initial mouth gap',condition='N3-S2 · W = 10 mm · p = 0',words='0.50-mm words: S2 / S2 / S2 / S2'),
 dict(name='position',cases=['N3_S2_W10_G0p12_Pm8','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p12_P8'],labels=['p = −8 mm','p = 0 mm','p = +8 mm'],title='Middle-slit position',condition='N3-S2 · W = 10 mm · g₀ = 0.12 mm',words='0.50-mm words: S2→S1 / S2 / S2'),
]
RL=['N2_RL_W8_G0p12_P0','N2_RL_W10_G0p12_P0','N2_RL_W12_G0p12_P0']

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def load_case(cid,registered):
    folder=ROOT/'FEM_Postprocess/Cases'/cid
    response=folder/'response.csv';metrics=folder/'metrics.json'
    a=np.genfromtxt(response,delimiter=',',names=True,encoding='utf-8-sig')
    r=json.loads(metrics.read_text(encoding='utf-8'));sr=registered[cid]
    assert len(a)==r['frames']==sr['frames']
    assert np.array_equal(a['frame'],np.arange(len(a))) and np.all(np.diff(a['time_s'])>=0)
    assert abs(float(a['F_native_N'].max())-r['native_peak_compressive_force_N'])<1e-12
    assert r['coupled_aperture_candidate_count']==sr['coupled_aperture_candidate_count']
    assert r['opening_word_0p25']==sr['opening_word_0p25'] and r['opening_word_0p50']==sr['opening_word_0p50']
    for e in r['coupled_aperture_candidates']:
        p=e['peak_frame'];q=e['landing_window_minimum_frame']
        assert 0<=p<=q<len(a)
        assert abs(a['epsilon_core_actual'][p]-e['epsilon_core_start'])<1e-12
    copied=HERE/'Data'/f'{cid}_complete_response.csv';shutil.copyfile(response,copied)
    aperture_keys=[k for k in a.dtype.names if k.endswith('_aperture_increment_mm')]
    peak=float(a['F_native_N'].max())
    counts=np.zeros(len(a),dtype=int)
    for e in r['coupled_aperture_candidates']:counts[e['landing_window_minimum_frame']:]+=1
    assert int(counts[-1])==r['coupled_aperture_candidate_count']
    return dict(case_id=cid,data=a,metric=r,aperture_keys=aperture_keys,core_percent=a['epsilon_core_actual']*100,
        force_normalized=a['F_native_N']/peak,cumulative_windows=counts,
        audit=dict(case_id=cid,source_response_csv_sha256=sha(response),copied_complete_response_sha256=sha(copied),
            source_metrics_sha256=sha(metrics),fields_npz_sha256=sr['fields_npz_sha256'],input_sha256=sr['input_sha256'],
            saved_frames=len(a),first_frame=int(a['frame'][0]),final_frame=int(a['frame'][-1]),
            chronology_time_preserved=True,backwards_core_strain_intervals=int(np.sum(np.diff(a['epsilon_core_actual'])<0)),
            force_denominator_raw_positive_path_peak_native_N=peak,candidate_count=r['coupled_aperture_candidate_count'],
            minimum_normalized_force=float((a['F_native_N']/peak).min()),maximum_normalized_force=float((a['F_native_N']/peak).max()),
            original_complete_shape_link='../../../Campaign_Maps_CN.html'))

def style_axis(ax):
    ax.spines[['right','top']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#9bacb5')
    ax.tick_params(colors='#4a606b',labelsize=9,length=3)
    ax.grid(axis='y',color='#dce5e9',linewidth=.6)
    ax.set_axisbelow(True);ax.set_xlabel('Actual core compression ε (%)')

def export(fig,stem):
    files=[]
    for ext in ['png','pdf','svg']:
        p=HERE/'Figures'/f'{stem}.{ext}';fig.savefig(p,dpi=260,facecolor='white');files.append(p)
    plt.close(fig)
    return files

def figure_p2(cases):
    fig,axes=plt.subplots(2,3,figsize=(14.1,8.7))
    for j,group in enumerate(GROUPS):
        force_ax=axes[0,j];aperture_ax=axes[1,j]
        selected=[cases[cid] for cid in group['cases']]
        for i,(case,label) in enumerate(zip(selected,group['labels'])):
            color=COLORS[i]
            line,=force_ax.plot(case['core_percent'],case['force_normalized'],color=color,lw=1.7,label=label)
            assert len(line.get_xdata())==case['audit']['saved_frames']
            for slit,key in enumerate(case['aperture_keys']):
                line,=aperture_ax.plot(case['core_percent'],case['data'][key],color=color,lw=1.6,ls=SLIT_STYLES[slit],alpha=.95)
                assert len(line.get_xdata())==case['audit']['saved_frames']
        for ax in [force_ax,aperture_ax]:style_axis(ax)
        xmax=max(c['core_percent'].max() for c in selected)
        for ax in [force_ax,aperture_ax]:ax.set_xlim(-.1,xmax+.35)
        force_ax.set_ylim(min(-.04,min(c['force_normalized'].min() for c in selected)-.04),1.06)
        force_ax.set_title(f'{"abc"[j]}  {group["title"]}\n{group["condition"]}',loc='left',fontsize=11,pad=12)
        force_ax.set_ylabel('Compressive force / own raw peak')
        force_ax.legend(frameon=False,fontsize=8.8,loc='upper right',handlelength=2.8)
        aperture_ax.set_title(f'{"def"[j]}  Slit aperture increments\n{group["words"]}',loc='left',fontsize=10.5,pad=12)
        aperture_ax.set_ylabel('Mouth increment Δg (mm)')
        aperture_ax.axhline(.5,color='#748892',lw=.7,ls=(0,(3,4)),zorder=0)
        slit_handles=[Line2D([0],[0],color='#334e5c',lw=1.7,ls=SLIT_STYLES[s],label=f'S{s+1}') for s in range(3)]
        aperture_ax.legend(handles=slit_handles,frameon=False,fontsize=9,loc='upper left',ncol=3,handlelength=2.3,columnspacing=1.1)
    fig.suptitle('Geometry redistributes selective opening and the complete force response',x=.055,y=.986,ha='left',fontsize=16,color='#16303f')
    fig.text(.055,.944,'Figure P2 | Whole-domain 2D continuum · controlled width, gap and position comparisons',fontsize=10,color='#526774')
    fig.subplots_adjust(left=.07,right=.983,bottom=.15,top=.846,hspace=.52,wspace=.30)
    fig.text(.055,.080,'Color: changed geometric parameter (upper legends). Line style: slit identity (lower legends). Horizontal guide: Δg = 0.50 mm.',fontsize=8.7,color='#425d6b')
    fig.text(.055,.056,'Every saved frame is retained in its original time order, including end holds and any backward motion of actual core strain.',fontsize=8.7,color='#526774')
    fig.text(.055,.032,'Opening words denote sustained threshold crossings. Force is normalized by each path’s own raw positive compressive peak.',fontsize=8.7,color='#526774')
    return export(fig,'Fig_P2_Controlled_Geometry_Full_Paths')

def mark_candidates(ax,case,color,mode):
    for e in case['metric']['coupled_aperture_candidates']:
        for frame,marker in [(e['peak_frame'],'o'),(e['landing_window_minimum_frame'],'x')]:
            if mode=='force':x=case['core_percent'][frame];y=case['force_normalized'][frame]
            else:x=case['data'][case['aperture_keys'][0]][frame];y=case['data'][case['aperture_keys'][1]][frame]
            ax.plot(x,y,marker=marker,color=color,markerfacecolor='white',markersize=4.7,markeredgewidth=.95,linestyle='none',zorder=7)

def figure_p3(cases):
    fig,axes=plt.subplots(2,2,figsize=(12.8,10.0))
    a,b,c,d=axes.ravel();width_handles=[]
    for i,cid in enumerate(RL):
        case=cases[cid];color=COLORS[i];width=8+2*i;count=case['metric']['coupled_aperture_candidate_count']
        label=f'W = {width} mm · {count} windows'
        width_handles.append(Line2D([0],[0],color=color,lw=1.8,label=label))
        line,=a.plot(case['core_percent'],case['force_normalized'],color=color,lw=1.55)
        assert len(line.get_xdata())==case['audit']['saved_frames']
        mark_candidates(a,case,color,'force')
        for slit,key in enumerate(case['aperture_keys']):
            line,=b.plot(case['core_percent'],case['data'][key],color=color,lw=1.55,ls=SLIT_STYLES[slit])
            assert len(line.get_xdata())==case['audit']['saved_frames']
        line,=c.plot(case['data'][case['aperture_keys'][0]],case['data'][case['aperture_keys'][1]],color=color,lw=1.6)
        assert len(line.get_xdata())==case['audit']['saved_frames']
        mark_candidates(c,case,color,'aperture')
        c.plot(case['data'][case['aperture_keys'][0]][0],case['data'][case['aperture_keys'][1]][0],'o',color=color,ms=4)
        c.plot(case['data'][case['aperture_keys'][0]][-1],case['data'][case['aperture_keys'][1]][-1],'s',color=color,ms=5)
        line,=d.plot(case['core_percent'],case['cumulative_windows'],color=color,lw=1.6)
        assert len(line.get_xdata())==case['audit']['saved_frames']
        d.annotate(str(count),xy=(case['core_percent'][-1],count),xytext=(7,0),textcoords='offset points',color=color,fontsize=11,va='center')
    for ax in [a,b,c,d]:style_axis(ax)
    for ax in [a,b,d]:ax.set_xlim(-.1,23.3)
    a.set_ylim(-.04,1.06);a.set_ylabel('Compressive force / own raw peak')
    a.set_title('a  Complete normalized force response',loc='left',fontsize=11,pad=12)
    b.set_ylabel('Mouth increment Δg (mm)');b.set_title('b  Complete slit opening paths',loc='left',fontsize=11,pad=12)
    b.legend(handles=[Line2D([0],[0],color='#334e5c',lw=1.7,ls=SLIT_STYLES[s],label=f'S{s+1}') for s in range(2)],frameon=False,fontsize=9,loc='upper left',ncol=2)
    c.set_xlabel('S1 mouth increment Δg₁ (mm)');c.set_ylabel('S2 mouth increment Δg₂ (mm)')
    c.set_title('c  Full aperture-space trajectories',loc='left',fontsize=11,pad=12)
    c.set_aspect('equal',adjustable='box');c.set_xlim(-.6,20);c.set_ylim(-.6,20)
    d.set_ylabel('Cumulative v1 coupled windows')
    d.set_title('d  Same opening word, different window counts',loc='left',fontsize=11,pad=12)
    d.set_ylim(-.4,12);d.set_yticks([0,2,4,6,8,10,11])
    d.text(.03,.96,'All widths: S1→S2\nat Δg = 0.10, 0.25 and 0.50 mm',transform=d.transAxes,va='top',fontsize=10,color='#425d6b')
    fig.suptitle('Opening order alone does not specify the rapid mechanical response',x=.065,y=.98,ha='left',fontsize=16,color='#16303f')
    fig.text(.065,.94,'Figure P3 | N2-RL · g₀ = 0.12 mm · p = 0 · actual full saved paths',fontsize=10,color='#526774')
    fig.legend(handles=width_handles,loc='upper center',bbox_to_anchor=(.51,.929),ncol=3,frameon=False,fontsize=10,handlelength=3)
    fig.subplots_adjust(left=.09,right=.963,bottom=.155,top=.825,hspace=.37,wspace=.28)
    fig.text(.065,.083,'○ Candidate pre-loss peak    × Candidate window minimum    ■ Final saved aperture state (panel c).',fontsize=8.8,color='#425d6b')
    fig.text(.065,.059,'Counts 0 / 2 / 11 are observed v1 force–aperture windows, not independent static folds; counts increase at the window-minimum frame.',fontsize=8.7,color='#526774')
    fig.text(.065,.035,'All frames and chronology are preserved, including the end hold and backward strain intervals. No curve smoothing or strain sorting.',fontsize=8.7,color='#526774')
    return export(fig,'Fig_P3_RL_Same_Opening_Different_Response')

def main():
    for folder in ['Data','Figures','QA']:(HERE/folder).mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.5,'axes.labelsize':9.5,'svg.fonttype':'none','pdf.fonttype':42,'path.simplify':False})
    source=json.loads(SOURCE.read_text(encoding='utf-8'));registered={r['case_id']:r for r in source['grid_cells']}
    ids=sorted(set(sum([g['cases'] for g in GROUPS],[])+RL));cases={cid:load_case(cid,registered) for cid in ids}
    assert len(cases)==12 and [cases[c]['metric']['coupled_aperture_candidate_count'] for c in RL]==[0,2,11]
    assert all(cases[c]['metric']['opening_word_'+suffix]=='S1→S2' for c in RL for suffix in ['0p10','0p25','0p50'])
    exports=figure_p2(cases)+figure_p3(cases)
    traces=[]
    for cid,case in cases.items():
        traces.append(dict(case_id=cid,saved_frame_indices=case['data']['frame'].astype(int).tolist(),time_s=case['data']['time_s'].tolist(),
            actual_core_strain_percent=case['core_percent'].tolist(),raw_native_force_N=case['data']['F_native_N'].tolist(),
            force_over_own_raw_positive_peak=case['force_normalized'].tolist(),
            aperture_increment_mm={key.split('_')[0]:case['data'][key].tolist() for key in case['aperture_keys']},
            cumulative_v1_windows=case['cumulative_windows'].tolist(),coupled_candidates=case['metric']['coupled_aperture_candidates']))
    dump(HERE/'Data/COMPLETE_EXAMPLE_TRACES.json',dict(source_sha256=sha(SOURCE),chronology='Saved frame order; actual core strain is not sorted, hold frames are retained.',cases=traces))
    captions={
      'P2':'Figure P2 | Controlled geometric changes redistribute selective opening and the complete mechanical response. Top row: compressive force divided by each path’s own raw positive peak; bottom row: physical Euclidean mouth-distance increments relative to the initial mouth distance. Left: N3-S1 at vertical mouth gap g₀=0.03 mm and p=0, for nominal physical carrier widths W=8,10,12 mm. Centre: N3-S2 at W=10 mm and p=0, for g₀=0.03,0.06,0.12,0.24 mm. Right: N3-S2 at W=10 mm and g₀=0.12 mm, translating the middle slit by p=−8,0,+8 mm. Color identifies the varied parameter; solid, dashed and dotted lines identify S1,S2,S3. The dotted horizontal guide is Δg=0.50 mm. All saved samples of each complete driven-and-hold path are plotted in original time order against actual core compression; neither monotonic strain sorting nor curve smoothing is applied. Opening words are based on a threshold crossing sustained for three saved frames. The full shape sequences remain in the linked original campaign viewer. Width-associated S1/S3 exchange, gap-dependent small-opening order and position-dependent secondary opening are response observations; these curves do not certify continuum equilibrium eigenmodes or static bifurcations.',
      'P3':'Figure P3 | The same slit-opening word can coexist with different rapid-response histories. N2-RL samples with vertical mouth gap g₀=0.12 mm and p=0 at nominal physical widths W=8,10,12 mm all have the sustained opening word S1→S2 at aperture increments 0.10,0.25,0.50 mm, whereas the registered v1 detector identifies 0,2,11 coupled force–aperture windows. (a) Full raw compressive force divided by its own positive peak. (b) Full aperture increments, with solid and dashed lines for S1 and S2. (c) The same complete samples projected into S1–S2 aperture space; the final saved states are marked by squares. (d) Cumulative detected-window count, incremented at each window-minimum frame and plotted against actual core strain in original chronological order. Open circles mark candidate pre-loss peaks; crosses mark candidate window minima in (a,c). Candidate windows use a three-frame median-force signal for detection; the displayed force remains raw. All saved frames, including end holds and 23/21/88 backward core-strain intervals at W=8/10/12 mm, are retained without smoothing or strain sorting. Window counts are operator-dependent observations and are not counts of equilibrium folds or classical snap-back. A zero count means the current detector criteria were not met, rather than the absence of motion or instability.'}
    (HERE/'Figure_Captions_P2_P3_EN.txt').write_text('\n\n'.join(captions.values()),encoding='utf-8')
    cards=[]
    for key,stem in [('P2','Fig_P2_Controlled_Geometry_Full_Paths'),('P3','Fig_P3_RL_Same_Opening_Different_Response')]:
        cards.append('<section><h2>Figure '+key+'</h2><a href="Figures/'+stem+'.png"><img src="Figures/'+stem+'.png" alt="Figure '+key+'"></a><p><a href="Figures/'+stem+'.pdf">PDF</a> · <a href="Figures/'+stem+'.svg">SVG</a> · <a href="Figures/'+stem+'.png">PNG</a></p><p>'+html.escape(captions[key])+'</p></section>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Figures P2/P3: full-path mechanical comparisons</title><style>body{font-family:Arial,sans-serif;background:#edf2f5;color:#193746;margin:0}main{max-width:1240px;padding:28px;margin:auto}p{line-height:1.7}section{background:white;padding:20px;border-radius:12px;margin:22px 0}img{width:100%;height:auto}a{color:#006782}nav{display:flex;gap:20px;flex-wrap:wrap}</style><main><h1>Full-path mechanical comparisons</h1><nav><a href="../FEM_3D_Surfaces_Interactive_CN.html">3D surfaces</a><a href="../../../Campaign_Maps_CN.html">Original maps and complete shape sequences</a><a href="Data/COMPLETE_EXAMPLE_TRACES.json">Every plotted saved sample</a><a href="Figure_Captions_P2_P3_EN.txt">English captions</a><a href="QA/EXAMPLE_FIGURE_QA.json">Source/hash QA</a></nav>__CARDS__</main></html>'''
    (HERE/'Figures_P2_P3_CN.html').write_text(page.replace('__CARDS__',''.join(cards)),encoding='utf-8')
    qa=dict(status='pass_full_chronology_data_and_export_contract',source_aggregate_sha256=sha(SOURCE),script_sha256=sha(__file__),unique_cases=len(cases),
        panels_P2=6,panels_P3=4,all_saved_frames_used=True,curve_path_simplification=False,core_strain_sorted=False,
        P3_operator_window_counts=[cases[c]['metric']['coupled_aperture_candidate_count'] for c in RL],
        P3_backwards_actual_core_strain_intervals=[cases[c]['audit']['backwards_core_strain_intervals'] for c in RL],
        source_cases=[case['audit'] for case in cases.values()],
        exports=[dict(path=str(p.relative_to(HERE)),sha256=sha(p),bytes=p.stat().st_size) for p in exports],
        visual_inspection='pending local PNG inspection',stability_claim='No static bifurcation, fold count, eigenmode identity or snap-back certificate is inferred.')
    dump(HERE/'QA/EXAMPLE_FIGURE_QA.json',qa)
    print(json.dumps(dict(status=qa['status'],unique_cases=len(cases),exports=len(exports),P3_counts=qa['P3_operator_window_counts'],P3_backwards_intervals=qa['P3_backwards_actual_core_strain_intervals']),indent=2))

if __name__=='__main__':main()
