"""Standalone traceable results writing from the current registered evidence.

No curve fitting, detector edits, paper edits, browser use or solver launch.
Regenerate after the final extractions to update the stated coverage exactly.
"""
from pathlib import Path
import datetime, hashlib, html, json, re
from urllib.parse import quote

P=Path(__file__).resolve().parent;ROOT=P.parent

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def dump(p,x):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def href(p):return '/'.join(quote(x) for x in Path(p).relative_to(P).parts)
def esc(x):return html.escape(str(x))
def pct(x):return '—' if x is None else f'{100*x:.2f}%'

def run():
    s=read(P/'Data/FEM_OBSERVABLES_ALL_100.json');key=read(P/'Data/KEY_NUMBERS.json');classes=read(P/'Data/COMPLETE_SEQUENCE_CLASSES.json')
    coverage=read(P/'QA/COVERAGE_VERIFICATION.json');rows=s['grid_cells'];completed=[r for r in rows if r['status']=='completed_observables'];lookup={r['case_id']:r for r in completed}
    n=len(completed);full=n==100 and coverage['status']=='complete_100_verified'
    renderer_sha=hashlib.sha256((P/'render_selected_fields.py').read_bytes()+(P/'process_completed_fields.py').read_bytes()).hexdigest()
    def current_files(cid):
        out=P/'Cases'/cid;path=out/'SELECTED_FIGURE_MANIFEST.json'
        if not path.exists():return set()
        m=read(path)
        if m.get('renderer_sha256')!=renderer_sha or m.get('metrics_file_sha256')!=sha(out/'metrics.json'):return set()
        return {Path(f['path']).name for f in m['files'] if Path(f['path']).exists()}
    exported_class_count=sum('Actual_Continuum_Shape_Sequence.png' in current_files(r['representative_case_id']) for r in classes['classes'])
    missing=[r for r in rows if r['status']!='completed_observables'];status='100/100 complete, verified observations' if full else f'{n}/100 completed observations; {100-n} pending infrastructure reruns'
    examples={
      'width':['N3_S1_W8_G0p03_P0','N3_S1_W10_G0p03_P0','N3_S1_W12_G0p03_P0'],
      'gap':['N3_S2_W10_G0p03_P0','N3_S2_W10_G0p06_P0','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p24_P0'],
      'position':['N3_S2_W10_G0p12_Pm8','N3_S2_W10_G0p12_P0','N3_S2_W10_G0p12_P8'],
      'opening_vs_candidates':['N2_RL_W8_G0p12_P0','N2_RL_W10_G0p12_P0','N2_RL_W12_G0p12_P0']}
    assert all(cid in lookup for ids in examples.values() for cid in ids),'An example must use completed registered evidence'
    claims=[];evidence=[];figures=[]
    def ev(eid,path,role='numerical-verification'):
        evidence.append(dict(id=eid,path=str(Path(path).relative_to(P)) if Path(path).is_relative_to(P) else str(Path(path)),sha256=sha(path),role=role))
    def claim(cid,text,eids,status='supported'):claims.append(dict(id=cid,text=text,status=status,evidence_ids=eids))
    ev('E_GRID',ROOT/'Geometry/GRID_MANIFEST.json');ev('E_FEM',P/'Data/FEM_OBSERVABLES_ALL_100.json');ev('E_QA',P/'QA/COVERAGE_VERIFICATION.json');ev('E_WORDS',P/'Data/COMPLETE_SEQUENCE_CLASSES.json')
    ev('E_N2_SCOPE',ROOT/'N2_Analytical/METHODS_AND_RESULTS_EN.md','theory');ev('E_N3_SCOPE',ROOT/'N3_Analytical/CAPTIONS_AND_SCOPE.md','theory')
    ev('E_N2_W3',ROOT/'N2_Analytical/RootLaw_W3/TRANSFER_HYPOTHESIS_KEY_NUMBERS.json','theory');ev('E_N3_W3',ROOT/'N3_Analytical/Geometry_Scaled_Root_Law/CAPTIONS_AND_SCOPE.md','theory')
    for group,ids in examples.items():
        for i,cid in enumerate(ids):ev(f'E_{group}_{i}',P/'Cases'/cid/'metrics.json')
    phase=key['unique_grid']['coupled_candidate_phase_counts'];phase_text=', '.join(f'{v} {k}' for k,v in sorted(phase.items())) or 'no registered coupled candidate'
    md=[
      '# Physical width, slit gap and position govern opening and response sequences',
      f'Coverage: **{status}**. The registered two-dimensional grid contains 100 unique geometries; separate controls are excluded from its counts. This section reports sampled driven continuum responses and independent forward beam hypotheses. [claim:C1]',
      'Each inherited RR, RL, N3-S1, N3-S2 and N3-S3 fixture family samples nominal physical carrier widths W = 8, 10 and 12 mm at initial vertical mouth gaps g₀ = 0.03, 0.06, 0.12 and 0.24 mm. A second plane fixes W = 10 mm and translates the lower slit by −10, 0 or +10 mm in the two-slit families, or the middle slit by −8, 0 or +8 mm in the three-slit families. The four central-position cells are shared, giving 20 unique cells per family. Named grips, end-neck geometry, material and the submitted loading protocol are fixed within each family. The width morph retains slit depth/width ratio and tapers into the unchanged terminal region. W denotes the nominal design thickness; actual local normal thickness is recovered from the morphed envelope. The independently imposed g₀ is a vertical mouth clearance with a slit-face offset taper near the tip, rather than a uniform kerf. [claim:C2]',
      'Opening is the actual Euclidean separation of the registered mouth-node pair minus its initial separation, in physical millimetres. The three reported increments, 0.10, 0.25 and 0.50 mm, define distinct first-crossing words. FEM requires three consecutive saved frames and retains the previous/hit bracket; grouped slits cross in the same saved frame. These thresholds have not been calibrated to video resolution. Actual core-gauge compression uses the measured difference of the two core-cut mean vertical displacements divided by their initial separation: 110 mm for N2 and 80 mm for N3. It differs from grip displacement divided by a nominal gauge and from local logarithmic material strain. [claim:C3]',
      'Increasing physical carrier width can exchange the slit carrying the larger opening. In the N3-S1 fixture at g₀ = 0.03 mm and zero translation, W = 8 and 10 mm produce the 0.50-mm opening word S1, whereas W = 12 mm produces S3. The corresponding observed force-loss windows involve {S1+, S3−}, {S1+, S3−} and {S1−, S3+}, respectively: + denotes aperture growth and − denotes aperture reduction. Their maximum coupled force losses are '+', '.join(pct(lookup[x]['max_candidate_force_drop_fraction_of_path_peak']) for x in examples['width'])+' of each path’s own raw force peak. Thus the change is a redistribution of finite-amplitude opening and reduction across the slit array, rather than merely a shift in one onset strain. [claim:C4]',
      'Initial gap can change small opening order while preserving larger selective opening. For N3-S2 at W = 10 mm and zero translation, g₀ = 0.03, 0.06, 0.12 and 0.24 mm give the 0.10-mm words '+', '.join(lookup[x]['opening_word_0p10'] for x in examples['gap'])+', respectively. All four give S2 at both 0.25 and 0.50 mm. Their maximum coupled force losses are '+', '.join(pct(lookup[x]['max_candidate_force_drop_fraction_of_path_peak']) for x in examples['gap'])+'. The 0.24-mm case contains two observed S2+ force/aperture windows; this does not certify two independent static folds. Small mouth motion, larger useful opening and a rapid force/aperture transient therefore require separate maps. [claim:C5]',
      'Slit position controls secondary opening and the force-loss magnitude at fixed width and gap. For N3-S2 at W = 10 mm and g₀ = 0.12 mm, translating the middle slit by −8, 0 and +8 mm gives the 0.50-mm words S2→S1, S2 and S2. The coupled participant words are {S1+, S2+}, S2+ and S2+, with maximum path-peak-normalized force losses of '+', '.join(pct(lookup[x]['max_candidate_force_drop_fraction_of_path_peak']) for x in examples['position'])+'. These controlled comparisons identify geometry-dependent redistribution along the complete response path; they do not assign a continuum eigenmode to a single final shape. [claim:C6]',
      'Opening order alone does not specify the observed response history. In the RL fixture at g₀ = 0.12 mm and zero translation, W = 8, 10 and 12 mm all give S1→S2 at each reported opening increment, yet the registered operator identifies '+', '.join(str(lookup[x]['coupled_aperture_candidate_count']) for x in examples['opening_vs_candidates'])+' coupled force/aperture windows. The two nonempty first-window pre-loss core strains are '+', '.join(pct(lookup[x]['first_candidate_actual_core_strain']) for x in examples['opening_vs_candidates'][1:])+'. Repeated bursts can be part of a dynamic transient or continuous softening; their number is not a static bifurcation count. An empty force-candidate word only means the defined prominence, force-loss, time/displacement and aperture-change criteria were not jointly met. The complete raw force, mouth trajectories and velocity/energy diagnostics remain available in every cell. [claim:C7]',
      'The reaction-force candidate operator uses a three-frame median to detect and quantify force-loss windows and retains the raw reaction. The reported loss is the median-force window difference divided by the raw path force peak. Its peak prominence is at least 5% of the own-path raw force peak; its loss is at least 10% of that peak within a 0.30-s, 0.25-mm forward grip window. A coupled candidate also changes at least one mouth increment by 0.10 mm. The reported candidate strain is the actual core strain at the median-force peak before that window. Current grid candidate phase counts are '+phase_text+'. Whole-protocol figures retain the fixed-grip hold where present; observed opening/candidate support intervals are labelled from actual grip motion. [claim:C8]',
      'Negative response slope is reported as an observation on eligible positive-grip secants, using raw force divided by the own-path peak. Both endpoints require ALLIE ≥ 1% of its path maximum and ALLKE/ALLIE ≤ 5%, with ALLAE/ALLIE ≤ 5% when available; candidate windows and 0.05-s padding are excluded. The plotted negative span is divided by the whole driven span, while the eligible coverage is retained separately. This denominator differs from the beam maps’ eligible regular-branch coverage. Neither measure is a static constrained tangent certificate. Near-initial aperture return, near-zero geometric mouth distance, actual aperture decrease and lateral mouth-tip reference crossing are also retained separately. Contact reclosure is not established without contact fields; classical arc-length snap-back has not been tested. [claim:C9]',
      'Two independent beam/contact transfer hypotheses accompany the physical grid. The primary hypothesis freezes the inherited dimensional local-root law. The alternative multiplies only the separated local elastic/coupling and barrier blocks by the nominal width ratio cubed, leaving geometry-integrated carriers and fixed end operators separate. All 100 forward beam paths complete under each hypothesis without fitting to the new FEM responses. In N2, the material gap map conflicts with the inherited rigid-section y-compatibility in all 40 cells; residuals of 0.0299–0.1350 mm are retained before a quantified CAD-port projection. The original effective section reduction and finite Euler-neck approximation remain explicit. N3 integrates measured normal sections and reuses exact-cut initial end-compliance matrices only after an unchanged-contributing-domain proof. Cubic root scaling is an effective fixed-flexural-length assumption, rather than an exact similarity result for the full slit-root field. These are separately registered forward predictions, not a claim of analytical/FEM agreement or dynamic-attractor selection. [claim:C10]',
      f'Complete deformation paths are essential to this analysis. The current continuum dataset contains {classes["observation_sequence_classes"]} observation signatures, defined by family, all three threshold opening words, the exact candidate word and phases, and per-slit return observations. One actual saved deformation path is registered per signature; its initial/final states, every opening bracket, every candidate peak/window-minimum pair and the force peak are retained chronologically without truncation. All member cells keep their individual full response files. A common signature does not imply identical continuum fields or eigenmodes. Selected logarithmic-strain plates use actual element integration-point extrema and a common sequence scale at 1× displacement, distinct from the core shortening measure. [claim:C11]',
      'Figure set: the ten discrete continuum parameter sheets show opening order, compact full candidate-word ID/count, first opening core strain, first coupled-window pre-loss core strain, maximum normalized force loss and negative driven-span fraction. Exact words and phases are preserved in the lookup and sequence registry. No interpolation is made between the 3×4 sampled cells. [figure:F1]',
      'Evidence boundary: this campaign establishes controlled geometry-dependent observations under the registered loading and contact implementations. A claim about static bifurcation, a selected dynamic landing or experimental prediction requires the corresponding equilibrium/dynamic/experiment comparison. Contact-backend and saved-frame sensitivity remain visible in the separate controls; no response matching or root-law refit has been applied here. [claim:C12]'
    ]
    if missing:md.append('Incomplete grid cells: '+', '.join(r['case_id']+' ('+r['status']+')' for r in missing)+'. These infrastructure states are excluded from no-event counts.')
    annotated='\n\n'.join(md)+'\n';clean=re.sub(r' \[(?:claim|figure):[^\]]+\]','',annotated)
    trace=P/'Writing_Traceability';trace.mkdir(exist_ok=True)
    (trace/'Manuscript_Parametric_Results_EN_annotated.md').write_text(annotated,encoding='utf-8');(P/'Manuscript_Parametric_Results_EN.md').write_text(clean,encoding='utf-8')
    claim('C1',status,['E_FEM','E_QA']);claim('C2','Registered physical geometry planes retain family fixtures and define W/g0/position explicitly.',['E_GRID'])
    claim('C3','Opening thresholds, actual core shortening and local LE have distinct definitions.',['E_FEM','E_GRID'])
    claim('C4','At N3-S1/g0.03/p0, width swaps the larger-opening slit and force/aperture participants.',['E_width_0','E_width_1','E_width_2'])
    claim('C5','Gap changes small opening words without necessarily changing the larger opening word.',['E_gap_0','E_gap_1','E_gap_2','E_gap_3'])
    claim('C6','Position changes secondary opening and normalized force loss.',['E_position_0','E_position_1','E_position_2'])
    claim('C7','Identical opening order can coexist with different coupled force/aperture observation words.',['E_opening_vs_candidates_0','E_opening_vs_candidates_1','E_opening_vs_candidates_2'])
    claim('C8','Registered candidate and phase definitions qualify sampled driven events.',['E_FEM']);claim('C9','Negative secant coverage and return metrics do not certify static folds or arc-length snapback.',['E_FEM'])
    claim('C10','Both forward beam hypotheses complete with declared transfer approximations and no new FEM fit.',['E_N2_SCOPE','E_N3_SCOPE','E_N2_W3','E_N3_W3'])
    claim('C11','The sequence registry preserves all registered observation signatures and exact representative fields.',['E_WORDS'])
    claim('C12','Static bifurcation and experimental validation remain separate evidence requirements.',['E_FEM','E_QA','E_N2_SCOPE','E_N3_SCOPE'])
    mapfiles=sorted((P/'Figures').glob('*_Continuum_Observed_Maps.png'))
    binding=read(P/'Data/MAP_SNAPSHOT_MANIFEST.json')
    assert len(mapfiles)==len(binding['figures'])==10,'Exactly ten current map sheets are required'
    assert binding['aggregate_data_sha256']==sha(P/'Data/FEM_OBSERVABLES_ALL_100.json'),'Stale map data snapshot'
    for g in binding['figures']:
        for f in g['files']:assert Path(f['path']).exists() and sha(f['path'])==f['sha256'],'Stale map output'

    for i,p in enumerate(mapfiles):ev('E_MAP'+str(i),p)
    figures.append(dict(id='F1',caption='Ten discrete physical geometry maps of sampled continuum observables; exact candidate words have a bound lookup.',evidence_ids=['E_FEM']+['E_MAP'+str(i) for i in range(len(mapfiles))]))
    # Evidence paths are project-relative to this writing manifest directory.
    for e in evidence:
        target=Path(e['path']);target=target if target.is_absolute() else P/target
        import os
        e['path']=os.path.relpath(target,trace)
    dump(trace/'manuscript-map.json',dict(claims=claims,evidence=evidence,figures=figures,required_assets=[c['id'] for c in claims]+['F1']))
    def table(ids):
        body=''
        for cid in ids:
            r=lookup[cid];body+='<tr><td><a href="'+href(P/'Cases'/cid/'metrics.json')+'">'+esc(cid)+'</a></td><td>'+esc(r['opening_word_0p10'])+'</td><td>'+esc(r['opening_word_0p25'])+'</td><td>'+esc(r['opening_word_0p50'])+'</td><td>'+esc(r['candidate_response_word'])+'</td><td>'+pct(r['max_candidate_force_drop_fraction_of_path_peak'])+'</td></tr>'
        return '<div class="scroll"><table><thead><tr><th>实际参数点 / 完整数值</th><th>Δg≥.10</th><th>≥.25</th><th>≥.50 mm</th><th>完整 force/aperture word</th><th>最大 loss / own peak</th></tr></thead><tbody>'+body+'</tbody></table></div>'
    content='<p class="badge">FEM '+str(n)+'/100 · 两套 beam 各100/100 · '+str(classes['observation_sequence_classes'])+' 类完整 continuum observation sequences</p>'
    content+='<p>参数网格、opening 先后、force/aperture 窗口与完整 shape sequence 单独收在本页。数据来自已完成的实际 2D continuum fields；每个表格行可打开其原始 metrics。<a href="../Campaign_Maps_CN.html">交互参数总入口</a> · <a href="Manuscript_Parametric_Results_EN.md">独立英文 Results + Methods</a> · <a href="Data/KEY_NUMBERS.json">统计数据</a> · <a href="QA/COVERAGE_VERIFICATION.json">覆盖与 hashes QA</a>。</p>'
    content+='<p>已完成当前 hash 绑定的代表 shape sequence 图：'+str(exported_class_count)+'/'+str(classes['observation_sequence_classes'])+'；每个完成格点的完整原始 response.csv 与 fields 数据均保留。</p>'
    if missing:content+='<p class="status">仍待完成：'+esc(', '.join(r['case_id']+' — '+r['status'] for r in missing))+ '。这些运行状态不计作“no event”。</p>'
    content+='<h2>Width：可交换承担较大开口的 slit</h2><p>固定 N3-S1 fixture、g₀=.03 mm、position=0：W8/W10 的 ≥.50 mm 开口为 S1，W12 为 S3；对应的 aperture 增长/减少参与者也发生交换。</p>'+table(examples['width'])
    content+='<h2>Gap：小开口顺序与较大选择性开口要分开</h2><p>固定 N3-S2、W10、position=0：四个 gap 的 ≥.10 mm word 不同，但 ≥.25/≥.50 mm 均为 S2。g₀=.24 的两个 S2+ 窗口是动态观测，不是两个独立 static folds。</p>'+table(examples['gap'])
    content+='<h2>Position：影响 secondary opening 和 force loss</h2><p>N3-S2、W10、g₀=.12：中间 slit 向下移8 mm 时，≥.50 mm 变为 S2→S1；零位和向上8 mm 为 S2。各例使用相同家族 fixture、材料和 loading。</p>'+table(examples['position'])
    content+='<h2>同一 opening word，仍可有不同的响应历史</h2><p>N2-RL、g₀=.12、position=0：W8/W10/W12 的三个 opening 阈值均为 S1→S2，coupled force/aperture windows 却为0/2/11。none 表示 v1 detector 没有达到规定阈值，不能读成没有快速运动或没有 instability。</p>'+table(examples['opening_vs_candidates'])
    content+='<h2>如何读这些地图</h2><p>Δg 是实际 Euclidean mouth distance 减去初始值，需连续3个保存帧达到阈值；并列标签只表示同帧达到。actual core strain 为 core cuts 实测缩短/初始 gauge，不是 Ugrip/nominal gauge，也不是局部 LE。Force loss 为三帧 median 力的窗口下降量，除以本路径 raw force peak。C_ID 对应完整候选词，<a href="Data/CANDIDATE_WORD_LOOKUP.csv">查 exact word</a>；候选次数不能替代 static bifurcation 次数。负斜率 driven-span 占比按整个 driven span 作分母，图下注明独立的 eligible energy-filtered coverage。</p><p>FEM '+str(n)+' 个完成格点共 '+str(key['unique_grid']['observed_coupled_aperture_candidates'])+' 个 coupled candidate windows，phase counts：'+esc(phase_text)+ '。响应图保留 hold time；grey bands 标实际 fixed grip。Opening 顺序、aperture decrease、near-initial return、near-zero mouth distance、lateral reference crossing 分别保存。Contact reclosure、静态 tangent loss 和 classical arclength snap-back 需各自证据。</p>'
    content+='<div class="maps">'
    for p in mapfiles:content+='<figure><a href="'+href(p)+'"><img loading="lazy" src="'+href(p)+'" alt="'+esc(p.stem)+'"></a><figcaption>'+esc(p.stem.replace('_',' '))+'</figcaption></figure>'
    content+='</div><h2>完整 shape sequence registry</h2><p>每类按 family、三档 opening words、完整 candidate word/phase、每 slit return observations 区分。代表图只使用该参数点实际保存的 X+U、1× displacement；保留 initial/final、每个 threshold bracket、每个 candidate pre/post 和 force peak，不省去晚期路径。一个 signature 不等于同一 eigenmode 或完全相同 deformation field。每个 member 的独立 response.csv 始终保留。<a href="Data/COMPLETE_SEQUENCE_CLASSES.json">完整登记 JSON</a> · <a href="Data/COMPLETE_SEQUENCE_CLASSES.csv">CSV</a>。</p>'
    for family in sorted({r['family'] for r in classes['classes']}):
        content+='<details open><summary>'+esc(family)+' 的完整观测序列</summary><div class="scroll"><table><tr><th>Signature / representative</th><th>.10 / .25 / .50 mm words</th><th>Exact candidate word</th><th>同类格点</th><th>已导出证据</th></tr>'
        for r in [x for x in classes['classes'] if x['family']==family]:
            cid=r['representative_case_id'];out=P/'Cases'/cid;links=[]
            for name,label in [('Actual_Continuum_Shape_Sequence.png','完整 shapes'),('Continuum_Response.png','完整 response'),('Actual_Continuum_LE_Shape_Sequence.png','actual LE')]:
                if name in current_files(cid):links.append('<a href="'+href(out/name)+'">'+label+'</a>')
            links.append('<a href="'+href(out/'response.csv')+'">raw response.csv</a>')
            content+='<tr><td>'+esc(r['sequence_id'])+'<br>'+esc(cid)+'</td><td>'+esc(' / '.join(r['opening_words'].values()))+'</td><td>'+esc(r['exact_candidate_word'])+'</td><td>'+esc('; '.join(r['all_case_ids']))+'</td><td>'+ ' · '.join(links)+'</td></tr>'
        content+='</table></div></details>'
    content+='<h2>独立 analytical hypotheses 与适用边界</h2><p>Frozen dimensional root law 和仅局部 elastic/barrier blocks 随 W³ 缩放的假设各完成100条 forward paths，未用新 FEM 曲线 refit。N2 的40点 strict material-field registration incompatibilities 原样保留，再用量化 CAD-port projection；其0.85 effective section 与短 Euler neck 是模型假设。N3 使用实际 measured normal sections 及经 unchanged-domain 证明复用的 initial end condensation。两套模型用于检验 transfer assumption；当前报告不宣称 analytical/FEM agreement、dynamic attractor 或 experimental validation。</p>'
    content+='<p class="footer">Generated '+esc(datetime.datetime.now(datetime.timezone.utc).isoformat())+' · Aggregate SHA256 '+esc(sha(P/'Data/FEM_OBSERVABLES_ALL_100.json'))+' · '+esc(status)+'</p>'
    doc='<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Independent parametric results</title><style>body{font-family:Arial,"Microsoft YaHei",sans-serif;margin:0;background:#f5f6f7;color:#20313d;line-height:1.6}main{max-width:1250px;margin:auto;background:white;padding:32px}h1{font-size:27px}h2{font-size:21px;margin-top:32px}.badge{background:#e7f0f1;padding:12px;font-size:19px;font-weight:600}.status{background:#fff2da;padding:12px}a{color:#185774}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #d9dfe3;padding:8px;vertical-align:top;overflow-wrap:anywhere}th{background:#f0f4f5}.maps{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}figure{margin:0}img{width:100%;height:auto}figcaption{font-size:13px}details{margin:18px 0}summary{font-size:17px;font-weight:600;cursor:pointer}.footer{font-size:11px;color:#667;overflow-wrap:anywhere}@media(max-width:800px){main{padding:16px}.maps{grid-template-columns:1fr}}</style><main><h1>Physical width · gap · slit position：独立参数结果</h1>'+content+'</main></html>'
    (P/'Results_Summary_CN.html').write_text(doc,encoding='utf-8')
    dump(trace/'WRITING_EVIDENCE_BINDING.json',dict(coverage_status=coverage['status'],completed_cells=n,aggregate_sha256=sha(P/'Data/FEM_OBSERVABLES_ALL_100.json'),
        summary_html_sha256=sha(P/'Results_Summary_CN.html'),clean_manuscript_sha256=sha(P/'Manuscript_Parametric_Results_EN.md'),examples=examples,
        comparison_scope='Within-FEM controlled examples and separately registered beam transfer assumptions; no cross-model refit or claimed agreement.'))
    print(json.dumps(dict(completed_cells=n,full_verified=full,sequence_classes=classes['observation_sequence_classes'],summary=str(P/'Results_Summary_CN.html')),ensure_ascii=True))

if __name__=='__main__':run()
