from pathlib import Path
from copy import deepcopy
import re,json
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
ROOT=Path(__file__).resolve().parents[1]
main=Document(ROOT/'Manuscripts/State_Based_Main_20261021.docx')
si=Document(ROOT/'Manuscripts/State_Based_Supporting_Information_20261021.docx')
d=Document();sec=d.sections[0];sec.page_width=Mm(210);sec.page_height=Mm(297)
sec.top_margin=sec.bottom_margin=Mm(18);sec.left_margin=sec.right_margin=Mm(19)
for s in ['Normal','Title','Heading 1','Heading 2','Caption']:
 st=d.styles[s];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')
 for b in st.element.xpath('.//w:pBdr'):b.getparent().remove(b)
d.styles['Normal'].font.size=Pt(10.5);d.styles['Normal'].paragraph_format.space_after=Pt(6);d.styles['Normal'].paragraph_format.line_spacing=1.12
for s,size in [('Title',17),('Heading 1',13),('Heading 2',11)]:
 d.styles[s].font.size=Pt(size);d.styles[s].font.bold=True
 d.styles[s].paragraph_format.space_before=Pt(8);d.styles[s].paragraph_format.space_after=Pt(5)
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
def p(t,style=None):return d.add_paragraph(t,style)
def h(t):return p(t,'Heading 1')
def page():d.add_page_break()
def link(label,url):
 pp=p('');r=pp.add_run(label+' — ');r.bold=True
 hl=OxmlElement('w:hyperlink');hl.set(qn('r:id'),pp.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
 rr=OxmlElement('w:r');rt=OxmlElement('w:t');rt.text=url;rr.append(rt);hl.append(rr);pp._p.append(hl)

p('六节正文与六图重组说明','Title')
p('Interacting Slit Instabilities and Sequential Snapping\n2026-10-21 | Main / Supporting Information / 修改与提交清单')
h('主线：从相互作用到可执行的力与运动序列')
p('核心问题是：连续载体与变化接触如何选择下一次失稳，以及连接的状态给指定材料点带来什么方向的运动、给驱动器带来什么反力变化。几何—相容能量—接触阻力—可行稳定性—有限状态差构成理论链；端部、间距和装配是检验这条链的控制变量。')
p('正文 Results and Discussion 严格为六节，每节一张主图，共六张。Abstract、Introduction、Conclusion、Methods 与声明保留期刊前后文，不另设结果节、不另加图。六节按论证承担不同篇幅，完整推导与失败对照进入 SI；压缩重复叙述，不删除证据。')
rows=[
('2.1 / Fig. 1','相容力学与狭缝相互作用','实际几何与端口 → 原模型混合项 → RR/RL 分支及开度；推导阻力、松弛刚度与接触可行稳定性。'),
('2.2 / Fig. 2','端部控制开口参与','同一试样列中的照片、头部轨迹及 AN/FEM 开度；下方端宽参数点图区分可达事件。'),
('2.3 / Fig. 3','势垒、力变与输出运动','三组实际 A–S–B 状态对应三条能量路径；用能量导数区分逃逸阻力、能量释放与反力跳变。'),
('2.4 / Fig. 4','多缝装配与完整对称性','完整单元变换 → 16 构形的六个轨道 → 同批反力 → 六个原生末态；定量迁移和接口条件保留在论证中。'),
('2.5 / Fig. 5','间距选择运动路径','固定 slit word、固定外边界：同间距集合的不同排列改变输出方向；相近最终开度也可对应不同路径。'),
('2.6 / Fig. 6','连续力降与运动反向','110-mm 核心的逐样本下降及同材料点双向反转；无颗粒 C4 的较低后续力级作为独立扩展；最后给出未加载开关窗口。')]
t=d.add_table(rows=1,cols=3);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
for c,w in zip(t.columns,[26,42,104]):c.width=Mm(w)
for c,text in zip(t.rows[0].cells,['节 / 主图','论证任务','状态—分析—证据']):c.text=text
for row in rows:
 for c,text in zip(t.add_row().cells,row):c.text=text
for ri,row in enumerate(t.rows):
 for ci,c in enumerate(row.cells):
  c.width=Mm([26,42,104][ci])
  c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  tcPr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
  for side in ['top','left','bottom','right']:
   x=OxmlElement('w:'+side);x.set(qn('w:val'),'single');x.set(qn('w:sz'),'4');x.set(qn('w:color'),'D9D9D9');b.append(x)
  tcPr.append(b)
  mar=OxmlElement('w:tcMar')
  for side in ['top','left','bottom','right']:
   x=OxmlElement('w:'+side);x.set(qn('w:w'),'85');x.set(qn('w:type'),'dxa');mar.append(x)
  tcPr.append(mar)
  if ri==0:
   sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E9EDF0');tcPr.append(sh)
  for pp in c.paragraphs:
   pp.paragraph_format.space_after=Pt(2);pp.paragraph_format.line_spacing=1.05
   for r in pp.runs:r.font.size=Pt(9.5);r.bold=ri==0
 trPr=row._tr.get_or_add_trPr();ns=OxmlElement('w:cantSplit');trPr.append(ns)
p('图的约束：无柱状图；普通图内文字 10 pt、面板字母 12 pt；实际材料域或原生状态与其曲线使用同一观察量。三维 C4 外表面投影明确称 projection，材料截面与局部放大留在 SI。')

page();h('Abstract 与 significance')
p('Abstract（正文一致，156 words）','Heading 2');p(main.paragraphs[5].text)
p('Significance statement','Heading 2')
p('Sequential mechanisms must specify more than the next contact state: the same transition must also deliver the required force change and motion at a chosen output. This study connects those requirements through compatible deformation and contact-admissible stability. Fixed-coefficient controls show how carrier relaxation changes opening resistance, while stationary channels separate escape barriers from released energy. Registered continuum states combine successive reaction losses with opposite increments of the same material point. Symmetry, spacing and interface controls then identify which mechanical properties can be transferred between designs and which depend on the surrounding constraints. The contribution is a joint specification of contact sequence, force history and signed output, with explicit limits on calibration, dynamic landing and loaded operation.')
p('最强的三个贡献及证据边界','Heading 2')
p('1. 相互作用来自可核查的相容力学。Main Eq. (2) 保留实际 alignment energy，混合导数是对 ϑᵢ 与 Δφᵢ 求导得到的 −kαᵢσᵢ/2。完整相互作用还包括载体与端部松弛，以及非线性约束曲率。直载体限制丢失 RR 交换、提前 RL 释放，支持本模型中的机制识别；不能写成所有连续下降都仅由一个单项产生。')
p('2. 力降与运动反向必须联合指定。110-mm 连续体的首跳后 243 个已保存反力增量均为负；同一材料点在两次事件的轴向和横向增量都反向。120-mm 端部模型有重新增载区间，不能把它当作前者的定量复现。C4 证明较低后续力级，并不证明每一步都下降。')
p('3. 可迁移性有可计算条件。完整变换得到对称轨道；自由接口可能保留 snap 却丢失局部反向；相同开口词或相近末态不能确定输出路径。应用表述限于单输入顺序运动与开关目标。承载输出、循环耗能、重复性和机械非互易性仍需对应实验。')

page();h('推导恢复与 Main / SI 分工')
p('恢复 September 版本清楚的推导次序，而不恢复已过时的坐标假设。两缝最终模型是积分 director 运动学，29 个未知量在端点闭合之前登记；N3/O3 的有限弦节点模型单独说明运动学、拟合和端部条件。二者共享装配、变分与接触检验原则，不共享一套数值系数或相同离散运动学。')
p('Main 保留 16 条编号公式：观察量 → alignment/完整能量 → 接触约束 → 松弛相互作用与阻力演化 → 可行稳定性 → 能量/反力关系 → 对称变换 → 输出传递 → 开关窗口。SI 保留 67 条编号公式及 69 个原生 Word 公式对象，原 SI 的公式对象均保留。')
si_topics=[
('S1','几何、观察量、材料与样本登记；完整 notation。'),
('S2','有限位形、积分载体能量、装配、一次与二次变分、接触、松弛、轴向刚度与输出映射。'),
('S3','延拓、释放、鞍点/候选态、势垒律、集体模态及网格验证。'),
('S4','完整参数域、事件判据、载体/端部控制与实用开度。'),
('S5','校准分配、单位、两/三/四缝实验与全样本误差。'),
('S6','共享接口、重放控制、未加载开关，以及补回的 N3/O3 有限弦模型。'),
('S7','完整单元计数、能量与稳定性的对称变换、独立数值批次。'),
('S8','五缝方向和有序间距、全场、传递算子、动态区间及未完成控制。'),
('S9','连续体反向、无颗粒 C4、两轨结构、完整原始反力与端部模型重新增载。'),
('S10','四组视频、观察量定义、样本覆盖和可复现性。')]
for a,b in si_topics:p(a+'  '+b)
p('未被主图选中的完整证据','Heading 2')
p('原 Main 能量演化图、完整参数图、分支/局部状态图和装配图分别保留为 SI S6、S9、S34、S35。最终 SI 共 35 张图；不是用一张简图替换整组证据。旧 SI 的 400 个内容块、31 张原图、66 个原生公式与三张表均保留，再加入转入内容及核查后的多缝结果。')
p('新增多缝段明确写出最终校准的七个共享 x/y 坐标参数。四个训练案例位移误差改善，但四个换端案例的位移误差和全部八例反力误差增大；O3 的 0.0320652 N·mm 是固定输入的端点能量下降，不是势垒。源文件、哈希及旧新编号映射保存在本版 Analysis。')

page();h('图逻辑、格式与提交前仍需补齐的事项')
p('本版采用的图逻辑','Heading 2')
p('每张图回答一个完整问题：同一个几何或状态对象贯穿照片/材料域、轨迹与判据；通过控制变量比较机制，通过状态差解释输出。多面板用共同坐标、观察点和颜色连接证据，不以案例数量或拼图密度代替论证。参考下列原始论文的“状态—响应—控制”组织方式，未复制其素材。')
link('顺序胞元：几何与状态、力/位移及控制参数','https://www.nature.com/articles/s41586-024-08037-0/figures/2')
link('可编程记忆：器件状态与可读取响应','https://www.nature.com/articles/s41586-020-03123-5/figures/3')
link('非线性结构设计：目标、实际响应与机制比较','https://www.nature.com/articles/s41563-024-02008-6/figures/4')
p('Advanced Science 格式','Heading 2')
p('按 Wiley Advanced 系列现行作者指南核对：初投可 Free Format；摘要不超过 200 词、无引文、现在时与非人称；关键词 3–7 个；参考文献按首次引用次序。当前摘要 156 词、5 个关键词、6 张主图。保留 Introduction、Conclusion、Methods、Statistical Analysis、数据与利益冲突声明。期刊要求与本次“六节/六图”的作者组织要求分别登记。')
p('ToC 需 50–60 词第三人称文字及 55 × 50 mm 或 110 × 20 mm 图。此前独立 ToC 文件仍可复用，但正式提交时须与本版题目、摘要及图的主张一致。当前主图另存 PNG/PDF/SVG；公式保持可编辑 Word 数学对象。')
link('Wiley Advanced 系列 Author Guidelines（2026-10-21 核查）','https://advanced.onlinelibrary.wiley.com/hub/author-guidelines')
p('仍需作者资料或尚未完成的实验','Heading 2')
p('作者需补齐基金/致谢、利益冲突与最终署名信息，确认可供审稿人访问的版本化数据归档。打印试样的实际尺寸、夹持覆盖和尺度需与对应 FEM 一一登记；历史四缝单侧肩约束的叠图不能作为完整对称性实验验证。')
p('TPU beam + PLA plate/clamper、新五缝和带载开关的准备工作，不计为已完成验证。若实验尚未完成，本版可保留其 numerical / prospective 定位，不添加成功实验陈述。力与视频未同步的两缝实验，只支撑参与和运动比较。')
p('最后的投稿动作是作者事实确认和归档开放；本次未新增求解，也未代替作者完成投稿。所有 Main/SI 图号、公式号及文献编号已同步；最终文档另有逐页渲染与结构审计记录。')

for pp in d.paragraphs:pp.paragraph_format.widow_control=True
out=ROOT/'Manuscripts/Six_Section_Outline_and_Revision_Map_20261021.docx';d.save(out)
print(out)
