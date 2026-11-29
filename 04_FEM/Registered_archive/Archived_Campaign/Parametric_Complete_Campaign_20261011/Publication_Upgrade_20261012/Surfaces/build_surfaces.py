"""Render sampled continuum response surfaces without adding simulations.

Every facet joins four finite nodes of one registered 3 x 4 grid rectangle.
Missing candidate observations remain holes, and physical gap coordinates are
linear and nonuniform. No inferred stability or dense model evaluation is used.
"""
from pathlib import Path
import csv
import hashlib
import html
import json
import math
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import plotly.offline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SOURCE = ROOT / 'FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json'
FAMILIES = ['N2_RR', 'N2_RL', 'N3_S1', 'N3_S2', 'N3_S3']
GAPS = [.03, .06, .12, .24]
METRICS = [
    dict(key='opening25', title='First opening at Δg ≥ 0.25 mm', zlabel='Core strain (%)', limit=[0,4.5], short='Opening onset', definition='Actual core engineering compression at the first aperture increment crossing of 0.25 mm, sustained for three saved frames. Not camera resolution or a static bifurcation.'),
    dict(key='candidate', title='First coupled force–aperture window', zlabel='Pre-loss core strain (%)', limit=[0,16], short='First coupled window', definition='Actual core compression at the pre-loss peak of the first coupled force–aperture candidate window. Blank where the v1 detector found no candidate; not a static fold certificate.'),
    dict(key='loss', title='Largest coupled force loss', zlabel='Loss / raw path peak (%)', limit=[0,100], short='Relative force loss', definition='Largest median-force difference between candidate peak and window minimum, divided by the same path’s raw positive compressive force peak. Blank where no coupled window was detected.'),
    dict(key='negative', title='Energy-filtered negative driven span', zlabel='Negative / full driven span (%)', limit=[0,100], short='Negative response span', definition='Sum of positive grip increments having energy-qualified negative force secants, divided by the full driven span. Both endpoints require IE ≥ 1% of path maximum and KE/IE ≤ 5%, with AE/IE ≤ 5% when available. Candidate windows with 0.05 s padding are excluded. Eligible coverage is reported separately; this is not a constrained static tangent stiffness.'),
]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def metric_values(r):
    opening = next(t for t in r['opening_thresholds'] if abs(t['threshold_physical_mm']-.25)<1e-12)
    values = [opening['first_actual_core_strain'], r['first_candidate_actual_core_strain'],
              r['max_candidate_force_drop_fraction_of_path_peak'], r['regular_negative_driven_span_fraction']]
    return {m['key']: None if v is None else float(v)*100 for m,v in zip(METRICS, values)}

def make_grids(rows):
    grids=[]
    for family in FAMILIES:
        for plane in ['Width_Gap', 'Position_Gap']:
            xkey = 'W_physical_mm' if plane=='Width_Gap' else 'position_physical_mm'
            xs = [8.,10.,12.] if plane=='Width_Gap' else ([-10.,0.,10.] if family.startswith('N2') else [-8.,0.,8.])
            selected=[r for r in rows if r['family']==family and (r['position_physical_mm']==0 if plane=='Width_Gap' else r['W_physical_mm']==10)]
            assert len(selected)==12
            lookup={(r[xkey],r['g0_physical_mm']):r for r in selected}
            nodes=[]
            for iy,gap in enumerate(GAPS):
                for ix,x in enumerate(xs):
                    r=lookup[x,gap]
                    nodes.append(dict(case_id=r['case_id'], x=x, gap=gap, ix=ix, iy=iy,
                        values=metric_values(r), qualified_coverage_percent=r['energy_qualified_driven_span_fraction']*100,
                        opening_word_0p10=r['opening_word_0p10'], opening_word_0p25=r['opening_word_0p25'],
                        opening_word_0p50=r['opening_word_0p50'], candidate_word=r['candidate_response_word'],
                        candidate_count=r['coupled_aperture_candidate_count'], input_sha256=r['input_sha256'],
                        fields_npz_sha256=r['fields_npz_sha256'], metadata_sha256=r['metadata_sha256']))
            grids.append(dict(family=family, plane=plane, xs=xs, gaps=GAPS, xkey=xkey,
                xlabel='Carrier width W (mm)' if plane=='Width_Gap' else 'Slit translation p (mm)',
                fixed_condition='p = 0 mm' if plane=='Width_Gap' else 'W = 10 mm',
                shifted_slit=None if plane=='Width_Gap' else ('S1' if family.startswith('N2') else 'S2'), nodes=nodes))
    return grids

def faces_for(grid, key):
    faces=[]
    for iy in range(3):
        for ix in range(2):
            ids=[iy*3+ix,iy*3+ix+1,(iy+1)*3+ix+1,(iy+1)*3+ix]
            if all(grid['nodes'][k]['values'][key] is not None for k in ids):
                faces.extend([[ids[0],ids[1],ids[2]], [ids[0],ids[2],ids[3]]])
    return faces

def plot_sheet(grid):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':11,
                         'axes.labelsize':9,'svg.fonttype':'none','pdf.fonttype':42})
    fig=plt.figure(figsize=(13.6,11.0), facecolor='white')
    axes=[]
    for j,m in enumerate(METRICS):
        ax=fig.add_subplot(2,2,j+1,projection='3d');axes.append(ax)
        key=m['key'];faces=faces_for(grid,key);norm=Normalize(*m['limit']);cmap=plt.get_cmap('viridis')
        nodes=grid['nodes']; finite=[n for n in nodes if n['values'][key] is not None]
        polys=[[(nodes[i]['x'],nodes[i]['gap'],nodes[i]['values'][key]) for i in face] for face in faces]
        if polys:
            colors=[cmap(norm(sum(nodes[i]['values'][key] for i in face)/3)) for face in faces]
            coll=Poly3DCollection(polys,facecolors=colors,edgecolors=(.12,.22,.27,.50),linewidths=.65,alpha=.81)
            ax.add_collection3d(coll)
        ax.scatter([n['x'] for n in finite],[n['gap'] for n in finite],[n['values'][key] for n in finite],
                   s=27,c='#152a32',edgecolors='white',linewidths=.7,depthshade=False,zorder=9)
        missing=[n for n in nodes if n['values'][key] is None]
        if missing:
            ax.scatter([n['x'] for n in missing],[n['gap'] for n in missing],[0 for _ in missing],
                       s=36,marker='x',c='#9c5160',linewidths=1.3,depthshade=False)
        ax.set_title(f'{"abcd"[j]}  {m["title"]}', loc='left', pad=20, fontweight='medium')
        ax.set_xlabel(grid['xlabel'], labelpad=10);ax.set_ylabel('Vertical mouth gap g₀ (mm)',labelpad=11)
        ax.set_zlabel(m['zlabel'],labelpad=9)
        # The 0.06-mm row remains in the exact facets/dots; omitting its crowded
        # major label avoids overlapping the 0.03-mm label in perspective.
        ax.set_xticks(grid['xs']);ax.set_yticks([.03,.12,.24], ['0.03','0.12','0.24']);ax.set_zlim(*m['limit'])
        ax.set_xlim(min(grid['xs']),max(grid['xs']));ax.set_ylim(min(GAPS),max(GAPS))
        ax.tick_params(axis='both',labelsize=8,pad=1)
        ax.set_zticks(np.linspace(*m['limit'],5) if key=='candidate' else ([0,1,2,3,4] if key=='opening25' else [0,25,50,75,100]))
        ax.view_init(elev=27,azim=-128);ax.set_box_aspect((1.1,1.1,.78))
        for axis in [ax.xaxis,ax.yaxis,ax.zaxis]:
            axis.pane.set_facecolor((.97,.98,.99,1));axis.pane.set_edgecolor('#d7dfe2')
            axis._axinfo['grid']['color']=(.74,.78,.80,.50)
        ax.text2D(.01,.94,f'{len(finite)}/12 defined nodes · {len(faces)//2}/6 faceted rectangles' +
                  (f' · {len(missing)} absent candidates' if missing else ''),transform=ax.transAxes,fontsize=8,color='#4b5c65')
    coverage=[n['qualified_coverage_percent'] for n in grid['nodes']]
    family=grid['family'].replace('_','–')
    plane='Width × gap' if grid['plane']=='Width_Gap' else 'Position × gap'
    shift='' if grid['plane']=='Width_Gap' else f'; translating {grid["shifted_slit"]}'
    fig.suptitle(f'{family} | {plane} | {grid["fixed_condition"]}{shift}',x=.06,y=.985,ha='left',fontsize=16,fontweight='medium',color='#16303f')
    fig.text(.06,.946,'Whole-domain 2D continuum response · 12 computed paths · common height scales across all families',fontsize=10,color='#526774')
    fig.subplots_adjust(left=.025,right=.955,bottom=.145,top=.875,wspace=.05,hspace=.29)
    fig.text(.06,.066,'● Computed node    × No coupled candidate (shown on the floor as a locator, not a zero response).',fontsize=9,color='#2e4552')
    fig.text(.06,.045,'Facets join only fully observed adjacent grid rectangles; no fitted surface, no additional simulations. Gap spacing is physical and nonuniform.',fontsize=8.6,color='#526774')
    fig.text(.06,.025,f'Force–aperture windows and negative secants are driven observations. Eligible energy-filtered coverage in panel d: {min(coverage):.1f}–{max(coverage):.1f}%.',fontsize=8.6,color='#526774')
    stem=f'{grid["family"]}_{grid["plane"]}_FEM_Sampled_Surfaces'
    files=[]
    for ext in ['png','pdf','svg']:
        target=HERE/'Figures'/f'{stem}.{ext}'
        fig.savefig(target,dpi=240,facecolor='white')
        files.append(target)
    plt.close(fig)
    return files

def write_interactive(payload):
    # Bundle Plotly as a local file; no network or runtime service is required.
    assets=HERE/'assets';assets.mkdir(exist_ok=True)
    (assets/'plotly.min.js').write_text(plotly.offline.get_plotlyjs(),encoding='utf-8')
    template=(HERE/'surface_viewer_template.html').read_text(encoding='utf-8')
    (HERE/'FEM_3D_Surfaces_Interactive_CN.html').write_text(template.replace('__SURFACE_PAYLOAD__',json.dumps(payload,ensure_ascii=False)),encoding='utf-8')

def write_gallery(payload):
    cards=[]
    for grid in payload['grids']:
        stem=f'{grid["family"]}_{grid["plane"]}_FEM_Sampled_Surfaces'
        cards.append(f'<section><h2>{grid["family"]} · {grid["plane"].replace("_"," × ")}</h2><a href="Figures/{stem}.png"><img src="Figures/{stem}.png" alt="{stem}"></a><p><a href="Figures/{stem}.pdf">PDF</a> · <a href="Figures/{stem}.svg">SVG</a> · <a href="Figures/{stem}.png">PNG</a></p></section>')
    metriclist=''.join(f'<li><b>{html.escape(m["short"])}</b>: {html.escape(m["definition"])}</li>' for m in METRICS)
    page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FEM 参数研究：3D surface 图集</title><style>body{font-family:Arial,"Microsoft YaHei",sans-serif;margin:0;color:#193746;background:#edf2f5}main{max-width:1200px;margin:auto;padding:32px}h1{font-size:28px}p,li{line-height:1.65}a{color:#006782}section{background:white;padding:18px;margin:24px 0;border-radius:12px}section img{width:100%;height:auto}nav{display:flex;gap:20px;flex-wrap:wrap}code{font-size:12px;word-break:break-all}.note{background:#dcebf1;padding:16px;border-radius:8px}</style><main><h1>FEM 参数研究：3D surfaces</h1><nav><a href="FEM_3D_Surfaces_Interactive_CN.html">旋转与切换指标</a><a href="../../Campaign_Maps_CN.html">原始分类图与完整变形序列</a><a href="../../FEM_Postprocess/Results_Summary_CN.html">既有结果报告</a><a href="Data/SURFACE_NODES_100.csv">100 点原始高度数据 CSV</a></nav><p class="note">四种连续指标用高度表示；slit opening / snapping 顺序仍采用离散地图和完整形状序列。每张图对应实际 3×4 参数网格，facets 只是相邻实测节点之间的平面连接，不代表新计算、光滑拟合或临界边界。gap 坐标按 0.03、0.06、0.12、0.24 mm 的真实距离排列。无候选事件处留空；底面的 × 只是位置标记。</p><p>五个配置，各两组二维切面：width–gap 在 p=0；position–gap 在 W=10 mm。两平面共享每个配置的四个中心点，因此共 100 个唯一几何，非完整三维参数笛卡尔积。静态图使用相同指标的统一高度范围，可跨配置直接比较。</p><ul>__METRICS__</ul>__CARDS__<p>绑定源数据 SHA-256：<code>__SHA__</code>。定义与哈希检查见 <a href="QA/SURFACE_QA.json">QA</a>；复现脚本见 <a href="build_surfaces.py">build_surfaces.py</a>。</p></main></html>'''
    (HERE/'FEM_3D_Surface_Gallery_CN.html').write_text(page.replace('__METRICS__',metriclist).replace('__CARDS__',''.join(cards)).replace('__SHA__',payload['source_sha256']),encoding='utf-8')

def main():
    for d in ['Figures','Data','QA']: (HERE/d).mkdir(parents=True,exist_ok=True)
    data=json.loads(SOURCE.read_text(encoding='utf-8'));rows=data['grid_cells']
    assert len(rows)==100 and all(r['status']=='completed_observables' for r in rows)
    assert not data['validation_errors']
    payload=dict(title='FEM sampled response surfaces', date='2026-10-12', source_sha256=sha(SOURCE),
        script_sha256=sha(__file__), source_relative='../../FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json',
        unique_geometries=100, metrics=METRICS, grids=make_grids(rows), operator=data['operator'],
        surface_contract='Only two triangular planar facets per fully defined original grid rectangle; no facet touches a missing metric node. Actual physical gap spacing; no smoothing or densification.',
        stability_qualification='Driven force/aperture candidates and eligible negative secants do not certify an equilibrium fold, bifurcation or arc-length snap-back.')
    dump(HERE/'Data/SURFACE_DATA.json',payload)
    with (HERE/'Data/SURFACE_NODES_100.csv').open('w',newline='',encoding='utf-8-sig') as f:
        fields=['case_id','family','W_physical_mm','g0_physical_mm','position_physical_mm','opening25_core_strain_percent','first_coupled_pre_loss_core_strain_percent','maximum_coupled_force_loss_percent','negative_full_driven_span_percent','energy_qualified_coverage_percent','opening_word_0p10','opening_word_0p25','opening_word_0p50','candidate_word','candidate_count']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in rows:
            v=metric_values(r)
            writer.writerow(dict(case_id=r['case_id'],family=r['family'],W_physical_mm=r['W_physical_mm'],g0_physical_mm=r['g0_physical_mm'],position_physical_mm=r['position_physical_mm'],
                opening25_core_strain_percent=v['opening25'],first_coupled_pre_loss_core_strain_percent=v['candidate'],maximum_coupled_force_loss_percent=v['loss'],negative_full_driven_span_percent=v['negative'],energy_qualified_coverage_percent=r['energy_qualified_driven_span_fraction']*100,
                opening_word_0p10=r['opening_word_0p10'],opening_word_0p25=r['opening_word_0p25'],opening_word_0p50=r['opening_word_0p50'],candidate_word=r['candidate_response_word'],candidate_count=r['coupled_aperture_candidate_count']))
    exported=[];checks=[]
    for grid in payload['grids']:
        exported.extend(plot_sheet(grid))
        for m in METRICS:
            faces=faces_for(grid,m['key']);finite=[n for n in grid['nodes'] if n['values'][m['key']] is not None]
            assert all(grid['nodes'][i]['values'][m['key']] is not None for face in faces for i in face)
            checks.append(dict(family=grid['family'],plane=grid['plane'],metric=m['key'],defined_nodes=len(finite),absent_nodes=12-len(finite),facets=len(faces),fully_defined_original_rectangles=len(faces)//2,
                minimum=None if not finite else min(n['values'][m['key']] for n in finite),maximum=None if not finite else max(n['values'][m['key']] for n in finite)))
        print(f'Exported {grid["family"]} {grid["plane"]}',flush=True)
    write_interactive(payload);write_gallery(payload)
    captions=['All panels show whole-domain 2D continuum driven-path observations at registered numerical geometries. The width–gap slices fix p=0 mm; position–gap slices fix W=10 mm and translate S1 for N2 or S2 for N3. Physical mouth gap coordinates are 0.03, 0.06, 0.12 and 0.24 mm. Dots are actual computed nodes. Each adjacent fully observed 2×2 rectangle is split into two planar facets solely as a visual guide; no interpolation establishes a physical critical boundary, no smoothing or extra simulations are implied, and rectangles containing an absent observation are omitted. Crosses on the floor mark absent v1 coupled candidates and do not encode zero onset strain or zero force loss. Height ranges are fixed across families for each metric. The ten planes contain 120 node appearances but 100 unique geometries because four central nodes are shared in each family. Opening and coupled-window identity remain categorical sequence observables in the linked original maps and complete shape sequences.']
    for m in METRICS: captions.append(m['title']+': '+m['definition'])
    (HERE/'Figure_Captions_EN.txt').write_text('\n\n'.join(captions),encoding='utf-8')
    qa=dict(status='pass_data_and_export_contract',source_sha256=sha(SOURCE),script_sha256=sha(__file__),source_completed_geometries=100,unique_nodes=100,grid_sheets=10,panel_metrics=4,grid_node_appearances=120,
        unique_missing_candidate_cases=sum(r['first_candidate_actual_core_strain'] is None for r in rows),checks=checks,
        exports=[dict(path=str(p.relative_to(HERE)),sha256=sha(p),bytes=p.stat().st_size) for p in exported],
        interactive_bundled_library=dict(path='assets/plotly.min.js',sha256=sha(HERE/'assets/plotly.min.js')),
        interactive_templates_and_data_bound=True,physical_nonuniform_gap_coordinates=GAPS,missing_observations_never_bridged=True,
        visual_inspection='pending local PNG inspection',browser_render_inspection='not attempted; no file-protocol workaround')
    dump(HERE/'QA/SURFACE_QA.json',qa)
    print(json.dumps(dict(status=qa['status'],sheets=10,figures=len(exported),candidate_missing=qa['unique_missing_candidate_cases']),indent=2),flush=True)

if __name__=='__main__':main()
