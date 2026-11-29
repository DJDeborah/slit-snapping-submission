from pathlib import Path
import json,html
from content import TITLE,BLOCKS,REFERENCES,CAPTIONS
from equations import mathml
ROOT=Path(__file__).resolve().parent

def word():
 from docx import Document
 from docx.shared import Inches,Pt,RGBColor
 from docx.enum.text import WD_ALIGN_PARAGRAPH
 from docx.oxml import OxmlElement
 from docx.oxml.ns import qn
 from lxml import etree as ET
 from copy import deepcopy
 d=Document();sec=d.sections[0];sec.page_width=Inches(8.5);sec.page_height=Inches(11);sec.top_margin=sec.bottom_margin=Inches(.8);sec.left_margin=sec.right_margin=Inches(.9)
 for name,size in [('Normal',11),('Title',17),('Heading 1',12.5),('Caption',10)]:
  s=d.styles[name];s.font.name='Times New Roman';s.font.size=Pt(size);s.font.color.rgb=RGBColor(0,0,0);s.paragraph_format.space_after=Pt(7);s.paragraph_format.line_spacing=1.08
  fonts=s.element.get_or_add_rPr().find(qn('w:rFonts'))
  if fonts is not None:
   for a in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:fonts.attrib.pop(qn('w:'+a),None)
   for a in ['ascii','hAnsi','cs']:fonts.set(qn('w:'+a),'Times New Roman')
 for el in list(d.styles.element.iter(qn('w:pBdr'))):el.getparent().remove(el)
 d.styles['Caption'].font.italic=False;d.styles['Caption'].font.bold=False
 d.add_paragraph(TITLE,'Title');foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER;field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
 transform=ET.XSLT(ET.parse(r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'));count=0
 for kind,text in BLOCKS:
  if kind=='h':d.add_heading(text,1)
  elif kind=='p':d.add_paragraph(text)
  else:
   count+=1;p=d.add_paragraph();p.paragraph_format.keep_together=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
   tree=transform(ET.fromstring(mathml(text).encode())).getroot();p._p.append(deepcopy(tree));p.add_run(f'    ({count})')
 d.add_heading('References',1)
 for j,(txt,doi,url) in enumerate(REFERENCES,1):
  p=d.add_paragraph(f'[{j}] {txt} {doi}');p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.;p.paragraph_format.keep_together=True
  for run in p.runs:run.font.size=Pt(10)
 for j,(name,cap) in enumerate(CAPTIONS,1):
  d.add_page_break();p=d.add_paragraph();p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(ROOT/'Figures'/f'{name}.png'),width=Inches(6.5));d.add_paragraph(f'Figure {j}. {cap}','Caption')
 out=ROOT/'Manuscript';out.mkdir(exist_ok=True);d.save(out/'Loading_Energy_Theory_Results_EN.docx')
 (ROOT/'manuscript_text.txt').write_text(TITLE+'\n\n'+'\n\n'.join(t if k!='eq' else '[Equation '+t+']' for k,t in BLOCKS)+'\n\n'+'\n'.join(t+' '+doi for t,doi,u in REFERENCES),encoding='utf-8')
 (ROOT/'references.json').write_text(json.dumps([dict(id=j,citation=t,doi=doi,verified_primary_url=url,access_date='2026-10-12') for j,(t,doi,url) in enumerate(REFERENCES,1)],indent=2),encoding='utf-8')
 print('Manuscript created with',count,'native equations')

def chinese():
 def fig(name,cap):return f'<figure><img src="Figures/{name}.png" alt="{html.escape(cap)}"><figcaption>{cap}</figcaption></figure>'
 s='''<h1>随加载演化的势垒与 slit 开启机制</h1>
<p>固定 U 的势垒是一张能量截面。预测下一次开启，要沿当前源态追踪 U 如何改变能量截面、源态稳定性和可达终态；一次开启后，再从新的源态继续。此次正文保留原始节点与直边几何，并新增加载能量图、反力一致性检验和全 slit 的凝聚耦合分析。</p>
<p><a href="Manuscript/Loading_Energy_Theory_Results_EN.docx">英文论文正文 Word</a> · <a href="Manuscript/Loading_Energy_Theory_Results_EN.pdf">PDF</a></p>
<h2>固定 U 的曲线如何预测后续 snap</h2><p>设 E(y;U,p) 为消除端部位移约束后的总储能，y 为自由节点位移，U 为正的压缩量，p 为几何及边界参数。沿任一平衡分支，E,y=0，所以 dE/dU=E,U=F。势垒的加载导数因此为：</p>'''+mathml('barrier_derivative')+'''
<p>F 是与 U 功共轭的正压缩反力。若 F<sub>S</sub>&lt;F<sub>A</sub>，进一步压缩会降低该通道的势垒。这与普通加载中前后两帧的 force drop 不同：本式比较同一 U 下两个平衡态的反力。平衡能量中不再另减 FU，因为当前控制量是位移。</p>
<p>在无热激活、缓慢加载的理想条件下，正势垒允许 A 继续存在；B 能量更低并不使 A 自动跳走。沿 A 继续加载，检查允许扰动下的稳定性。只有确认分支类型和有限终态后，才能把局部失稳连接到 snap。若有敲击、加载振动或惯性，可能提前越垒；具体时刻还取决于扰动路径、强度和阻尼。</p>'''+fig('F2_Reaction_Barrier_Derivation','图 1　用反力差积分重建三 slit 的势垒；右图是 fold 渐近形式检验，叉号是外推零点，不是已求解的临界点。')+'''
<p>新检验：三 slit 中部通道从 U/H=2.91% 到 3.18%，势垒从 826.1 降至 13.69 nJ。反力积分最大误差 1.19 nJ，占势垒变化范围的 0.147%。这验证了当前保守模型的能量—反力一致性；不能把它写成独立实验验证。</p>
<h2>应该画哪一种 colormap</h2><p>主图优先选 <b>q–U 图</b>：横轴加载量 U/H，纵轴开口坐标，颜色为 Φ(q;U)−E(A;U)，叠加 A/S/B 分支。这样直接显示 A 和 S 随加载接近。新图包含 6 个 U、每个 77 个开口坐标，共 462 次条件平衡求解，所有其余自由度松弛；不是拟合一个示意双势阱。</p>'''+fig('F1_Loading_Energy_Map','图 2　实际连续体计算的加载能量图。每列以该 U 的 A 为零，左右图颜色范围不同。彩色格点是离散采样；A/S 尚未在求解范围内合并。')+'''
<p>若要区分“单个 slit 开”与“两个 slit 协同开”，再选固定 U 的 <b>q<sub>i</sub>–q<sub>j</sub> 松弛能量面</b>，在多个代表 U 下并排展示，其余自由度继续松弛。一个能量高度为第三轴的 3D 曲面，仍只是二维函数的绘图方式。对于 4 个 slit，没有必要把四维构形空间强行挤成一张 3D 图；应选竞争坐标，配合状态图、模态参与度和各阶段的实际变形。</p>
<p>已完成的是 q–U 图。双开口坐标的全能量面和全部竞争鞍点搜索尚未完成，不能用一条通道插值伪造这些信息。</p>
<h2>机制来自完整刚度的凝聚</h2><p>q 现在代表所有 slit 的竖向 mouth 位移向量，z 是其余自由度。对 E,z=0 求导得到：</p>'''+mathml('schur')+'''
<p>第二项是身体其余部分松弛带来的刚度修正。E,zz 正定时，这项为半正定，说明允许背景变形会降低同一构形的开口曲率。K<sub>eff</sub> 的非对角项就是局部耦合；不能随意删掉，也不能把每个 slit 当作不相干的双势阱。</p>'''+fig('F3_Relaxed_Coupling','图 3　三 slit 的局部开启与四 slit 的协同逃逸。下排比例是同单位开口坐标中方向分量的平方，不是能量分配比例。')+'''
<p>三 slit 的鞍点中 S2 对角刚度约 −0.00926 N/mm，负方向超过 99.9% 位于 S2。四 slit 首个鞍点的四个对角项均为正，但 S3–S4 耦合约 −0.00759 N/mm，超过两者对角刚度几何平均值，使系统整体出现一个负方向。此方向的 S3/S4/S1 分量平方占比约 52.1%/38.2%/9.6%。这给出了“耦合导致协同开启”的直接局部力学证据。</p>
<p>上述差别来自这两个已注册构形，不能归结为仅仅从 3 slit 变成 4 slit；两者的长宽比和开口组合也不同。五条通道共十五个 A/S/B 构形的凝聚负方向数均与完整刚度一致。</p>
<h2>势垒消失的推导与外推的边界</h2><p>在光滑、单软方向的普通 fold 附近，设 δ=U<sub>c</sub>−U，局部能量可展开为：</p>'''+mathml('fold')+mathml('fold_scaling')+'''
<p>这推导出势垒按 δ<sup>3/2</sup> 消失，局部曲率按 δ<sup>1/2</sup> 消失。当前三 slit 数据的最后 6 点给出外推 U<sub>c</sub>/H=3.1994%，但仍需要直接求解 fold 才能确认临界点。二 slit 数据的同类拟合零点落在最后一个正势垒点之前，因此拒绝将其作为临界预测。接触切换、pitchfork 和多模态失稳不能直接套用该公式。</p>
<h2>参数 influence 应该怎样写</h2><p>原始几何的参数趋势尚未完成，正文先给出可检验的导数，不编造单调结论。固定接触分支上，有：</p>'''+mathml('sensitivity')+mathml('fold_sensitivity')+'''
<table><tr><th>归一化参数</th><th>进入机制的位置</th><th>需要检验的输出</th></tr>
<tr><td>gap gᵢ/W</td><td>接触间隙、接触起点及实际剩余 ligament</td><td>接触起点、势垒随 U 的变化、首开与临界压缩</td></tr>
<tr><td>位置 zᵢ/H</td><td>相邻段长度、整体变形、Keff 非对角项</td><td>负方向参与度、竞争通道、顺序变化</td></tr>
<tr><td>夹持范围 ℓc/H</td><td>允许自由度与端部转动约束</td><td>临界压缩、开口幅度、反力及通道连通性</td></tr>
<tr><td>机器刚度 kmH²/E*</td><td>试样 U 是否能在快跳中变化</td><td>同一几何下稳定性、落点与力降的变化</td></tr>
<tr><td>L/R 开口组合</td><td>离散几何与接触组织</td><td>逐状态比较；不能对开口组合直接求连续导数</td></tr></table>
<p>例如，只有在 precontact 闭合速度 cᵢ 不变的近似下，Ucontact=gᵢ/cᵢ 才说明增大 gap 延迟接触；这不能自动推出它一定延迟 snap。夹持范围改变到另一批节点时，需要离散对照，而不能直接套光滑灵敏度公式。</p>
<p>机器柔度尤其关键。令 D 为横梁行程、U 为试样压缩量，则：</p>'''+mathml('machine')+mathml('machine_schur')+'''
<p>边界允许松弛会再减去一项刚度，所以理想固定 U 的稳定态不一定在有限刚度夹具下稳定。应分别注册 D 与 U，不能把 crosshead 行程自动当成 specimen shortening。</p>
<h2>保留并升级空间 energy map</h2><p>原来 B−A 的图继续保留，同时补 S−A：前者解释转变后哪些区域释放或储能，后者解释到达鞍点需要怎样重新分配能量。两张图都必须在同一 U 下作差。</p>'''+fig('F4_Activation_Release_Map','图 4　S−A 为激活阶段，B−A 为转变后状态；颜色显示材料能量密度差，接触项单独进入总能量。')+'''
<h2>与已有工作的具体比较</h2><p>Ding 与 van Hecke 已使用局部变形、stress–strain 与 transition graph，并利用边界倾角调节路径；Liu 等已从平衡和相容性推导串联 hysteron 的耦合；Paulsen 已实现可调符号的相互作用。我们的区别应写在原始 slit 连续体几何、接触、松弛耦合、完整鞍点认证和 RF2 控制的势垒演化之间的定量联系上，不能仅宣称“有 sequence”“有 coupling”或“边界可编程”。</p>
<p>Panter 等的 shell 研究支持将跃迁能量与空间能量重分布共同展示；Meulblok 等的工作直接展示了接触相关的一步／两步 snapping；Baumgarten 与 Kierfeld 为临界附近 3/2 势垒标度提供力学先例。这些是机制和图形表达的对照，不是当前 slit 模型的数值验证。引用见下。</p>
<h2>已经写完什么以及还需确认什么</h2><p>英文正文已包括能量定义、反力导数推导、局部条件能量、Schur 补耦合、fold 标度、参数灵敏度、夹具柔度及文献比较。可以先完成这部分理论与结果写作。尚不能写成“全序列已经预测并验证”。</p>
<ol><li>先解决网格与接触罚刚度收敛，尤其四 slit 第二次开启；目前加密后仍由 8.8–8.9% 移到 8.0–8.1%。</li><li>在每个实际占据的源态，寻找竞争鞍点并核对接触释放允许的单侧扰动；0/1/0 是当前正则化保守模型的证据。</li><li>选少量代表事件作动态 FEM，检验速度、阻尼、质量缩放、夹具刚度与落点。快速 snap 内的动能不能由静态曲线代替。</li><li>核对材料松弛、摩擦、初始缺陷和面外运动；若实验可重复且慢速数据支持忽略，才在范围内采用当前模型。</li><li>对固定外轮廓生成规则做 gap、位置、bc 的独立扫描；预留配置作预测对照，避免用同一批结果同时调参和宣称验证。</li></ol>
<p>总能量释放不自动等于耗散。固定 U、另有扰动输入 Wpert 时：</p>'''+mathml('balance')+'''
<p>x_slit–RF2 继续用于把局部运动与承载联系起来；输入功则必须使用功共轭的反力与边界位移。</p><h2>References</h2><ol>'''
 for txt,doi,url in REFERENCES:s+=f'<li>{html.escape(txt)} <a href="{url}">原文</a> · <a href="{doi}">DOI</a></li>'
 s+='</ol>'
 css='body{max-width:1120px;margin:40px auto;padding:0 28px;font:18px/1.85 "Microsoft YaHei",sans-serif;color:#25333d}h1{font-size:32px}h2{font-size:24px;margin-top:42px;color:#162732}figure{margin:30px 0}img{width:100%;display:block}figcaption{font-size:15px;line-height:1.6;color:#52616b;margin-top:10px}table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #d9d9d9;padding:10px}th{background:#eff3f5}a{color:#165b88}math{font-size:21px;margin:22px 0}li{margin:10px 0}'
 (ROOT/'Loading_Energy_Theory_CN.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>加载势垒与开启机制</title><style>'+css+'</style><body>'+s+'</body></html>',encoding='utf-8')

if __name__=='__main__':word();chinese()
