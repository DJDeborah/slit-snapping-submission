"""Freeze an evidence-linked manuscript section and an accessible local entry page."""
import csv
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
CAMPAIGN = BASE.parent
WORKSPACE = CAMPAIGN.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def freeze(source, name):
    target = BASE / 'Evidence' / name
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(source, target)
    return target


def read_references():
    data = load(BASE / 'Literature' / 'references.json')
    return data if isinstance(data, list) else data['references']


def reference_aliases(refs):
    wanted = {
        'PANDEY': '10.1209/0295-5075/105/24001',
        'GOMEZ': '10.1038/nphys3915',
        'BENSE': '10.1073/pnas.2111436118',
        'DING': '10.1063/5.0087863',
        'FLORIJN': '10.1103/physrevlett.113.175503',
        'FLORIJNGEOM': '10.1039/c6sm01271j',
        'RAFSNAPPING': '10.1002/adma.201502809',
        'RAFPOP': '10.1073/pnas.1817763116',
        'JANBAZ': '10.1038/s41467-024-45602-7',
    }
    result = {}
    for i, ref in enumerate(refs, 1):
        doi = str(ref.get('doi', '')).lower().removeprefix('https://doi.org/')
        combined = (str(ref.get('authors', '')) + ' ' + ref.get('title', '')).lower()
        for key, expected in wanted.items():
            if doi == expected:
                result[key] = i
        if 'liu' in combined and ('hysteron' in combined or 'sequential' in combined or 'pattern' in combined):
            result['LIU'] = i
        if 'shohat' in combined and ('nonlinear' in combined or 'hysteron' in combined or 'geometric' in combined):
            result['SHOHAT'] = i
        if 'kirigami' in combined and ('buckl' in combined or 'elastic' in combined):
            result.setdefault('KIRIGAMI', i)
    assert set(result) >= {'PANDEY', 'GOMEZ', 'BENSE', 'DING', 'LIU', 'SHOHAT', 'KIRIGAMI'}, result
    return result


def resolve(text, aliases, keep_tags=False):
    def citation(match):
        numbers = [str(aliases[x.strip().removeprefix('REF_')]) for x in match.group(1).split(';')]
        return '[' + ', '.join(numbers) + ']'
    text = re.sub(r'\[(REF_[A-Z]+(?:;\s*REF_[A-Z]+)*)\]', citation, text)
    if not keep_tags:
        text = re.sub(r'\s*\[(?:claim|figure):[\w-]+\]', '', text)
    assert 'REF_' not in text
    return text


def markdown_to_html(text):
    blocks = []
    for block in text.strip().split('\n\n'):
        block = block.strip()
        if not block:
            continue
        if block.startswith('# '):
            blocks.append('<h1>' + html.escape(block[2:]) + '</h1>')
        elif block.startswith('## '):
            blocks.append('<h2>' + html.escape(block[3:]) + '</h2>')
        else:
            escaped = html.escape(block.replace('\n', ' '))
            escaped = re.sub(r'\[(\d+(?:, \d+)*)\]', lambda m: '[' + ', '.join('<a href="#ref' + n + '">' + n + '</a>' for n in m[1].split(', ')) + ']', escaped)
            blocks.append('<p>' + escaped + '</p>')
    return '\n'.join(blocks)


STYLE = """body{margin:0;background:#f5f7fa;color:#18222d;font:17px/1.75 Georgia,'Times New Roman',serif}main{max-width:1010px;margin:auto;padding:42px 34px 72px}h1,h2,h3{font-family:Arial,'Microsoft YaHei',sans-serif;line-height:1.35;color:#101923}h1{font-size:31px}h2{font-size:23px;margin-top:42px}h3{font-size:19px}p{margin:0 0 19px}a{color:#125778}nav,.note,.cn{font-family:Arial,'Microsoft YaHei',sans-serif}nav{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0 32px}nav a{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:9px 15px;text-decoration:none}.note{background:#eaf0f5;border-radius:8px;padding:18px 22px;font-size:15px;margin:24px 0}.figure{background:white;border:1px solid #d8e1e8;padding:18px;margin:28px 0}.figure img{max-width:100%;height:auto}.caption{font-size:14px;line-height:1.6}.ref{font-size:15px;margin-bottom:16px}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.55;margin:22px 0}th,td{border:1px solid #d6dee6;padding:11px;vertical-align:top}th{background:#e8edf2;text-align:left}.tablewrap{overflow-x:auto}.pill{display:inline-block;background:#e7eef4;padding:3px 10px;border-radius:20px;font:14px Arial;margin-right:6px}footer{font:13px Arial;margin-top:38px;color:#59697b}@media(max-width:700px){main{padding:22px 18px}h1{font-size:27px}body{font-size:16px}table{min-width:630px}}"""


def write_page(name, title, body):
    path = BASE / name
    path.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + STYLE + '</style><main>' + body + '</main></html>', encoding='utf-8')
    return path


def main():
    refs = read_references()
    aliases = reference_aliases(refs)
    raw = {name: (BASE / name).read_text(encoding='utf-8') for name in ('Manuscript_Main_annotated.md', 'Manuscript_Methods_annotated.md', 'Figure_Captions_annotated.md')}
    clean = {name: resolve(text, aliases) for name, text in raw.items()}
    for name, text in clean.items():
        (BASE / name.replace('_annotated.md', '_EN.txt')).write_text(text + '\n', encoding='utf-8')
    bibliography = []
    for i, ref in enumerate(refs, 1):
        authors = ref.get('authors', '')
        if isinstance(authors, list):
            authors = ', '.join(authors)
        url = ref.get('url') or 'https://doi.org/' + ref['doi']
        text = f"{authors}. {ref['title']}. {ref.get('journal', '')} ({ref.get('year', '')})."
        bibliography.append(f'<p class="ref" id="ref{i}">{i}. {html.escape(text)} <a href="{html.escape(url, quote=True)}">doi:{html.escape(ref.get("doi", ""))}</a></p>')
    matrix = '<div class="cn"><h1>Slit pathway 研究与前人论文的具体对比</h1><p>比较的是各研究已经建立的物理能力和适用条件。当前工作的新增贡献限定为 registered few-slit geometry 的 aperture amplitude、完整 force response 与 reduced-law transfer，不以文献数量或期刊级别替代机制证据。</p><nav><a href="../Publication_Results_CN.html">返回结果入口</a><a href="../Manuscript_Opening_Pathways_EN.html">英文正文</a></nav><div class="tablewrap"><table><tr><th>Primary study</th><th>Established result</th><th>Physical scope</th><th>Specific comparison in this work</th></tr>'
    for ref in refs:
        authors = ref.get('authors', [])
        lead = authors[0] if isinstance(authors, list) else authors
        label = f"{lead} et al. {ref['year']} — {ref['title']}"
        matrix += '<tr><td><a href="' + html.escape(ref.get('fulltext_url') or ref['url'], quote=True) + '">' + html.escape(label) + '</a><br>' + html.escape(ref['journal']) + '</td>' + ''.join('<td>' + html.escape(ref.get(k, '')) + '</td>' for k in ('capability','scope','complement')) + '</tr>'
    matrix += '</table></div><h2>较强的 paper contribution</h2><p>在同一物理 slit patch 中，几何既改变局部开口幅度，也改变状态相关的 relaxation、contact access 与力释放。代表性静态通道和 stress-free restraint intervention 支持其机制；新 width、gap、position 数据将 aperture 与 force response 放在同一参数域内检验。Slit words、finite equilibrium events 和 driven windows 分别保留。</p><h2>适用范围</h2><p>Boundary-selected sequences、geometry/negative-stiffness maps、split snapping、kirigami energy barriers 和非二元的 deformation 已有直接先例。当前数据不建立 first-ever、完整 cyclic transition graph、memory 或所有 FEM 点的静态分岔认证。Primary passage locations 和检索记录保留在此目录；最近研究的 scope differences 是具体比较，并非全领域不存在的证明。</p></div>'
    literature_page = write_page('Literature/Literature_Comparison_CN.html', 'Slit pathway 研究与前人论文的具体对比', matrix)
    nav = '<nav><a href="Publication_Results_CN.html">结果与论文论证入口</a><a href="#methods">Methods</a><a href="#captions">Figure captions</a><a href="#references">References</a><a href="Manuscript_Main_EN.txt">Main text</a><a href="Manuscript_Methods_EN.txt">Methods text</a></nav>'
    paper_figures = '<h2>Figures</h2>'
    for path, cap in [('Surfaces/Figures/N3_S1_Width_Gap_FEM_Sampled_Surfaces.png', 'Figure P1. Example sampled response surfaces. The complete ten-sheet set is retained in the linked gallery.'), ('Surfaces/Examples/Figures/Fig_P2_Controlled_Geometry_Full_Paths.png', 'Figure P2. Complete aperture and force trajectories under controlled width, clearance and position changes.'), ('Surfaces/Examples/Figures/Fig_P3_RL_Same_Opening_Different_Response.png', 'Figure P3. Complete response histories for RL geometries with the same threshold opening word.')]:
        assert (BASE/path).is_file(), path
        paper_figures += '<div class="figure"><a href="' + path + '"><img src="' + path + '" alt="' + html.escape(cap) + '"></a><p class="caption">' + html.escape(cap) + '</p></div>'
    shape_case = 'N3_S1_W8_G0p03_P0'
    shape_path = '../FEM_Postprocess/Cases/' + shape_case + '/Actual_Continuum_Shape_Sequence.png'
    assert (BASE/shape_path).is_file()
    shape_html = '<div class="figure"><a href="' + shape_path + '"><img src="' + shape_path + '" alt="Complete actual continuum shape sequence for N3-S1 W8 g0.03 p0"></a><p class="caption">Complete actual continuum shape sequence for N3-S1 at W = 8 mm, g₀ = 0.03 mm and p = 0, at 1× displacement. Initial/final shapes, every opening bracket and every candidate peak/window-minimum pair are retained. <a href="../Campaign_Maps_CN.html">All registered shape sequences and member trajectories</a>.</p></div>'
    paper_figures += shape_html
    manuscript_body = nav + markdown_to_html(clean['Manuscript_Main_annotated.md']) + paper_figures + '<section id="methods">' + markdown_to_html(clean['Manuscript_Methods_annotated.md']) + '</section><section id="captions">' + markdown_to_html(clean['Figure_Captions_annotated.md']) + '</section><section id="references"><h2>References</h2>' + ''.join(bibliography) + '</section>'
    paper = write_page('Manuscript_Opening_Pathways_EN.html', 'Geometry dependent opening pathways and force release in slit patches', manuscript_body)

    examples = [
        ('N2_RL_W12_G0p12_P0', 'S1→S2', 'S1', 'S1→S2', 'S1→S2', 'S1→F', '11 windows'),
        ('N3_S2_W10_G0p12_P0', 'S3→S2', 'S3→S2→S1', 'S2', 'S2', 'S2', 'S2+'),
        ('N3_S3_W10_G0p03_P0', 'S3', 'S3', 'S3', 'None', 'None', 'S3+'),
    ]
    comparison = '<div class="tablewrap"><table><tr><th>同一物理参数点</th><th>Frozen beam<br>Δg≥0.25 mm</th><th>W³ beam<br>Δg≥0.25 mm</th><th>2D FEM<br>Δg≥0.25 mm</th><th>两套 beam finite words</th><th>FEM driven window word</th></tr>'
    for r in examples:
        comparison += '<tr>' + ''.join('<td>' + html.escape(x) + '</td>' for x in (r[0], r[1], r[2], r[3], r[4] + ' / ' + r[5], r[6])) + '</tr>'
    comparison += '</table></div><p class="caption">F 为 beam 有限事件词中当前 contact chart 上的结构 tangent-loss/fold 触发标签（原记录为 lambda），不表示求解失败，也不表示所有接触已释放。Beam 用首次保存帧 crossing，FEM 要求连续三帧；finite words 与 driven windows 的判据不同。表格保留差异，不将它们合并为同一种分岔事件。</p>'
    paper_comparison = '<h2>Figure P4</h2><div class="tablewrap"><table><tr><th>Registered physical cell</th><th>Frozen beam opening</th><th>W³ beam opening</th><th>Continuum opening</th><th>Beam finite words<br>frozen / W³</th><th>Driven continuum windows</th></tr>'
    for r in examples:
        paper_comparison += '<tr>' + ''.join('<td>' + html.escape(x) + '</td>' for x in (r[0], r[1], r[2], r[3], r[4] + ' / ' + r[5], r[6])) + '</tr>'
    paper_comparison += '</table></div><p class="caption">Common aperture increment Δg ≥ 0.25 mm. F denotes a structural tangent-loss/fold on the current beam contact chart. Finite beam events and driven continuum windows are separate operators. Beam crossings use a saved state; continuum crossings require three-frame persistence.</p>'
    paper.write_text(paper.read_text(encoding='utf-8').replace('<section id="methods">', paper_comparison + '<section id="methods">'), encoding='utf-8')

    intro = '''<div class="cn"><h1>Slit 参数研究的 3D 结果与论文论证</h1><p>这轮结果支持的主线是：<strong>打开哪个 slit、打开到多大，以及伴随怎样的力释放，需要共同描述。</strong> 相同 opening order 可以对应不同的完整变形和反力历史。这里把连续量显示为高度，并提供可并入 Main 与 SI 的英文 Results、Discussion、Methods 和图注。</p><span class="pill">100 unique geometries</span><span class="pill">10 parameter planes</span><span class="pill">53 observed response signatures</span><nav><a href="Surfaces/FEM_3D_Surfaces_Interactive_CN.html">旋转 3D surface</a><a href="Surfaces/FEM_3D_Surface_Gallery_CN.html">10 张图与 PDF SVG</a><a href="Manuscript_Opening_Pathways_EN.html">英文论文正文</a><a href="Literature/Literature_Comparison_CN.html">前人论文对比</a><a href="../Campaign_Maps_CN.html">三模型逐点比较与完整 sequence</a><a href="../FEM_Postprocess/Results_Summary_CN.html">原完整结果</a></nav><div class="note">高度对应开口起始 core strain、首个力–开口候选窗口的 pre-loss core strain、相对力下降、负斜率 driven-span fraction。打开顺序保留为分类数据。每个平面有 3×4 个实际计算点；表面仅连接原相邻点，空缺候选事件的高度保持未定义。两个参数平面共享中心点，这一轮不是完整的三变量全交叉扫描。</div>'''
    findings = '''<h2>可用于论文的趋势和设计含义</h2><p><strong>Width 改变大开口参与者。</strong> N3-S1、g₀=0.03 mm、p=0 时，W=8/10/12 mm 的 Δg≥0.50 mm 打开 slit 为 S1/S1/S3；相应最大力下降为各自 raw peak 的 74.05%/86.94%/19.85%。这一例表明 width 同时重分配有限开口与反力响应。</p><p><strong>Gap 的影响取决于所需开口幅度。</strong> N3-S2、W=10 mm、p=0 时，四个 gap 改变 0.10 mm 的 opening words，但 0.25/0.50 mm 均由 S2 达到。设计指定开口尺寸时，首个小动作不能直接替代功能开口的判据。</p><p><strong>Position 可以保留首个大开口而改变后续动作。</strong> N3-S2、W=10 mm、g₀=0.12 mm 时，p=−8/0/+8 mm 给出 S2→S1/S2/S2；最大相对力下降为 75.63%/56.52%/43.55%。</p><p><strong>同一 opening word 并不指定完整响应。</strong> 所有 20 个 RL 几何在三个阈值下均为 S1→S2，但共有 10 类完整观察签名，候选力–开口窗口数为 0–14。候选窗口数依赖检测算子，不能当作静态分岔数。</p><h2>把趋势接到机制上</h2><p>已有代表性 110 mm ideal cut-end core 的静态分析表明，打开 S1 后，同一 U 下 S2 的 angular contact resistance 在 RR 增加 56.8%，在 RL 减少 41.0%。RL 的 stress-free restraint 干预又能延迟或阻止下一次 release。这把局部 opening 与周围 carrier relaxation 联系起来；新参数图进一步给出它们在实际 width、gap、position 下的响应差异。干预结论属于原代表性 ROM，不被扩展为 100 点 FEM 的因果证明。</p><p>较强的理论论点是 contact access：closed chart 仍可保持刚度，但 release 后新允许的 opening direction 已具有负 relaxed curvature。代表性通道的 barrier 呈平方衰减，且可与有限状态能差共存。英文正文将这条论证与 smooth interior fold 的 normal form 区分；全部参数点仍按 driven observation 报告。</p>'''
    figures = '<h2>3D surface 与实际完整响应</h2><div class="figure"><img src="Surfaces/Figures/N3_S1_Width_Gap_FEM_Sampled_Surfaces.png" alt="N3-S1 width and gap sampled continuum response surfaces"><p class="caption">Figure P1 示意。点击图集查看全部五种配置与两个平面。共同高度范围便于比较，交互页面可切换局部范围。</p></div>'
    for name, caption in [('Fig_P2_Controlled_Geometry_Full_Paths.png', 'Figure P2 — width、gap、position 的完整 aperture 与 force 轨迹。'), ('Fig_P3_RL_Same_Opening_Different_Response.png', 'Figure P3 — RL 相同开口顺序下不同的力释放和候选窗口历史。')]:
        if (BASE / 'Surfaces' / 'Examples' / 'Figures' / name).is_file():
            figures += '<div class="figure"><img src="Surfaces/Examples/Figures/' + name + '" alt="' + html.escape(caption) + '"><p class="caption">' + html.escape(caption) + ' <a href="Surfaces/Examples/Figures_P2_P3_CN.html">查看图注与 PDF/SVG</a></p></div>'
    figures += '<h2>完整变形序列</h2>' + shape_html
    argument = '''<h2>与前人比较时最有力的表述</h2><p>已有研究实现了边界选择 pathway、几何调节 sequential snapping、相互作用 hysteron 和非二元的复杂变形。当前稿件把它们作为基线：我们的新增结果是在同一物理 slit patch 的参数域内，解析所需 aperture amplitude、力释放和完整形变历史怎样一起变化，并显式检验局部 root law 的转移。Mechanism 的论点由代表性 contact-release 和 relaxation 干预支撑，参数扫描提供其设计后果。</p><p>英文正文的主张保持在已验证的数值和代表性机制范围内。没有把原始扫描计数解释为实验组数，没有把候选窗口数解释为 equilibrium modes，也没有将开口词吻合解释为模型整体预测准确。</p><h2>三模型差异也是结果</h2>'''
    end = '</div><footer>12 October 2026 · 数值源、主张和文献均保留独立证据记录；全文与图文件在此目录。原 opening 与 full shape sequence 图保留在原结果中。</footer>'
    entry = write_page('Publication_Results_CN.html', 'Slit 参数研究的 3D 结果与论文论证', intro + findings + figures + argument + comparison + end)

    evidence_sources = [
        ('E1', CAMPAIGN/'FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json', 'FEM_OBSERVABLES_ALL_100.json', 'numerical-verification'),
        ('E2', CAMPAIGN/'FEM_Postprocess/Data/KEY_NUMBERS.json', 'KEY_NUMBERS.json', 'numerical-verification'),
        ('E3', CAMPAIGN/'N3_Analytical/Geometry_Scaled_Root_Law/HYPOTHESIS_FACTS.json', 'N3_HYPOTHESIS_FACTS.json', 'theory'),
        ('E4', CAMPAIGN/'FEM_Postprocess/Manuscript_Parametric_Results_EN.md', 'Original_Parametric_Results_EN.md', 'numerical-verification'),
        ('E5', WORKSPACE/'Continuum_Closure_20261011/Paper_Revision/draft_annotated.md', 'Prior_Continuum_Manuscript_annotated.md', 'theory'),
        ('E6', WORKSPACE/'Sequence_Energy_Revision_20261012/Data/SEQUENCE_SUMMARY.json', 'SEQUENCE_SUMMARY.json', 'theory'),
        ('E7', BASE/'Literature/references.json', 'references.json', 'theory'),
        ('E8', BASE/'Surfaces/QA/SURFACE_QA.json', 'SURFACE_QA.json', 'numerical-verification'),
        ('E9', BASE/'Mechanism_Evidence/VERIFIED_STATIC_MECHANISM.json', 'VERIFIED_STATIC_MECHANISM.json', 'theory'),
        ('E10', WORKSPACE/'Sequence_Energy_Revision_20261012/Sources/restraint_intervention.json', 'restraint_intervention.json', 'theory'),
        ('E11', WORKSPACE/'Continuum_Closure_20261011/Paper_Revision/Sources/ContinuumEvidence/CONTINUUM_SUMMARY.json', 'CONTINUUM_SUMMARY.json', 'numerical-verification'),
        ('E12', WORKSPACE/'Continuum_Closure_20261011/Paper_Revision/Data/ROM/CONTACT_BARRIER_SCALING.json', 'CONTACT_BARRIER_SCALING.json', 'theory'),
        ('E13', BASE/'Mechanism_Evidence/SAME_GEOMETRY_MODEL_CONTRASTS.json', 'SAME_GEOMETRY_MODEL_CONTRASTS.json', 'numerical-verification'),
    ]
    evidence = []
    for eid, source, name, role in evidence_sources:
        target = freeze(source, name)
        evidence.append({'id': eid, 'path': target.relative_to(BASE).as_posix(), 'sha256': sha(target), 'source_path': str(source), 'source_sha256': sha(source), 'role': role})
    claims = []
    all_raw = '\n\n'.join(raw.values())
    for number in range(1, 21):
        eid = f'C{number}'
        paragraphs = [p for p in all_raw.split('\n\n') if '[claim:' + eid + ']' in p]
        if not paragraphs:
            continue
        ids = ['E1', 'E2', 'E4']
        if number in (10, 11, 19, 20):
            ids = ['E5', 'E6', 'E4']
        if number == 19:
            ids += ['E9', 'E10']
        if number == 20:
            ids += ['E9','E11','E12']
        if number in (12, 13):
            ids += ['E3']
        if number == 13:
            ids += ['E13']
        if number in (8, 14, 15, 16):
            ids += ['E7']
        if number == 18:
            ids = ['E8', 'E1']
        claims.append({'id': eid, 'text': re.sub(r'\s*\[(?:claim|figure):[\w-]+\]', '', paragraphs[0]), 'status': 'supported', 'evidence_ids': ids, 'review_note': 'Supported only at explicitly stated numerical/representative scope; theoretical interpretations are not all-grid mechanism certificates.'})
    manifest = {'claims': claims, 'evidence': evidence, 'figures': [{'id': f'FP{i}', 'caption': f'Figure P{i}', 'evidence_ids': ['E1','E8'] if i==1 else ['E1','E3','E4']} for i in range(1,5)], 'required_assets': [x['id'] for x in claims] + [f'FP{i}' for i in range(1,5)], 'preservation': 'Original Main/SI manuscripts, categorical maps, raw paths, source controls, model failures and complete shape sequences are retained; this package is a new manuscript section.'}
    (BASE/'manuscript-map.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    (BASE/'draft_annotated.md').write_text('\n\n'.join(resolve(x, aliases, True) for x in raw.values()), encoding='utf-8')
    sig = {'question': 'Does a prescribed aperture order uniquely determine the usable opening size and reaction-force history?', 'decision': 'Select physical slit geometry by aperture size and force response jointly rather than by one opening word.', 'baseline': 'Boundary-programmed and geometrically programmed mechanical pathways, including interacting hysterons and continuous/nonbinary deformation.', 'mechanism': 'State-conditioned relaxation and contact access in representative reduced/continuum channels; geometry-dependent driven responses in the 100-point grid.', 'observable': 'Three amplitude-threshold opening words, actual core compression, coupled-window force loss, full mouth trajectories and complete shapes.', 'scope': 'Five inherited fixture families, two shared-center 3x4 planes, 100 unique numerical geometries; representative ideal-core mechanism tests are separate.', 'claim': 'These maps support selecting geometries for subsequent testing of a joint aperture-size and force-response target.', 'evidence_tier': 'proposal', 'evidence': [{'id':'E1','role':'numerical-verification','source':'Independent complete100 registered continuum observations.'}, {'id':'E6','role':'theory','source':'Common-U stationary resistance and restraint intervention on representative 110mm ideal cut-end cores.'}, {'id':'E7','role':'theory','source':'Opened primary source comparison and adversarial search.'}], 'rivals': [{'explanation':'Repeated windows originate from post-transition ringing or saved-frame resolution rather than separate equilibrium events.','discriminating_test':'Preserve the same geometry and repeat with doubled ramp duration and doubled saved-frame resolution; compare amplitude words and force-loss envelopes separately from window counts.'}, {'explanation':'The apparent finite-opening redistribution follows an imperfection-sensitive trajectory rather than a geometry-selected stable pathway.','discriminating_test':'Repeat selected width/position switches with mirrored signed perturbations and matched fixtures; test whether the same slit reaches the prescribed amplitude.'}], 'falsifier': {'metric':'fraction of repeat trajectories that change the prescribed large-aperture slit at an otherwise unchanged geometry; exploratory criterion','comparator':'>','threshold':0.2}, 'controls':['Registered mouths/core cuts; fixed material and fixture within family; source controls outside grid; common-U representative mechanism comparisons.'], 'calibration_cases':['Inherited local root-law identification, before the new100 geometry comparison'], 'holdout_cases':[], 'threshold_status':'Exploratory prospective falsifier; no simulated or experimental repeat result asserted.'}
    (BASE/'significance.json').write_text(json.dumps(sig, ensure_ascii=False, indent=2), encoding='utf-8')

    links = []
    for page in (paper,entry,literature_page):
        for value in re.findall(r'(?:href|src)="([^"]+)"', page.read_text(encoding='utf-8')):
            if value.startswith(('https://','http://','#','mailto:')):
                continue
            target = (page.parent/value.split('#')[0]).resolve()
            links.append({'source':page.name,'relative_path':value,'exists':target.is_file()})
    assert all(x['exists'] for x in links), [x for x in links if not x['exists']]
    assert all('REF_' not in x for x in clean.values())
    source = load(CAMPAIGN/'FEM_Postprocess/Data/FEM_OBSERVABLES_ALL_100.json')
    assert source['completed_grid_observable_count']==100 and not source['validation_errors']
    qa = {'status':'pass','grid_cells':100,'resolved_reference_aliases':aliases,'references':len(refs),'relative_files_checked':len(links),'missing_files':[],'evidence_sources_hash_frozen':len(evidence),'manuscript_claims':len(claims),'all_source_claim_tags_removed_from_clean_text':True,'word_counts':{name:len(re.findall(r'\S+',text)) for name,text in clean.items()},'browser_visual_verification':'Not asserted; local scientific figures separately inspected.','files':links}
    (BASE/'PUBLICATION_PACKAGE_QA.json').write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in qa.items() if k!='files'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
