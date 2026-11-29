from pathlib import Path
import json,hashlib,zipfile,shutil,re
from docx import Document
R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
S=Path(__file__).parent
event_source=next((R/'data').glob('*_event_thresholds.csv'))
shutil.copy2(event_source,R/'data/event_thresholds.csv')
for n in ['Main_revised','Main_figures_and_captions','SI_revised']:
 shutil.copy2(R/'_tmp'/(n+'.pdf'),R/(n+'.pdf'))
for n in ['redraw_main.py','supplement_plots.py','revise_documents.py','quality_fixes.py','si_readability.py','refresh_enlarged.py','export_revision.ps1','audit_revision.py','package_revision.py','final_build.ps1','deliver_revision.py','final_visual_qa.py','inline_notation.py','finish_si_layout.py']:
 shutil.copy2(S/n,R/'code'/n)
readme='''# 主图与正文修订版 — 2026-11-28

本目录为本次交付版本。基准版本是 2026-11-22 round3，原文件保持原位。先看 Figure_review.html；正文、主图图注册和 SI 各有 Word 与 PDF。

|主图|本次主线与替换范围|图版文件|
|---|---|---|
|1|重画 a–d：输入/反力/观察点 → 三个构形 → 阶段平均力 → OFF–ON–OFF。指尖为 proposed application。|Figure1|
|2|重画 a–h：RL 回程与开口 → 同一事件截面与局部唇 → 几何变量 → 接触与稳定性。完整原分支、角度和 R/L 状态放入 S2 及其续页。|Figure2_a_d；Figure2_e_h|
|3|重排并重画 a–o：端几何实验/模型/FEM → 宽度参数图 → 接触力矩机制 → 相同观察量的 RR/RL FEM 叠图。旧区间力斜率保留在 S8。|Figure3_a_b_e_f；Figure3_c_d_g_h；Figure3_i_k；Figure3_l_o|
|4|重画 a–m：事件力损失与恢复、回程及截面 → FEM 对照及不一致 → 试件 3 的跨零与试件 5 的平均力。原 stationary continuum 能量/点 Q 证据保留在 S9–S12。|Figure4_a_d；Figure4_e_h；Figure4_i_m|
|5|由旧主图 6 改写：真实 slit 位置和朝向 → 首次 opening/snap/return → 剩余接触力矩 → 中间阶段跨度及承载。旧局部系数敏感性保留在 SI，不新增 matching variable。|Figure5_a_f；Figure5_g_k|
|6|由旧主图 5 改写：完整单元的变换 → 16 placements / 6 classes → 六组实测力与对应照片。全目录保留在 S22。|Figure6_a_b；Figure6_c_h|

每个文件名均在 figures/ 中提供 PNG、PDF、SVG。六个主图分成十四个阅读图版，以免通过缩小文字挤进单页。新主图与新 SI 图使用加粗的大字号和加厚曲线；密集的保留 SI 原图以放大续页呈现，其原始文字和曲线未被伪装成新计算。

正文每段修改的理由见 Word 批注；图版逻辑见图注册批注和 Panel_logic_and_change_record.md。data/text_changes.json 保存替换前后文字。SI 新增 S17、公式 S58–S60、表 S10；S16 依据已有 44-design 参数研究重画，S19 使用 RR/RL 四个已有 FEM 宽度的共同 U=20 mm 比较。data/ 保存所用已有结果及来源记录；code/ 保存绘图、文档修改和检查脚本。

必须与图共同阅读的证据范围：

- RL 6.78125/8 的现有 FEM 保留了开口和回程，但两种加载时长均未复现模型的正向 later-force trend。
- FEM 的两个接触释放前取样值与 ROM 的 fold→upper release 比较具有不同事件端点。
- 试件 3 支持材料标记跨初始位置；试件 5 支持三个递减阶段均值，不能合并成同一个器件的验证。
- 五缝位置扫描仍为从 prepared state 出发的模型结果；没有同几何的五缝 FEM 验证。
- 本次重画使用已有结果，没有新增 FEM 求解。模型截面是保存状态的有限宽度梁重构，FEM 截面是保存的原生边界。

Main_revised.pdf 是不显示批注的阅读版；Word 保留修改理由批注。源图、数据、原生公式和完整图注均在本地保留。
'''
(R/'README_版本与替换清单.md').write_text(readme,encoding='utf-8')
notes=R/'Panel_logic_and_change_record.md'
t=notes.read_text(encoding='utf-8')
if '## SI 可读性复核' not in t:t+='\n## SI 可读性复核\n\n密集保留图版改为放大续页；S2 补回原主图的材料点/角度定义和 R1–R4、L1–L4 截面。S19 的 x1、x2、A1、A2 均从已有路径在 U=20 mm 取值，逐面板检验四个宽度、有限数值及共同观察点定义。S17 放在完整参考文献之前。\n'
notes.write_text(t,encoding='utf-8')
if '最终排版检查补充：' not in t:
 with notes.open('a',encoding='utf-8') as f:
  f.write('\n最终排版检查补充：S13 六组记录的组装标签改为完整横排；S22 的每个放大单元补明 lower/upper placement，保留测量与变换记录之别。S21 每张放大页补齐横坐标单位。新正文及图注的数学上下标恢复为原生 Word 数学对象；移除 S21、S22 重复的单独标题页。\n')
docaudit=json.loads((R/'_tmp/document_audit.json').read_text(encoding='utf-8'))
si_text='\n'.join(p['text'] for p in docaudit['SI_revised']['page_index'])
assert 'Figure S22 Full sixteen placement catalogue' not in si_text
assert 'Figure S21 — five experimental specimens' in si_text
for name,v in docaudit.items():
 assert not v['broken_reference_text'] and not v['equation_duplicates'],name
assert docaudit['Main_revised']['equation_numbers']==[f'({i})' for i in range(1,11)]
assert all(f'(S{i})' in docaudit['SI_revised']['equation_numbers'] for i in range(1,61))
assert docaudit['Main_revised']['comments']>=20 and docaudit['Main_figures_and_captions']['comments']==14
source=json.loads((R/'data/source_manifest.json').read_text(encoding='utf-8'))
for s in source:
 p=R/s['local'];assert p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==s['sha256'],p
verification={'documents':{n:{k:v[k] for k in ['pages','comments','broken_reference_text','equation_duplicates','near_empty_pages']} for n,v in docaudit.items()},'local_source_hashes_checked':len(source),'main_figure_sheets':14,'new_SI_sheets':7,'scope':'Saved-state kinematics, source traceability, cross-references and rendered layout; no new scientific validation implied.'}
(R/'Verification_summary.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
names=['Main_revised.docx','SI_revised.docx','Main_figures_and_captions.docx','Main_revised.pdf','SI_revised.pdf','Main_figures_and_captions.pdf','Figure_review.html','Panel_logic_and_change_record.md','README_版本与替换清单.md','Verification_summary.json','manuscript-map.json','writing-audit.json']
active_enlarged={f.replace('\\','/') for entry in json.loads((R/'data/SI_readability_changes.json').read_text(encoding='utf-8')) for f in entry['files']}
active_enlarged.update({'figures/SI_enlarged/S2_point_rotation_states.png','figures/SI_enlarged/S2_reference_corrected.png'})
with zipfile.ZipFile(R/'Ju_revision_complete.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for name in names:z.write(R/name,name)
 for folder in ['code','data','figures']:
  for p in (R/folder).rglob('*'):
   relative=p.relative_to(R).as_posix()
   if p.is_file() and (not relative.startswith('figures/SI_enlarged/') or relative in active_enlarged):z.write(p,relative)
with zipfile.ZipFile(R/'Ju_revision_complete.zip') as z:
 assert z.testzip() is None
 for stem in ['Main_revised','Main_figures_and_captions','SI_revised']:
  for ext in ['docx','pdf']:
   name=stem+'.'+ext;assert hashlib.sha256(z.read(name)).digest()==hashlib.sha256((R/name).read_bytes()).digest()
 assert 'figures/SI_enlarged/plate_51_3.png' not in z.namelist()
print(json.dumps(verification,ensure_ascii=False,indent=2));print('ZIP integrity checked; bytes', (R/'Ju_revision_complete.zip').stat().st_size)
