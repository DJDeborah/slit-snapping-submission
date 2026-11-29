from pathlib import Path
import csv,json,hashlib,html,collections,re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def cases(p):
 d=read(p);return d.get('cases',[]) if isinstance(d,dict) else d
def esc(x):return html.escape(str(x))
def location(p):
 p=Path(p)
 if p.is_absolute():
  try:return p.relative_to(ROOT).as_posix()
  except ValueError:return p.as_uri()
 return p.as_posix()
def link(p,label=None):return '<a href="'+esc(location(p))+'">'+esc(label or Path(p).name)+'</a>'
def model_source_links(c):
 files=[]
 def collect(obj):
  if isinstance(obj,dict):
   for v in obj.values():collect(v)
  elif isinstance(obj,list):
   for v in obj:collect(v)
  elif isinstance(obj,str) and obj.lower().endswith(('.odb','.inp')) and Path(obj).is_file() and obj not in files:files.append(obj)
 collect(c)
 return '<p>可定位 FEM 文件：'+' · '.join(link(f) for f in files)+'</p>' if files else '<p class="note">此记录没有恢复可认证的一一对应 FEM；可用的 architecture 级参考与限制见记录。</p>'
registry=list(csv.DictReader((ROOT/'Sources/COHORT_REGISTRY_50.csv').open(encoding='utf-8-sig')))
allcases=[]
for sub in ['N3','N4','Historical']:allcases+=cases(ROOT/sub/'CASE_RESULTS.json')
byid={x['case_id']:x for x in allcases}
assert len(allcases)==len(byid)==50,'Expected exactly 50 unique reviewed cases'
assert set(byid)=={r['case'] for r in registry},'Registry coverage mismatch'
native={c['case_id']:c for c in read(ROOT/'FEM_N4/N4_NATIVE_SEQUENCE_SUMMARY.json')['cases']}
initial_n4={c['case_id']:c for c in read(ROOT/'N4/INITIAL_GEOMETRY_REGISTRATION.json')}
rawqa=[]
for r in registry:
 c=byid[r['case']]
 c['cohort']=r['cohort'];c['registry_architecture']=r['architecture'];c['registry_boundary']=r['boundary'];c['source_video']=r['raw_video']
 digest=hashlib.sha256(Path(r['raw_video']).read_bytes()).hexdigest()
 rawqa.append(dict(case_id=r['case'],exists=Path(r['raw_video']).is_file(),sha256=digest,registry_hash_match=digest==r['sha256']))
 assert digest==r['sha256'],r['case']+' video hash changed'
 if c['case_id'] in native:c['archive_native_mouth_proxy']=native[c['case_id']]
 if c['case_id'] in initial_n4:c['initial_geometry_registration']=initial_n4[c['case_id']]
 for e in c.get('events',[]):
  e.setdefault('case_id',c['case_id'])
 c['source_video_sha256']=digest
ordered=[byid[r['case']] for r in registry]
manual=cases(ROOT/'Manual_Appendix/CASE_RESULTS.json')
(ROOT/'ALL_50_CASE_RESULTS.json').write_text(json.dumps(ordered,ensure_ascii=False,indent=2),encoding='utf-8')
flat=[]
for c in ordered:
 for e in c.get('events',[]):
  row=dict(case_id=c['case_id'],cohort=c['cohort'],n_slits=c['n_slits'])
  row.update(e)
  flat.append({k:(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v) for k,v in row.items()})
def write_csv(p,rows,keys=None):
 keys=keys or sorted(set(k for r in rows for k in r))
 with p.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
write_csv(ROOT/'ALL_50_EVENTS.csv',flat)
write_csv(ROOT/'ALL_50_SEQUENCE_INDEX.csv',[dict(case_id=c['case_id'],cohort=c['cohort'],n_slits=c['n_slits'],architecture=c['registry_architecture'],boundary=c['registry_boundary'],status=c.get('status'),opening_sequence=c.get('opening_sequence'),snap_sequence=c.get('snap_sequence'),reclosure_sequence=c.get('reclosure_sequence'),source_video=c['source_video'],video_sha256=c['source_video_sha256']) for c in ordered])
qa=dict(formal_cases=50,manual_appendix_cases=7,cohort_counts=dict(collections.Counter(c['cohort'] for c in ordered)),raw_video_checks=rawqa,events=len(flat),all_50_unique=True,all_50_raw_hashes_match=all(x['registry_hash_match'] for x in rawqa),limitations='Coverage is not the count of successful or independently validated predictions.')
(ROOT/'COVERAGE_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')

# Static scientific summary: actual observation beside a separately classified rapid-event sequence.
fig,axs=plt.subplots(6,3,figsize=(14,14.5));bc=['TcBr','CC','TrBc']
for i in range(18):
 c=ordered[8+i];ax=axs.flat[i];ax.axis('off');ax.set_facecolor('#f3f5f8')
 ax.text(.02,.98,f"{c['case_id']} | O{i//3+1} / {bc[i%3]}",va='top',fontsize=10,fontweight='bold',transform=ax.transAxes)
 import textwrap
 ax.text(.02,.76,'Opening:\n'+textwrap.fill(c.get('opening_sequence','unresolved'),48),va='top',fontsize=8.5,transform=ax.transAxes)
 ax.text(.02,.31,'Rapid event:\n'+textwrap.fill(c.get('snap_sequence','unresolved'),48),va='top',fontsize=8.3,transform=ax.transAxes,color='#9a2b36')
 ax.axhline(.04,color='#ccd4dc',lw=.7)
fig.suptitle('N4: observed opening order and separately resolved rapid-event order',fontsize=14)
fig.text(.02,.015,'S1 is physically lowest. Braces retain unresolved within-group order. One movie per condition; historical archive names retained.',fontsize=9)
fig.tight_layout(rect=(0,.04,1,.965));fig.savefig(ROOT/'N4_OBSERVED_SEQUENCES.png',dpi=160);fig.savefig(ROOT/'N4_OBSERVED_SEQUENCES.pdf');plt.close(fig)

def event_table(c):
 def interval(e,lo,hi):
  a=e.get(lo);b=e.get(hi)
  if a is None and b is None:return '—'
  return ('未定' if a is None else f'{a:.3f}')+'–'+('未定' if b is None else f'{b:.3f}')
 rows=[]
 for e in c.get('events',[]):
  sl=e.get('slits',e.get('physical_slits',[]))
  if isinstance(sl,list):sl=','.join(str(s) if str(s).startswith('S') else 'S'+str(s) for s in sl)
  lo=e.get('frame_lo');hi=e.get('frame_hi');f='—' if lo is None else str(lo)+'–'+str(hi)
  t=interval(e,'time_lo_s','time_hi_s')
  u=interval(e,'U_lo_mm','U_hi_mm')
  rows.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in [e.get('event_type',''),sl,f,t,u,e.get('classification',''),e.get('confidence',''),e.get('notes','')])+'</tr>')
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ['事件','slit','帧区间','视频时间 / s','机器 U / mm','判定','可信度','说明'])+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
def evidence(c):
 files=c.get('evidence_files',[])
 if isinstance(files,dict):files=list(files.values())
 images=[];other=[]
 for f in files:
  if isinstance(f,dict):f=f.get('path',f.get('file',''))
  if not f:continue
  if str(f).lower().endswith(('.png','.jpg','.jpeg')):images.append('<figure><a href="'+esc(location(f))+'"><img loading="lazy" src="'+esc(location(f))+'"></a><figcaption>'+esc(Path(f).name)+'</figcaption></figure>')
  else:other.append(link(f))
 return '<div class="evidence">'+''.join(images)+'</div>'+(' · '.join(other))
cards=[]
for c in ordered:
 limitations=c.get('limitations',[])
 if isinstance(limitations,str):limitations=[limitations]
 model={k:v for k,v in c.items() if any(w in k.lower() for w in ['fem','model','native_mouth'])}
 cards.append('<details class="case" id="'+esc(c['case_id'])+'" data-cohort="'+esc(c['cohort'])+'" data-slits="'+str(c['n_slits'])+'"><summary><b>'+esc(c['case_id'])+'</b> · '+esc(c['registry_architecture'])+' / '+esc(c['registry_boundary'])+'<span>'+esc(c.get('opening_sequence','unresolved'))+'</span></summary><div class="casebody"><p><b>开口链：</b>'+esc(c.get('opening_sequence','unresolved'))+'<br><b>快速事件链：</b>'+esc(c.get('snap_sequence','unresolved'))+'<br><b>记录状态：</b>'+esc(c.get('status',''))+'</p><p>'+link(c['source_video'],'原始视频')+' · SHA256 <code>'+c['source_video_sha256']+'</code></p>'+event_table(c)+'<ul>'+''.join('<li>'+esc(x)+'</li>' for x in limitations)+'</ul>'+evidence(c)+model_source_links(c)+('<details class="model"><summary>对应 FEM / 模型来源、序列与限制</summary><pre>'+esc(json.dumps(model,ensure_ascii=False,indent=2))+'</pre></details>' if model else '')+'</div></details>')
index_rows=''.join('<tr><td><a href="#'+esc(c['case_id'])+'" onclick="document.getElementById(\''+esc(c['case_id'])+'\').open=true">'+esc(c['case_id'])+'</a></td><td>'+esc(c['cohort'])+'</td><td>'+str(c['n_slits'])+'</td><td>'+esc(c.get('opening_sequence','unresolved'))+'</td><td>'+esc(c.get('snap_sequence','unresolved'))+'</td></tr>' for c in ordered)
cohorts=''.join('<option>'+esc(x)+'</option>' for x in qa['cohort_counts'])
manualrows=''.join('<tr><td>'+link(c['source_video'],str(i+1)+': '+Path(c['source_video']).stem[:10])+'</td><td>'+esc(c['opening_sequence'])+'</td><td>'+link(ROOT/c['evidence_files'][0],'全程图谱')+'</td></tr>' for i,c in enumerate(manual))
native_rows=''.join('<tr><td>'+esc(c['case_id'])+'</td><td>'+esc(c['job'])+'</td>'+''.join('<td>'+esc(c['sequence_by_threshold'][str(t)])+'</td>' for t in [.05,.1,.25,.5])+'</tr>' for c in native.values())
registration_rows=''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in [c['case_id'],c['archive_orbit'],c['best_initial_fit']['orbit'],c['best_initial_fit']['transform'],round(c['best_initial_fit']['core_mask_iou'],3),round(c['declared_source_best_fit']['core_mask_iou'],3)])+'</tr>' for c in initial_n4.values())
theory='''<p>以下是对这些观测的力学解释和预测流程。它没有把全部 50 条录像重新求解为同一套 analytical 参数，也没有把录像事件命名成已测得的 Hessian 临界点。已完成的三缝分支与四缝原生 FEM 数据单独列在后面。</p>
<p><b>1. 先开的位置来自沿当前平衡分支的几何响应。</b>令 Δ 为施加的端部压缩，q 为各 slit 的相对 lip 旋转和其他内部自由度；gᵢ(q,Δ) 是第 i 个实际法向间隙。continuum 模型可以从 Π = ∫Ω W(F) dΩ + 夹持/弹性连接能开始；beam/hinge analytical 模型则用曲率能、伸长能与实际连接几何约束近似它。R/L 和端部旋转约束通过几何及约束矩阵进入全局耦合。</p>
<div class="equation">平衡：∇q Π − Jgᵀ λ = 0；g ≥ 0，λ ≥ 0，λᵢgᵢ = 0<br>将固定活动集与端部约束消元，得到可行坐标 ξ 与能量 Πred(ξ,Δ)：<br>dξ/dΔ = −Hc⁻¹ ∂²Πred/∂ξ∂Δ，Hc = ∂²Πred/∂ξ²<br>开口响应：dgᵢ/dΔ = (∂gᵢ/∂ξ)·dξ/dΔ + ∂gᵢ/∂Δ</div>
<p>这里的 contact gap 不能替换成“相对初始 kerf 的增量”。有正 kerf 的 slit 初态已经无接触，但未必出现可辨的大开口；视频 0/1 状态只编码观测到的开口发展。首次可辨 aperture 的排序还依赖像素分辨率与阈值，应检查阈值敏感性。仅用初态斜率排序，不能预测经历接触切换后的全程先后。</p>
<p><b>2. 准静态 snapping 的一种机制是当前平衡分支失稳及后续分支转移。</b>有稳定平衡时，开口可以持续增加而不跳变；有限加载速率下还可能存在动态逃逸，不能把全部快速录像事件归因于静态失稳。局部稳定性需要在满足端部约束与接触可行性的临界方向上检查 Lagrangian 的二阶变分。令 H 的各块来自当前约束下的 Lagrangian 切向刚度；对固定活动集，且被消元 Hzz 块稳定、正定时，H_eff = Hqq − Hqz Hzz⁻¹ Hzq 可以用于剩余坐标的稳定性判定。边界条件改变此耦合刚度，所以同一 patch 可以改变首先响应的 slit，也可以把跳变变成平滑弯曲。</p>
<div class="equation">μmin(Δ) = min[v ∈ 接触临界锥，‖v‖ = 1] vᵀ ∇²qq L v<br>μmin → 0 是需要进一步追踪的局部稳定性候选；接触切换与后分支必须一并验证。<br>在光滑位移控制分支上：dP/dΔ = Πred,ΔΔ − Πred,Δξ Hc⁻¹ Πred,ξΔ</div>
<p>因此力曲线峰值或负斜率本身不能替代内部约束稳定性分析。跳到哪个 slit、是否同时带动相邻 slit，还受逃逸方向、另一个稳定盆地、阻尼与实际加载速率影响。已有实验研究也显示加载速率能够改变 snap 的瞬态对称性。<a href="https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.132.267201">PRL 132, 267201 (2024)</a>。</p>
<p><b>3. 全序列必须逐事件重算。</b>初始构型/夹持注册 → 当前接触与平衡分支 → 各 gᵢ 的发展/接触释放 → 可行切向刚度 → 分支转移或动态快速事件 → 新构型与新活动集 → 下一事件。第一 slit 的预测正确，不保证第二 slit 或 snapping 的预测正确。初态 global mode 可提示潜在定位，却不能直接生成全 snapping 顺序；Abaqus 的线性 buckling 分析在基态固定接触状态，大变形/接触变化需要非线性路径。<a href="https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-eigenbuckling.htm">Abaqus 官方说明</a>。</p>'''
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>全部实验：slit opening 与 snapping sequence</title><style>
body{font:16px/1.65 'Segoe UI','Microsoft YaHei',sans-serif;margin:0;color:#162a3b;background:#eef2f5}main{max-width:1200px;margin:auto;padding:38px 28px 70px}h1{font-size:34px;line-height:1.3;margin:10px 0}h2{font-size:25px;margin-top:42px}h3{font-size:20px}.lead{font-size:20px;max-width:950px}.panel,.case{background:white;border:1px solid #d7e0e7;border-radius:10px;padding:20px;margin:16px 0}.case{padding:0}summary{padding:14px 18px;cursor:pointer}summary span{display:block;color:#356276;font-size:14px}.casebody{padding:0 20px 22px}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid #dbe3e8;text-align:left;vertical-align:top;padding:9px}th{background:#e8f0f5;position:sticky;top:0}.scroll{overflow:auto;max-height:700px}a{color:#12638b}img{max-width:100%;height:auto}.evidence{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.evidence figure{margin:0}.evidence figcaption{font-size:12px;color:#617584;overflow-wrap:anywhere}.equation{background:#edf4fa;padding:18px;font:16px/1.8 Consolas,'Microsoft YaHei',monospace;margin:15px 0;overflow:auto}pre{background:#f3f6f8;padding:12px;font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere}code{font-size:11px;overflow-wrap:anywhere}.note{color:#526879;font-size:14px}.metrics{display:flex;flex-wrap:wrap;gap:12px}.metrics div{background:#17394e;color:white;padding:15px 22px;border-radius:9px}.metrics b{font-size:28px;display:block}select,input,button{font:inherit;padding:7px;border:1px solid #bacbd7;border-radius:5px}.controls{display:flex;gap:10px;flex-wrap:wrap;position:sticky;top:0;background:#eef2f5;padding:12px 0;z-index:4}.hidden{display:none}.tag{color:#7c2833;font-weight:600}@media(max-width:700px){main{padding:20px 12px}h1{font-size:27px}.evidence{grid-template-columns:1fr}table{min-width:700px}}
</style><main><p class="note">2026-10-09 · 全部已恢复记录 · 原始视频逐批复查 · 物理编号从下到上 S1…Sn</p><h1>Slit opening 先后与相对 snapping sequence</h1><p class="lead">50 条正式实验全部纳入；开口序列、快速事件序列、回闭与无法排序的情形分别保留。核心发现是：先开的位置可以随边界改变，但“打开”并不自动意味着 snapping。</p><div class="metrics"><div><b>50</b>正式实验记录</div><div><b>26</b>最新 3/4 slit 记录</div><div><b>24</b>历史记录</div><div><b>7</b>额外手动演示，单列</div></div>
<div class="panel"><b>本次最清楚的观测</b><p>最新三缝：1→S1，2→S3，3→S2，4→S3，5→S2；6、8 是 S3 先发展，之后 S1 小幅开启；7 早期 S2/S3 不能排序，后期 S3 明显发展。只在视频 1 确认清楚的力下降伴随快速重分配，不能将其他平滑开启改称 snap。</p><p>最新四缝：视频 5（O2 / CC）在 f262–268 出现 {S1,S2} 快速跳变；视频 11（O4 / CC）在 f283–289 出现 {S3,S4} 快速跳变。花括号表示同一分辨窗口内成组事件，组内先后没有证据。其余候选的具体分类见下表与原始 lip 图谱。</p><p>早期双缝已经包含“上 slit 先开，再下 slit 开”的路径，也有开拍时上 slit 已经预开的记录；这类左截断状态不纳入首次开启时间排序。未恢复构型的历史视频保留原始身份。</p></div>
<p>可下载 '''+link(ROOT/'ALL_50_SEQUENCE_INDEX.csv','50 条序列索引 CSV')+' · '+link(ROOT/'ALL_50_EVENTS.csv','逐事件与帧区间 CSV')+' · '+link(ROOT/'ALL_50_CASE_RESULTS.json','完整 JSON（含 FEM 来源）')+' · '+link(ROOT/'COVERAGE_QA.json','50 条覆盖与原视频哈希核对')+'''。</p>
<h2>三缝全程：主要开启与后续小开口</h2><figure><img src="N3/N3_SEQUENCE_SUMMARY.png"><figcaption class="note">横轴为各自原视频时间，并非统一机器位移；实线起点为规定像素阈值的确认时刻，会迟于真实微小 onset。斜线是宽区间或不确定性，星号是独立识别的快速事件。</figcaption></figure>
<h2>四缝：每个 patch 的三种边界条件</h2><figure><img src="N4_OBSERVED_SEQUENCES.png"><figcaption class="note">图中名称保留历史归档身份，FEM 源注册状态在每个个案中给出。opening 与 rapid event 各有一行，防止只靠 force/head-screen 候选制造 snapping 序列。</figcaption></figure>
<h2>全部 50 条的相对序列索引</h2><p class="note">“→”表示有证据的相对顺序；{…} 或 unresolved 保留组内未知顺序；only 指记录覆盖内没有另一处可辨的发展，不能推断更长加载过程。每条记录是一组条件的一次录像，不是重复统计均值。</p><div class="scroll panel"><table><thead><tr><th>个案</th><th>批次</th><th>slit 数</th><th>开口链</th><th>快速事件链</th></tr></thead><tbody>'''+index_rows+'''</tbody></table></div>
<h2>Analytical view：为什么先开和先 snap 要分开预测</h2><div class="panel">'''+theory+'''</div>
<h2>已有模型支持到哪里</h2><div class="panel"><p><b>三缝：</b>沿用最新初始图像支持的整块 180° 注册与相反端角色源，保留历史命名。旧同名 FEM 比较已作为历史诊断存档。冻结 shared η 的 reduced 分支在 1–6、8 的主要开口位置与观测一致，7 未定；但这属于使用这些观测校准后的模型结果。特别是 3、5、6 的模型跳变性与平滑实验不一致，6 后期主导 slit 也不同，不能声称全序列预测成功。</p><p>归档动态 FEM 的整块重解释、冻结 reduced 分支和已完成的新配置 Explicit 计算在个案中分别列出；新单 slit 设计不增加实验数量。'''+link(WORK/'Experiment_123_Instability_20261008/Parameter_Scan_20261008/Parameter_Scan_Report_CN.html','已有 parameter scan')+'''。</p><p><b>四缝：</b>本次只读重新提取了 18 个完整归档 ODB 的真实 mouth 节点、两侧 lip 旋转和法向间隙，共 2718 帧。下图与阈值表描述原生求解源路径；视频初始几何/安装方向注册尚未可靠完成的行不能作为匹配预测。pair distance 单独增加可能包括切向错动，所以此处还要求法向 gap 增量及正向相对 lip 旋转。3 帧持续性和阈值只是操作定义，既不是实验 onset，也不是失稳证书。</p><p>'''+link(ROOT/'FEM_N4/N4_NATIVE_LIP_HISTORY.csv','原生 ODB mouth/lip 数据')+' · '+link(ROOT/'FEM_N4/N4_NATIVE_NODE_REGISTRATION.json','节点选择与源 INP 哈希')+' · '+link(ROOT/'FEM_N4/N4_NATIVE_APERTURE_EVENTS.csv','阈值事件')+'''。</p></div><img src="FEM_N4/N4_NATIVE_MOUTH_PATHS.png"><div class="scroll panel"><table><thead><tr><th>视频历史编号</th><th>归档源 job</th><th>0.05 mm</th><th>0.1 mm</th><th>0.25 mm</th><th>0.5 mm</th></tr></thead><tbody>'''+native_rows+'''</tbody></table></div><p class="note">单位均为原生 FEM mm；没有换算成实验临界位移。重复出现同一 slit 表示该阈值下跌落后再次越过。完整上升/下降事件见 CSV。</p>
<h2>逐个案原始证据与来源</h2><div class="controls"><select id="cohort"><option value="">全部批次</option>'''+cohorts+'''</select><select id="slits"><option value="">全部 slit 数</option><option>2</option><option>3</option><option>4</option></select><input id="search" placeholder="搜索编号 / sequence"><button id="expand">展开可见个案</button><span id="count"></span></div><div id="cases">'''+''.join(cards)+'''</div>
<h2>正式 50 条之外：7 条手动演示</h2><p>均为手持双缝短片。这里只给出可见开口/回闭的定性顺序，手输入与自发快速 motion 没有分离，snapping 顺序仍未定；不参与 calibrated model 的统计。</p><div class="scroll panel"><table><thead><tr><th>原始视频</th><th>定性链</th><th>证据</th></tr></thead><tbody>'''+manualrows+'''</tbody></table></div><p>'''+link(ROOT/'Manual_Appendix/CASE_RESULTS.json','演示记录的宽帧区间与限制')+'''。</p><p class="note">排除重复拷贝、overlay、原 N4 无效 15（使用 15-2）、仅打印或待打印 CAD。源视频哈希与 registry 保留在覆盖核对中。没有补造未拍到的后续路径。</p>
<script>const cards=[...document.querySelectorAll('.case')];function filter(){const co=document.querySelector('#cohort').value,sl=document.querySelector('#slits').value,q=document.querySelector('#search').value.toLowerCase();let n=0;cards.forEach(c=>{const show=(!co||c.dataset.cohort===co)&&(!sl||c.dataset.slits===sl)&&(!q||c.textContent.toLowerCase().includes(q));c.classList.toggle('hidden',!show);n+=show;});document.querySelector('#count').textContent=n+' / 50 条';}['cohort','slits','search'].forEach(id=>document.getElementById(id).addEventListener('input',filter));document.getElementById('expand').onclick=()=>cards.filter(c=>!c.classList.contains('hidden')).forEach(c=>c.open=true);filter();</script></main></html>'''
registration_panel='<h3>四缝初始图像注册：先检查几何身份，再比较序列</h3><p>只用初始 core mask 与 marker 几何拟合，未使用后续变形选源。最高 IoU 是候选排序，不是对隐蔽夹持侧、安装视角或试样身份的最终认证；native 与整块 180° 候选接近时不能唯一确定安装方向。原历史 O 名保留供定位归档。</p><div class="scroll panel"><table><thead><tr><th>视频</th><th>归档 O</th><th>初态最高 IoU 候选 O</th><th>候选变换</th><th>候选 IoU</th><th>归档源最佳 IoU</th></tr></thead><tbody>'+registration_rows+'</tbody></table></div><p>'+link(ROOT/'N4/INITIAL_GEOMETRY_REGISTRATION.json','全部初态候选与拟合矩阵')+'</p>'
energy=read(ROOT/'FEM_N4/N4_ARCHIVE_ENERGY_AUDIT.json')
energy_rows=''.join('<tr><td>'+esc(e['job'])+'</td><td>'+f"{e['KE_over_absIE_max_after_1pctIE']:.3f}"+'</td><td>'+f"{e['KE_over_absIE_final']:.4f}"+'</td><td>'+f"{e['AE_over_absIE_max_after_1pctIE']:.3g}"+'</td></tr>' for e in energy)
registration_panel+='<h3>四缝原生 Explicit 能量筛查</h3><p>排除 |IE| 低于本次峰值 1% 的早期小分母后，部分求解的 KE/|IE| 峰值仍达到 0.4–1.23，归档 paths 存在明显动态振荡。因此这些跨阈值或反复回落只能描述动态求解路径，不能直接当作准静态 snapping 顺序。末态比例较小也不证明过渡过程准静态。</p><div class="scroll panel"><table><thead><tr><th>原生 job</th><th>峰值 KE/|IE|</th><th>末态 KE/|IE|</th><th>峰值 AE/|IE|</th></tr></thead><tbody>'+energy_rows+'</tbody></table></div><p>'+link(ROOT/'FEM_N4/N4_ARCHIVE_ENERGY_AUDIT.csv','完整能量审查（含漂移与源文件）')+'</p>'
page=page.replace('<img src="FEM_N4/N4_NATIVE_MOUTH_PATHS.png">',registration_panel+'<img src="FEM_N4/N4_NATIVE_MOUTH_PATHS.png">')
page=page.replace('<div class="panel"><b>本次最清楚的观测</b>','<p>正式批次：最新三缝 8；最新四缝 18；8 月非对称双缝 4；6 月 CC 双缝 8；早期三缝 5；早期四缝 7。</p><div class="panel"><b>本次最清楚的观测</b>')
page=page.replace('未恢复构型的历史视频保留原始身份。</p>','未恢复构型的历史视频保留原始身份。8 月双缝 EXP_RR_TrBc 还出现 S1 先开、随后 S2 开而 S1 回闭的重分配；它提示全序列不能只用“更多 slit 依次累计打开”来描述。</p>')
page=page.replace('<h2>Analytical view：','<h2>历史双缝中的开口转移：S1 → S2，伴随 S1 回闭</h2><figure><img src="Historical/EXP_RR_TrBc_event_bracket.png"><figcaption class="note">EXP_RR_TrBc 的原视频顺序解码帧：S1 是下 slit，S2 是上 slit。快速窗口中上 slit 明显张开，下 slit 同时回闭；缺少同步原生 force，这里只确认视频中的快速重分配。</figcaption></figure><h2>Analytical view：')
page=page.replace('<h2>全部 50 条的相对序列索引</h2>','<h2>历史 24 条：预开、回闭与录制截断</h2><figure><img src="Historical/HISTORICAL_SEQUENCE_SUMMARY.png"><figcaption class="note">三条强快速重分配候选保留视频证据；没有同步 force/Δ，就不分配临界载荷。未知构型与预开、截断状态均留在统计中。</figcaption></figure><h2>全部 50 条的相对序列索引</h2>')
page=page.replace('pair distance 单独增加可能包括切向错动，所以此处还要求法向 gap 增量及正向相对 lip 旋转。','pair distance 单独增加可能包括切向错动，所以此处还要求随 lip 平均旋转的 mouth-pair 法向投影增量及正向相对 lip 旋转。该投影仍是近似观测量，不能替代最近接触点的严格 gap；负投影不是穿透证明。')
(ROOT/'All_Experimental_Sequences_CN.html').write_text(page,encoding='utf-8')
print(json.dumps({'formal_cases':len(ordered),'events':len(flat),'cohort_counts':qa['cohort_counts'],'report':'All_Experimental_Sequences_CN.html'},ensure_ascii=False))
