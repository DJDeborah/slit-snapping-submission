from pathlib import Path
import json, hashlib, shutil, re, html
from datetime import date
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

R=Path(__file__).resolve().parents[1]
OLD=R.parent/'五样件对称性与破缺'
MAIN=R.parent/'日常小问题/2026-10-23_写作优先/01_写作工作稿/Main_20261023_人工修改.docx'
for s in ['Data','Figures','QA','_tmp']:(R/s).mkdir(exist_ok=True)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def frozen(src,rel):
    dst=R/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);return dst
def mt(t):return '<mtext>'+html.escape(t)+'</mtext>'
def sub(t,s):return '<msub>'+mt(t)+mt(s)+'</msub>'
def sup(t,s):return '<msup>'+mt(t)+mt(s)+'</msup>'
def tr(t):return '<msup>'+t+mt('T')+'</msup>'
def inv(t):return '<msup>'+t+mt('−1')+'</msup>'
def frac(a,b):return '<mfrac><mrow>'+a+'</mrow><mrow>'+b+'</mrow></mfrac>'
XSL=etree.XSLT(etree.parse('C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL'))

def build():
    d=Document()
    sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.7);sec.left_margin=Cm(1.8);sec.right_margin=Cm(1.8)
    for n in ['Normal','Body Text','Caption','Title','Subtitle','Heading 1','Heading 2']:
        s=d.styles[n];s.font.name='Times New Roman';s.font.color.rgb=RGBColor(0,0,0)
        s.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'宋体')
        lang=OxmlElement('w:lang');lang.set(qn('w:val'),'en-US');lang.set(qn('w:eastAsia'),'zh-CN');s.element.get_or_add_rPr().append(lang)
    d.styles['Normal'].font.size=Pt(10.5);d.styles['Normal'].paragraph_format.line_spacing=1.17
    d.styles['Normal'].paragraph_format.space_after=Pt(6)
    for n,size in [('Title',17),('Heading 1',13),('Heading 2',11.5),('Caption',9)]:
        d.styles[n].font.size=Pt(size)
    d.styles['Title'].font.bold=True
    d.styles['Subtitle'].font.size=Pt(11);d.styles['Subtitle'].font.italic=False
    d.styles['Caption'].font.bold=False;d.styles['Caption'].font.italic=False
    for n in ['Heading 1','Heading 2']:
        d.styles[n].paragraph_format.space_before=Pt(9);d.styles[n].paragraph_format.space_after=Pt(6)
    d.styles['Caption'].paragraph_format.line_spacing=1.08
    for s in ['Normal','Title','Heading 1','Heading 2','Caption']:
        ppr=d.styles[s].element.find(qn('w:pPr'))
        if ppr is not None:
            for z in list(ppr):
                if z.tag==qn('w:pBdr'):ppr.remove(z)
    trace=[];claims=[];figures=[];pending_page=[False]
    def p(t,style=None):
        pp=d.add_paragraph(t,style)
        if pending_page[0]:pp.paragraph_format.page_break_before=True;pending_page[0]=False
        trace.append(t);return pp
    def h(t):p(t,'Heading 1')
    def h2(t):p(t,'Heading 2')
    def page():pending_page[0]=True
    def eq(body,num):
        pp=d.add_paragraph();pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        mm=etree.fromstring(('<math xmlns="http://www.w3.org/1998/Math/MathML"><mrow>'+body+'<mspace width="2em"/>'+mt('('+str(num)+')')+'</mrow></math>').encode())
        pp._p.append(XSL(mm).getroot());pp.paragraph_format.space_after=Pt(8)
        trace.append('Equation '+str(num)+': '+''.join(mm.itertext()))
    def table(head,rows,widths=None):
        t=d.add_table(rows=1,cols=len(head));t.autofit=False
        if widths:
            for c,w in zip(t.columns,widths):c.width=Cm(w)
        for c,s in zip(t.rows[0].cells,head):c.text=s
        for row in rows:
            for c,s in zip(t.add_row().cells,row):c.text=str(s)
        for i,row in enumerate(t.rows):
            if widths:
                for cell,w in zip(row.cells,widths):cell.width=Cm(w)
            pr=row._tr.get_or_add_trPr();no=OxmlElement('w:cantSplit');pr.append(no)
            if i==0:pr.append(OxmlElement('w:tblHeader'))
            for cell in row.cells:
                tcpr=cell._tc.get_or_add_tcPr();m=OxmlElement('w:tcMar')
                for key,v in [('top',80),('bottom',80),('left',90),('right',90)]:
                    e=OxmlElement('w:'+key);e.set(qn('w:w'),str(v));e.set(qn('w:type'),'dxa');m.append(e)
                tcpr.append(m)
                for pp in cell.paragraphs:
                    pp.paragraph_format.space_after=Pt(2);pp.paragraph_format.line_spacing=1.05
                    for rr in pp.runs:rr.font.size=Pt(9);rr.bold=i==0
                if i==0:
                    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EEF2F4');tcpr.append(sh)
        trace.extend([' | '.join(map(str,head))]+[' | '.join(map(str,r)) for r in rows])
        d.add_paragraph().paragraph_format.space_after=Pt(1)
    def fig(src,caption,ident,width=17):
        src=Path(src);assert src.is_file(),src
        pp=d.add_paragraph();pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        sh=pp.add_run().add_picture(str(src),width=Cm(width));sh._inline.docPr.set('descr',caption)
        pp.paragraph_format.space_after=Pt(3);pp.paragraph_format.keep_with_next=True
        p(caption,'Caption');figures.append((ident,str(src),caption));trace.append('[figure:'+ident+']')
    def claim(ident,t,status,evidence):
        p(t);trace.append('[claim:'+ident+']');claims.append(dict(id=ident,text=t,status=status,evidence_ids=evidence))

    p('多缝结构对称破缺机制与实验边界对照','Title')
    p('五个 60% 打印样件的开口参与 有符号输出与实验模型失配', 'Subtitle')
    p('2026 年 10 月 24 日')
    claim('C1','现有证据最明确地表明：显式位置破缺改变首次快速开口中参与的 slit 及同一材料点的横向输出。对称母构型与 staggered 构型的首次变化起点几乎重合，尚不能由这组记录推导临界点明显提前、事件总数改变或任意顺序可编程。','supported',['E1','E3'])
    p('实验比较则要求把核心位置设计与边界传递分开。四个名义对称样件中，4069 出现显著不对称开口，而现有理想全端面约束模型的已算路径没有覆盖这个幅度。本报告从完整能量、对应对称母构型和独立测得的夹具运动解释这两类问题，并给出新增边界计算的实际结果。')
    h('1 对应对称构型与需要控制的变量')
    p('坐标 y 沿初始轴线向上，x 向右。My 为上下反射 (x,y)→(x,60−y)，不等同于左右反射。下表采用标准 RLRLR 方向和实际打印毫米；4070 的实验倒装映射另行登记。相邻 slit 轴向间距记为 ℓ，同一 slit 两唇的欧氏口距记为 g。核心约 60×7.5 mm，面外深度 12 mm。')
    table(['样件','标准方向 ℓ mm','对称角色'],[
      ['4071 s6','3.6  14.4  14.4  3.6','保留 My'],['4069 s10','6  12  12  6','保留 My'],['4068 span12','7.2  10.8  10.8  7.2','保留 My'],['uniform15 FEM','9  9  9  9','4070 的对应对称母构型'],['4070 staggered6','3.6  14.4  3.6  14.4','显式破坏 My'],['4072 s24','14.4  3.6  3.6  14.4','保留 My']],[3.2,7.7,6.5])
    p('固定 S1、S3、S5 后，可写 y=[12,12+a+δ,30,48−a+δ,48] mm。My 将 δ 变号而保持 a。四个对称打印件均有 δ=0，改变 a 属于保持对称的跨度调节；4070 为 a=9、δ=−5.4 mm。其严格对称投影是 uniform15，而不是任意另一个回文间距。')
    p('用于机制隔离的首选是 uniform15→4070：S2 与 S4 同向偏移 5.4 mm，a 不变。用于已打印实物的首选是 4071—4070—4072：间距多重集合相同，只改变排列；任一端点到 4070 只移动一条 slit。四件共享对称子群，不意味着处于同一完整几何变换轨道。')
    page()
    h('2 已有五件如何形成对称与破缺对照')
    fig(OLD/'Figures/01_Existing_Geometries_and_Symmetry_Design_Plane.png','图 1 现有打印件和等间距 FEM 母构型的共同设计平面。a 改变对称跨度分配，δ 是反射下变号的位置偏置。标准方向编号从下到上；4070 实际倒装后 S2 与 S4 交换。','F1')
    p('现有三件组可表达为 A 加镜像 A、A 加镜像 B、B 加镜像 B。这是一种几何配对，A 与 B 的内部间距不同，不能写成两个完全不变的双缝模块刚性平移。若要检验严格的模块平移，应固定每对内部间距，再分别规定两对的位移。')
    p('中央加第五条 slit 也不必破坏 My。外围四缝 RL|LR 是镜像配对，中央加入 R 得到现有 RLRLR，仍保留 My。口距空间由 2 个偶分量和 2 个奇分量扩展为 3 偶加 2 奇；中央新增开口属于偶分量。相同 RL 单元重复的 RL|RL 则属于另一种 C2 母构型。')
    page()
    h('3 对称破缺为什么会改变开口参与')
    p('从完整平面应力超弹性能出发，q 是自由节点坐标，b 是规定端部位姿。材料能保留载体、切口附近和端部全部贡献；平面应力厚度伸长在积分点松弛。不可穿透约束记作 hα≥0，与口距 gᵢ 不是同一变量。对规定端位姿的平衡分支，反力由驻态能量对 b 的导数取得，无需再减去独立的 −PU；动力学另含惯性。')
    eq(mt('Π(q;b,δ) = ∫Ω₀ Wps(F(q);δ) dV,     c(q;b)=0,     hα(q)≥0'),1)
    p('引入双边约束乘子 λ、接触压力 pα 后，L=Π+λᵀc−pᵀh，且 pα≥0、pαhα=0。以下对称结论要求几何、材料、端部约束和当前接触状态一起变换。在完全对称的静态边值问题中，反射置换 P 交换 S1/S5、S2/S4，固定 S3；定义偶口距 g₊=(g+Pg)/2、奇口距 g₋=(g−Pg)/2。')
    eq(mt('Φ(g₊,g₋;δ,b) = Φ(g₊,−g₋;−δ,My b)'),2)
    p('Φ 是先满足兼容与端约束、再对内部载体坐标 z 条件松弛的能量。H 表示同一光滑可行分支上、已处理约束的 Lagrangian Hessian。只有被消去可行内部坐标上的 Hzz 正定且当前接触分支允许这一步，才可把它视为局部松弛能。刚度必须保留松弛交叉项：')
    eq(sub('K','rel')+mt(' = ')+sub('H','gg')+mt(' − ')+sub('H','gz')+inv(sub('H','zz'))+sub('H','zg'),3)
    p('在 My 对称参考态、δ=0 且对称边界下，奇偶刚度的交叉块必须为零。偶开口和奇开口可具有各自非零且不同的刚度。改变 a 会改变两个块的系数，因此保持对称同样可以改变构型和事件；对称性只限制耦合形式。')
    p('这里的解耦是对称参考态的线性切线结论。即使 δ=0，完整能量仍可含 g₊g₋² 等非线性项；沿偶分支加载时，奇向曲率可以变化。因此不能由初始零交叉块推断两类变形在有限运动中完全独立。')
    eq(mt('K(0) = diag(K₊₊,K₋₋),     K₊₋(δ)=δC+O(δ³)'),4)
    p('式 4 的奇次展开限于同一对称参考点的协变光滑延拓，活动接触集保持不变。若参考态本身已有非零奇分量，即使几何 δ=0，也不能直接套用该点交叉块为零的结论。')
    p('离开对称子空间后，原先禁止的奇向偏置力和奇偶混合项变为允许。在光滑局部参考、以 η₊/η₋ 表示小开口增量时，与破缺有关的最低阶项可写成下式。这是完整能量的局部展开，有限变形和接触仍须求解。')
    eq(mt('Φ = Φ₀ + r₊ᵀη₊ + ½η₊ᵀK₊₊η₊ + ½η₋ᵀK₋₋η₋ + δf₋ᵀη₋ + δη₊ᵀCη₋ + …'),5)
    p('δf₋ 改变成对开口的阻力差，δC 则让原本偶的开口带动奇的开口分量。若 K₋₋ 正定，奇向响应近似为 η₋=−K₋₋⁻¹(δf₋+K₋₊η₊)。当奇向变软时，同样的小几何或边界偏置会产生更大的不等开口；其幅度和符号仍由实际刚度、接触与走到的分支决定。')
    p('对尚闭合的 S2/S4，这表现为对称分支原有的成对阻力相等约束被解除，几何偏置和奇向端部载入可使一条先接近释放；是否真的先开、是否与 S3 同时跳跃，仍须跟踪总接触阻力及释放后的可行曲率。本批首区间记录属于后者的有限形态证据，尚无这两个阻力的完整沿程重建。')
    page()
    h('4 失稳 顺序与横向输出需要不同的表征')
    p('进一步松弛允许的奇向坐标，会给偶向切线带来 Schur 修正 K₊₊−K₊₋K₋₋⁻¹K₋₊。当被消去的奇向块正定时，修正为半负定，这解释了混合如何可能软化某个方向。它既不保证临界点提前，也不保证事件分裂；反射对称性本身不能给出这些结论。')
    table(['所问性质','需要计算或测量的量','本批可给出的结论'],[
      ['下一条 slit 何时可开','各闭合接触总阻力 pᵢ 及释放时的可行扰动','初始 K 的混合只解释阻力重分配的可能途径'],
      ['是否发生失稳','兼容且接触允许方向上的完整 Lagrangian Hessian','原生动态帧不能给出平衡临界点'],
      ['哪几条共同参与','同一快速区间 Δg 向量与有限增量参与数','已有首区间定量对照'],
      ['是否改变完整 sequence','逐事件身份 先后 独立中间态与加载协议','本次母构型首区间不足以证明全程事件数变化'],
      ['横向输出如何改变','同一材料点 ΔQx 与对应输出映射','已出现输出增量符号反转'],
      ['是否自发对称破缺','完全对称模型上的奇向稳定性与成对分支','实物 4069 尚有边界 材料 缺陷混杂']],[3.2,6.9,7.3])
    p('稳定性测试必须消去规定 DOF 并使用当前临界锥 C。对 hα=0 且 pα>0 的活动接触，Dhα[v]=0；对 hα=0 且 pα=0 的弱活动接触，Dhα[v]≥0。λC=min vᵀHLv（v∈C，按声明度量归一）为负可给出局部负曲率证据；等于零本身不能证明有限 snap 或确定落点。')
    p('My 是上下反射，允许整件向右或向左弯曲，因此不能把“对称”解释为 Qx=0。选择 Q 为 S1 下唇一个固定材料点，My 将其送到 S5 上唇；二者横向位移的和与差才形成相应偶/奇输出。局部输出还需要与 K 不同的映射：')
    eq(mt('ΔQx ≈ JQ,+ Δg₊ + JQ,− Δg₋ + JQ,b Δb'),6)
    p('同样的口距增量可以经不同载体形状产生不同 Qx；同样的终态口距也可以经不同中间过程到达。因而本文应同时报告参与、接触次序、力和指定材料点输出。已有初始参考 K 的交换子范数在对称构型约为 10⁻¹³，在 staggered 细网格约为 0.166；这是初始耦合结构证据，尚未延伸为有限 U 稳定性证书。')
    p('已有研究也区分对称平衡的稳定性与实际动态路径。Wang 等在对称拱中发现初始微小不对称可在 snap 过程中被速率相关地放大 [1]。它提示本批需要检查加载与端部传递，不能直接把这一已知现象当成本批 slit 试样的已证机制。')
    page()
    h('解析梁与二维元素模型分别能回答什么')
    p('本批冻结的五缝解析梁采用有限 director 兼容和开口坐标，实际能量可概括为 Ebeam(q)=½qᵀKδq+Σᵢβkᵢw²zᵢ⁴exp(−zᵢ)，其中 zᵢ=max(θᵢ,0)/w。Kδ 中保留 EA 伸长、EI 弯曲、局部开口、唇与载体转角对齐以及带符号邻接交互项；非线性端点闭合 Cδ(q,U)=0 和 θᵢ 下界仍参与求解。该模型不是另加一个示意双稳势的独立 hysteron 网络。')
    p('其稳定性需要 HL=∇²Ebeam+Σλₐ∇²Cₐ−Σpα∇²hα，并限制到可行方向。单独检查弹性能 Hessian 会漏掉有限闭合的几何曲率。当前 N2→N5 继承的 η、k、α 沿序号插值，S1/S5 相对均值差为 16.15%、23.40%、3.88%，有效端口也并非镜像配对。因此，前述精确 My 选择规则适用于对称连续体或参数也已协变的梁，不能直接声称当前冻结梁在几何 δ=0 时严格对称。')
    p('独立二维元素模型则在实际切口轮廓上积分平面应力超弹性能，并用登记的接触模型求驻态。它能够在不引入梁局部参数梯度的情况下，测试位姿边界对空间形态的影响。本次新增边界计算使用这一后端；原生 Abaqus 动态记录和冻结解析梁均保持各自来源，没有冒充重新计算的实验边界动态解。')
    p('三种证据互相补充：梁的兼容能量说明载体松弛怎样进入阻力；二维驻态计算检验指定边界下的有限构型；原生动态帧提供已实现快速变化与输出。三者的分支、材料假设和加载协议需要逐一登记。')
    page()
    h('5 对称母构型与破缺构型的实际快速开口')
    fig(OLD/'PaperLogic/Figures/Uniform15_vs_Staggered6_First_Rapid_Interval.png','图 2 uniform15 与 staggered6 首次快速开口前后。真实 X+u、变形倍率 1、共同毫米视窗。每件按自己的保存区间选帧，图示后态为快速变化后保存帧；定量增量使用检测区间末帧。g 为口距，ℓ 为轴向间距。','F2')
    p('共同控制为核心尺寸、RLRLR、局部切口、参考材料、全端面约束和原生加载协议。唯一位置控制是 δ 从 0 到 −5.4 mm；它是有限位置偏置，不是无穷小扰动。原生材料 C10=0.130872 MPa、D1=0.153846 MPa⁻¹。它尚不是本批 TPU 95A 加 80% 填充的独立标定。')
    p('uniform15 晚段在打印等效 U≈6.743 mm 出现非局部边界交叉，第二快速区间和最终场不作为可信物理输出。首区间未检出该交叉，但这不代替接触、网格和速率收敛。后续共同输入比较限于该失效前。')
    page()
    h('6 首区间改变的是参与和有符号输出')
    parent=read(OLD/'PaperLogic/Data/Uniform_vs_Staggered_Reuse_Summary.json')
    rr=[]
    for key,label,qx in [('uniform15','对称母构型',0.53878),('staggered6','位置破缺',-1.35709)]:
        z=parent[key];e=z['events'][0];v=z['first_event_finite_aperture_increment_analysis'];rr.append([label,', '.join(f'{x:+.3f}' for x in v['delta_g_mm']),f'{v["finite_increment_participation_Neff"]:.3f}',f'{qx:+.3f}'])
    table(['构型','首区间 Δg₁ 至 Δg₅ mm','N_eff^(Δg)','ΔQx mm'],rr,[2.6,9.2,2.6,3.0])
    p('两件首次快速变化的起点为 U≈3.97489 与 3.97135 mm，相差约 0.0035 mm，小于各自保存区间宽度，不能据此声称显著提前。母构型主要增加中央 S3 口距；位置破缺后 S2 与 S3 同时明显参与，而 S4 增量较小。同一 S1 下唇材料点的 ΔQx 从正变负，说明参与变化还通过载体运动改变了局部输出。')
    p('有限增量参与数取 pᵢ=max(Δgᵢ,0)²/Σⱼmax(Δgⱼ,0)²，N_eff^(Δg)=1/Σᵢpᵢ²。它由保存动态区间计算，用来表达开口增量分散程度；与主文由全场不稳定本征向量计算的 Neff 分开。')
    mech=R/'Mechanism'
    ext=R/'Code/mechanism_addendum.json'
    if ext.exists():
        zz=read(ext)
        for t in zz.get('paragraphs',[]):p(t)
        for a in zz.get('tables',[]):table(a['head'],a['rows'],a.get('widths'))
        for a in zz.get('figures',[]):fig(R/a['path'],a['caption'],a['id'])
    else:
        p('共同输入 U≈5.5 mm 时，母构型 Qx≈+2.266 mm，破缺构型 Qx≈−0.065 mm；但中央口中心的横向位移均为正，分别约 +12.407 与 +12.975 mm。不同位置的输出不能互换，也不能由整件朝右弯曲推断每个材料点均向右运动。')
    p('同一首区间中，源 1 mm 深度的反力分别由 0.379993 降至 0.212968 N、由 0.379448 降至 0.120503 N，降幅为 43.95% 与 68.24%。源储存能变化为 −0.030929 与 −0.184032 N·mm；这些是不同动态路径上的原生量，没有当作等输入逃逸势垒或输出做功。图中几何映射为 60%，力和能量保留源模型单位，不能作为当前打印件的绝对载荷预测。')
    p('已保存通道的能量账并未闭合：首区间末 ALLWK−ALLSE−ALLKE−ALLAE−ALLVD 分别为 0.06418 与 0.21388 N·mm，区间余额增量为 0.06126 与 0.21022 N·mm。故储存能下降不能全部归给动能或耗散；本次不使用这些通道推导逃逸势垒、输出功或耗散效率。')
    page()
    h('首区间的开口 力能与输出对照')
    wf=R/'Mechanism/Figures/Word_Mechanism.png'
    if wf.exists():fig(wf,'图 3 首次快速区间的开口参与、固定材料点横向增量与原生力能变化。蓝色为对称母构型，橙色为位置偏置。几何输出为 60% 映射；反力与能量明确保留原 1 mm 深度源单位。','F4')
    page()
    h('7 实验失配与边界条件的可识别部分')
    p('4069 的名义几何保留 My，实验在改变后、晚段、末段的 g2−g4 区间均排除零；已算 native 和 beam 路径的奇开口幅值远低于实验。因此，该样件是检验边界与非对称分支的优先对象。原 beam 沿序号继承的局部参数还含显式梯度，不能将其与理想镜面对称模型混为一谈。')
    p('金属夹具位移和角度可从独立纹理配准测量。试样最外 slit 墨点相对金属的运动，包含柄部弯曲、切口附近旋转、局部伸长和可能的接触滑移；一条视频投影不能将这些贡献唯一分离。最外 slit 与夹具构成的连线转角也不是 core 端截面转角。')
    p('这一传递差可用同材料墨点直接量化。4069 在 frame552、夹具缩短5.94 mm时，S1–S5墨点的竖直跨度仅缩短1.25 mm；frame768、夹具缩短8.31 mm时，该跨度缩短1.98 mm。它不是完整核心端缩短，也不唯一指向滑移，却足以说明Ujaw不能无条件替代任意试样内部的缩短观测量。')
    rows=[]
    bc=read(R/'ExperimentBC/Data/Five_Specimens_BC_Summary.json')
    for z in bc:
        s=z['stages'][1] if len(z['stages'])>1 else z['stages'][0]
        rows.append([z['video'].replace('IMG_',''),f'{s["Ujaw_mm"]:.2f}',f'{s["transverse_metal_dx_mm"]:+.2f}',f'{s["relative_metal_rotation_ccw_deg"]:+.2f}',f'{100*(max(abs(x-1) for x in z["top_similarity_scale_range"])):.1f}%'])
    table(['样件','变化后夹具缩短 mm','横向金属运动 mm','金属相对转角 °','上夹具累计尺度偏离'],rows,[2.0,4.0,4.1,3.5,3.8])
    p('上夹具纹理累计 similarity 尺度偏离 1 的量约为 1.7–4.0%，提示跟踪、透视或图像尺度误差。刚体化位姿回放去掉了这个非物理尺度变化，却不能将其不确定性消除。数值小的金属转角尤其需要独立边线检查，不能当作精确端部转动真值。')
    h2('应改变的边界模型')
    p('首先应将旧的两核心端面纯轴向刚性夹持，改为依据视频注册的端部位姿与夹持传递。金属夹具的实测二维平移与旋转作用于被夹持区域；若存在未被夹住的柄、肩部或过渡部分，应保持其可变形。若要识别摩擦或滑移，须观测柄部材料点相对夹具的运动，并以独立数据约束接触参数。')
    p('对初态视频逐件叠加名义核心 y=0/60 mm 后，两端面均位于金属前缘或遮挡边附近，没有可辨的暴露细柄段。实际 STL 每端细柄长 18 mm、宽 4.2 mm，肩部高 3.6 mm、宽 18 mm，但遮挡使真实插入与接触带不可识别。因此不能自行规定整条细柄全自由或全夹紧。4069 下肩可见上缘与名义 core 端约有 1 mm 级投影差，仍属于几何注册不确定性。')
    p('本次先做可计算的对照：同一核心、材料与接触后端，比较纯轴向边界与实测金属位姿直接传到名义核心端面的情况。后者假设金属与核心端之间无滑移且刚性传递，是一个明确的传递极限。它能测试观测到的夹具偏置是否足以产生不对称输出，但不能自动等同于完整实验边界。')
    page()
    h('8 实测夹具运动与试样相对运动')
    bf=R/'ExperimentBC/Figures/03_IMG4069_Word_Boundary_Evidence.png'
    if not bf.exists():bf=R/'ExperimentBC/Figures/01_Observed_Metal_Translation_Rotation.png'
    fig(bf,'图 4 独立测得的夹具运动与边界可识别性。坐标来自固定初态注册，不通过 slit 输出拟合。名义位姿回放以刚体变换作用于参考端面，原配准的累计尺度误差保留在数据质量记录。','F3')
    p('夹具缩短 Ujaw 包含自由柄与端部传递，不能直接替代核心缩短 Ucore。新的位姿边界若改善开口偏向，只证明边界偏置在该假设下有影响；若未改善，也不能排除真实柄部柔顺或滑移，因为这些自由度在核心截断模型中尚未恢复。')
    page()
    h('9 新边界计算的实际结果')
    badd=R/'Code/boundary_addendum.json'
    assert badd.exists(),'Await completed boundary models and reviewed addendum'
    zz=read(badd)
    for t in zz.get('paragraphs',[]):p(t)
    for a in zz.get('tables',[]):table(a['head'],a['rows'],a.get('widths'))
    page()
    h2('边界改变与实验匹配改善的区别')
    claim('C2','实测夹具位姿改变了所选驻态路径，但没有让五件一致接近实验。4069 早段墨点误差减小后，后续仍出现过早的上部开口；边界影响与实验匹配必须分别检验。','supported',['E4'])
    p('本次选中共同输入态的局部罚接触重叠约为0.0005–0.0061 mm，自由DOF残差不超过2×10⁻⁵ N；这些仅是当前离散罚接触图的点态诊断。未做相应网格、罚系数与加载率收敛，不能把正定LDL或零交叉直接写成硬接触临界锥的完整稳定性证明。')
    for a in zz.get('figures',[]):fig(R/a['path'],a['caption'],a['id'],a.get('width_cm',17))
    page()
    h('10 论文中的结论与英文建议')
    p('主文可将“complete-unit symmetry 给出何时可输运同一个解”推进为“离开等价类后，保持对称调节与显式破缺分别控制什么”。本组最有力的具体结果是首区间参与和固定材料点输出的改变；完整事件次序及奇向失稳应作为独立表征。对称约束下同样可以得到不同 output，因此不应把全部间距效应归因于 symmetry breaking。')
    en1='Axial-reflection symmetry distinguishes spacing control from explicit geometric bias. Symmetric rearrangements of the compliant spans retain the reflection constraint while changing the opening stiffness and output map. A common axial shift of the two inner cuts removes this constraint and permits coupling between symmetric and antisymmetric aperture coordinates. In the registered native comparison, the first rapid-opening intervals begin at nearly the same shortening, but participation changes from predominantly central opening in the uniform parent to opening shared by the central cut and one neighbouring cut. The transverse increment of the same lower-lip material point changes sign. The evidence therefore links the imposed position bias most directly to opening participation and signed material output, while event multiplicity and equilibrium instability require separate tests.'
    p(en1)
    en2='Nominal geometric symmetry is insufficient for experimental response equivalence. The unequal openings of specimen 4069 lie outside the asymmetry range covered by the existing ideal-clamp paths. Grip translation and rotation, deformation of the exposed stems, and possible interfacial slip must be distinguished before transferring the experimental drive to a core model. Measured metal-grip poses provide independent boundary inputs, but applying them directly to the core ends assumes rigid transmission through the intervening terminals. Such a replay tests a specified boundary mechanism; it does not identify slip or establish spontaneous symmetry breaking.'
    p(en2)
    p('In the boundary replay, the early material-marker discrepancy of specimen 4069 decreases, but further loading produces large upper openings before they appear experimentally. The five specimens show no consistent reduction in marker error. Independently registered grip motion therefore changes branch selection without yet resolving the model–experiment discrepancy. States with nonlocal boundary crossings are retained only as diagnostics.')
    p('SI 建议保留：坐标与安装映射、全场位姿和 mouth 身份、有限区间检测规则、奇偶幅值与拾取区间、新边界模型的每步收敛和接触记录、未收敛状态、原 uniform15 晚段交叉、参考材料与实际打印材料差别。主文不必堆叠全部诊断，但需要保留边界传递假设和实测失配。')
    h2('文献与数据依据')
    p('[1] Q. Wang et al. Transient Amplification of Broken Symmetry in Elastic Snap-Through. Physical Review Letters 132, 267201 (2024). https://doi.org/10.1103/PhysRevLett.132.267201')
    p('[2] T. J. Healey. A group-theoretic approach to computational bifurcation problems with symmetry. Computer Methods in Applied Mechanics and Engineering 67, 257–295 (1988). https://doi.org/10.1016/0045-7825(88)90049-7')
    p('研究底稿：2026 年 10 月 23 日人工修改 Main，Sections 2.1、2.4、2.5 与 Methods；本文件作为补充分析，保留原稿。实验原始结果与视频：I:/research/experiment/2026-10-22。数值依据：既有原生 ODB 提取、五样件定量叠图、初始二维能量矩阵和本次新边界计算。具体源路径、哈希与计算代码随本地数据目录保存。')
    (R/'Main_and_SI_Insert_EN.txt').write_text(en1+'\n\n'+en2+'\n',encoding='utf-8')
    out=R/'Slit_Symmetry_Mechanics_and_Experimental_Boundaries.docx'
    d.core_properties.title='多缝结构对称破缺机制与实验边界对照';d.core_properties.subject='Symmetry mechanics and independently measured boundary comparison';d.core_properties.author=''
    d.save(out)
    (R/'_tmp/draft_annotated.txt').write_text('\n\n'.join(trace),encoding='utf-8')
    evidence=[]
    for ident,src,role in [('E1',OLD/'PaperLogic/Data/Uniform_vs_Staggered_Reuse_Summary.json','numerical-verification'),('E2',R/'ExperimentBC/Data/Five_Specimens_BC_Summary.json','experiment'),('E3',R/'Mechanism/Data/First_Interval_Quantitative_Comparison.json','numerical-verification'),('E4',R/'BoundaryModels/Data/Last_Common_Screened_Input_Comparison.csv','numerical-verification')]:
        dst=frozen(src,'Data/'+src.name) if not str(src).startswith(str(R)) else src
        evidence.append(dict(id=ident,path=str(dst.relative_to(R)).replace('\\','/'),sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),role=role))
    fs=[]
    for ident,src,caption in figures:
        src=Path(src);dst=frozen(src,'Figures/'+src.name) if not str(src).startswith(str(R)) else src
        eid='E_'+ident;evidence.append(dict(id=eid,path=str(dst.relative_to(R)).replace('\\','/'),sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),role='numerical-verification' if ident!='F3' else 'experiment'))
        fs.append(dict(id=ident,caption=caption,evidence_ids=[eid]))
    (R/'manuscript-map.json').write_text(json.dumps(dict(claims=claims,evidence=evidence,figures=fs,required_assets=[x['id'] for x in claims]+[x['id'] for x in fs]),ensure_ascii=False,indent=2),encoding='utf-8')
    print(out,flush=True)

if __name__=='__main__':build()
