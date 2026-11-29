"""Generate one evidence report + editable Markdown from the completed campaign."""
from pathlib import Path
import json, hashlib, re

from report_layout import OUT,Book
results=json.loads((OUT/'RESULTS.json').read_text())
qa=json.loads((OUT/'PAIRED_AGREEMENT_AND_QA.json').read_text())
ant=json.loads((OUT/'RR_ANTAGONISM.json').read_text())
main=[r for r in results if r['alpha']==-.05 and r['job'].endswith('_MN')]
assert len(main)==48 and all(r['complete'] for r in main)
assert qa['pairs']==24 and qa['class_agreement']==24 and qa['order_agreement']==24

def get(ch,t,b,et='CPS4R',alpha=-.05,dt=.02):
    return next(r for r in results if r['chirality']==ch and r['top_ratio']==t and r['bottom_ratio']==b and r['element']==et and r['alpha']==alpha and r['dtmax']==dt and '_MN' in r['job'])
def mid(e):return (e['Ulo']+e['Uhi'])/2
def bracket(e):return '%.3f - %.3f'%(e['Ulo'],e['Uhi']) if e else '-'
def cls(r):
    if r['chirality']=='RR' and r['class']=='OPEN2':return '顺序开启 / 拮抗回闭'
    return {'OPEN1':'仅 slit 1 开启','OPEN2':'两条开启 / 不反号','WEAK_REV':'渐进 / 弱反号过渡','REV':'强反号跳转'}[r['class']]

# Verify that paired inputs differ only in quadrilateral element integration.
checks=[]
for pair in qa['paired_comparisons']:
    r=get(pair['chirality'],pair['top'],pair['bottom']);f=get(pair['chirality'],pair['top'],pair['bottom'],'CPS4')
    ir=OUT/'jobs'/r['job']/(r['job']+'.inp');iff=OUT/'jobs'/f['job']/(f['job']+'.inp')
    same=ir.read_text().replace('type=CPS4R','type=CPS4')==iff.read_text()
    assert same and r['source_sha256']==f['source_sha256']
    checks.append(dict(geometry=[pair['chirality'],pair['top'],pair['bottom']],same_except_quad_type=same,source_sha256=r['source_sha256'],R_sha256=hashlib.sha256(ir.read_bytes()).hexdigest(),F_sha256=hashlib.sha256(iff.read_bytes()).hexdigest()))
(OUT/'INPUT_PAIR_VERIFICATION.json').write_text(json.dumps(checks,indent=2))

book=Book('Low_Damping_RR_RL_Common_Principles')
book.page('低阻尼 RR / RL 对照\n顺序开启、拮抗与反号跳转')
book.p('2026-09-06 | 已完成的 Abaqus 计算与统一后处理。沿用经典 pretilted RR / RL 平面轮廓；此次不改变出平面机制，不把新计算称为独立解析预测。')
book.h('先给结果')
book.p('本轮新增运行 63 个 job，61 个完成，2 个失败诊断保留。其中主对照为 24 种几何 × CPS4R / CPS4，共 48 个成功算例。全部 24 对的粗粒度事件类别和开启顺序一致。这里的一致是现象层面的配对复现，不是曲线逐点吻合或实验验证。')
book.p('找回了主线所需的两类行为：RR(.2,.4/.8) 出现同向顺序开启和第一条 slit 的拮抗回闭；RL(.6,.6)、(.8,.8)、(1,1) 保留明显的 x 反号跳转。降低数值耗散主要增加跳后的振荡，不会使所有 RR 自动产生反号。')
book.table(['上 / 下颈宽比','RR：两单元共同结果','RL：两单元共同结果'],[[('%.1f / %.1f'%(t,b)),cls(get('RR',t,b)),cls(get('RL',t,b))] for t,b in [(.2,.4),(.4,.2),(.2,.8),(.8,.2),(.4,.4),(.4,.8),(.8,.4),(.6,.6),(.6,.8),(.8,.6),(.8,.8),(1.,1.)]],[91,204,204])
book.h('参数到底代表什么')
book.p('T、B 是上 / 下端颈部的平面宽度除以主体宽度 t=10 mm；例如 (.2,.4) 对应 2 mm / 4 mm 端颈。它们不是出平面厚度。夹持自由度不变，端颈宽度改变有效转动约束。slit 初始口部间隙约 0.3 mm；保留原始 CPS3 三角形，只将四边形 CPS4R 换为 CPS4。',small=True)

book.page('1 已算设计空间：只标实测点')
book.fig('F2_OBSERVED_DESIGN_MAP.png','图 1 | 12 个端颈组合 × RR / RL × 两种四边形单元。红色 REV 为强反号筛查；紫色保留真实反号但不满足强事件筛查；黄色两条先后开启但无 x 反号；绿色只检测到一条发展开口。数字为首次强反号的压缩位移 U / mm。1>2 表示 slit 1 先于 slit 2，非大小关系。',maxh=435)
book.h('三条不依赖单元选择的趋势')
book.p('第一，边界偏置的方向有作用。RR(.2,.4) 与 RR(.4,.2) 的平均颈宽相同，结果却不同；RR(.2,.8) 与其交换组同样如此。RL 的四组已算非对角交换对，均改变第二条的结果类别。')
book.p('第二，仅有“平衡边界”不够：RL(.4,.4) 在 U≤24.2 mm 内仅一条开启，而 .6/.8/1.0 等宽组均反号；在这三个反号组中，端颈越宽，事件越早。')
book.p('第三，第二条开启与局部反号必须分开。边界可以允许第二条开口，却未必把它推到负 x 分支。图中没有为未算区域插值着色，不能据此声称精确分界或全空间规律。',small=True)

book.page('2 RR：顺序开启与拮抗回闭')
book.fig('F6_RR_SEQUENCE_ANTAGONISM.png','图 2 | RR(.2,.4) 的开口 A、口中心 x 和压缩力。两种单元都显示 slit 1 先开，slit 2 随后突增开口并伴随力降，slit 1 此后逐渐回闭。两个口中心保持正 x。第一阶段开启不自动意味着第一阶段也是 snap。',maxh=295)
rows=[]
for r in ant:
    rr=next(a for a in main if a['job']==r['job'])
    rows.append([rr['element'],'%.2f'%rr['S2_open']['U'],'%.2f'%r['A1_reclose_U'],'%.4f'%r['local_force_drop_at_A2_step'],'%+.2f / %+.2f'%(r['x1_final'],r['x2_final'])])
book.table(['四边形','slit 2 开启 U','slit 1 回闭 U','第二阶段 ΔF / N','末态 x1 / x2 / mm'],rows,[70,102,103,108,116])
book.p('开口判据为 A≥0.05 持续发展；回闭为 A1<0.01 的持续片段。ΔF 为第二条最大单帧开口增量处 U±0.2 mm 窗口的反力峰谷差。约 7.3-8.7 mm 是第二条发展开口位置，不是第一条已完全闭合的位置。最终 slit 1 的单侧 lip 节点法向接触力模长和约 0.0039-0.0049 N，支持“回闭后重新承载接触”的解释。')
book.p('RR(.2,.8) 同样出现这一模式；交换为 (.4,.2)、(.8,.2) 后，本协议下第二条未发展开启。因此它不是仅由 RR 排列决定，而是排列与有方向的边界柔度共同选择。')
book.h('这与论文主线的关系')
book.p('应表述为“压缩诱导的顺序激活、第二阶段 snap 与拮抗回闭”，而不是把它强行称作 x 反号，或未经证明就说两次独立 snap。它与 RL 的反号路径是同一耦合系统的不同响应模式。')

book.page('3 真实构形，不替换截面')
book.fig('F7_RR_ACTUAL_SEQUENCE.png','图 3 | RR(.2,.4)、CPS4 原始网格边界的实际位移构形，比例 1；灰色为未变形轮廓。slit 1 为下方切口，slit 2 为上方切口。快照取最邻近已输出帧，所以与表中事件位移略有差别。未采用梯形等效截面。',maxh=470)
book.p('从下方切口打开，到上方切口打开而下方重新贴合，整体弯曲形状重新分配。这个直接可见的运动学序列，是“拮抗”的证据；仅凭最终两个 x 同号不能识别它，必须同步看两条开口随 U 的变化。')
book.p('A 是口部节点间欧氏距离的增量除以切口深度代理，并非接触法向 gap。末态 A 略为负表示比初始间隙更小，不能单凭该数值判为穿透。接触指标使用一侧 lip 的节点合力统计，不当作全表面的压力积分。',small=True)

book.page('4 RL：开口、渐进反号与强跳转')
book.fig('F4_ACTIVATION_VS_REVERSAL.png','图 4 | 同一 RL 主体的四个边界组合，均为 CPS4R。上：两条开口；中：两条 x；下：压缩力。(.8,.4) 是清楚的“两条开启但不反号”；(.8,.6) 先激活、后渐进反号；(.8,.8) 则出现明显反号突跳。CPS4 复现相同类别，完整配对曲线见图集 F1。',maxh=324)
table=[]
for v in [.6,.8,1.]:
    r,f=get('RL',v,v),get('RL',v,v,'CPS4');ur,uf=mid(r['first_reversal']),mid(f['first_reversal'])
    table.append(['RL(%.1f,%.1f)'%(v,v),'%.2f'%ur,'%.2f'%uf,'%+.1f%%'%(100*(uf/ur-1))])
book.table(['强反号样本','CPS4R：U / mm','CPS4：U / mm','差异：相对 CPS4R'],table,[124,125,125,125])
book.p('按你的“现象和趋势大致对上”目标，这三组已得到可用的 7%-13% 阈值一致性；不是所有样本或所有输出均达此精度。数值是输出帧夹区间的中点，不是静力 fold 的解析根。')
wr,wf=get('RL',.8,.6),get('RL',.8,.6,'CPS4')
book.p('重要修正：RL(.8,.6) 确有反号。CPS4R 首次 x2 过零区间为 '+bracket(wr['x2_first_sign_crossing'])+' mm，CPS4 为 '+bracket(wf['x2_first_sign_crossing'])+' mm；同窗局部力降约 5.0% / 2.3%。过零落在开口突变后的渐进段，不能把这两个时间点合并，亦不能直接认证为纯静态回返或强 snap。',small=True)

book.page('5 降低 damping：改变了什么')
book.fig('F3_DAMPING_CONTROLS.png','图 5 | 相同 (.8,.8) 几何、材料和 U(t)，只改变 HHT 的 alpha。曲线未平滑；R 表示 CPS4R。RL / CPS4R 的 alpha=-0.005 粗步长曲线在 U≈23.94 mm 因接触收敛失败而终止，不是完整末态。',maxh=240)
dr=[]
for et in ['CPS4R','CPS4']:
    for alpha,dt in [(-.25,.02),(-.05,.02),(-.005,.02),(-.05,.005)]:
        r=get('RL',.8,.8,et,alpha,dt)
        dr.append([et,str(alpha),str(dt),'%.2f'%mid(r['first_reversal']) if r['first_reversal'] else '-',('%.3f'%r['x2_tail_range']) if r['complete'] else '未完成',('%.3f%%'%(100*r['tail_KE_IE'])) if r['complete'] else '-'])
book.table(['单元','alpha','dtmax / s','强反号 U','末 0.5s x2 幅宽','末 KE / IE'],dr,[64,59,80,80,115,101])
book.p('alpha 从 -0.25 改为 -0.05，强反号位置几乎不变，但跳后回摆明显增加。接近零耗散，振荡更大。减小 dtmax 至 0.005 s 后阈值提前约 4%-5%，同时减弱了每个模态的数值耗散，因此这不是已经获得时间步收敛的证据。')
book.p('额外的 RL / CPS4R、alpha=-0.005、dtmax=0.005 s 已完成，强反号约 10.65 mm；末 0.5 s x2 幅宽仍约 27.77 mm。这说明低耗散条件下的末帧不可直接当作静力落点，且反复过零不等于多条 slit 依次 snap。',small=True)

book.page('6 可复核的定义与求解设置')
book.h('事件定义：保留你的物理问题，不让阈值替代定义')
book.eq('1',r'x_i(U)=\frac{X_{i,u}(U)+X_{i,l}(U)}{2}-\frac{X_{i,u}(0)+X_{i,l}(0)}{2},\quad A_i=\frac{d_i(U)-d_i(0)}{s_i}')
book.p('X 为口部节点的当前横坐标，d 为上下 lip 口部节点的欧氏距离，s 为从初始口中心到切口最远边界点的距离。关注 x_i 反号以及同一突跳窗口内的反力下降；平滑跨零需与 reversal snap 分开。A_i 只描述开口，不代替 x_i。')
book.p('自动后处理在 U>1 mm 且 |x|>0.5 mm 后启用，越过反侧 0.05 mm 才登记 crossing。强事件 REV 额外要求 U±0.2 mm 窗口的力降>5% 且 crossing 帧间 |Δx|>0.5 mm。2%/0.25 mm、10%/1 mm 两组敏感性检验只改变 RL(.8,.6) 的强事件标签；这些筛查参数不是 snap 的物理必要条件。所有原始 crossing 单独保留。')
book.h('本轮实际 FEM 设置')
book.p('Abaqus/Standard 2019，二维平面应力、有限变形 Neo-Hookean、原密度；未新增材料 / Rayleigh 阻尼或质量缩放。12 s smooth-step 压缩至 U=24.2 mm，再保持 1 s。主对照 HHT TRANSIENT FIDELITY、alpha=-0.05、dtmax=0.02 s；硬接触、无摩擦、general contact。场输出间隔 0.02 s，能量每增量记录。')
book.p('最初特殊 impact 算法使 RL / CPS4R 出现 Abaqus 内部错误。主对照统一改为 IMPACT=NO、INCREMENTATION=AGGRESSIVE：避开特殊碰撞兼容处理，并停用半步残差精度检查。48 个主算例均用此设置，三例细时间步作敏感性检查。这是快速趋势协议，不是精确碰撞动力学基准。[2]')
book.h('与 slit-snapping 论文的关系')
book.p('原文 Methods 使用 Dynamic/Explicit，并说明采用足够阻尼抑制振荡；所检查文本未给出可直接复用的阻尼数值。因此本轮执行的是“降低数值耗散做敏感性对照”，不声称逐项复制该论文的 damping。其多 slit 曲率耦合与左右分支切换，已经覆盖部分现象先例。[1]')
book.h('误差边界，不把它变成停止探索的理由')
book.p('CPS4R 的人工能量占比在某些状态很高：RR(.2,.8) 最大 ALLAE/ALLIE≈68%，RR(.2,.4)≈62%，RL(.6,.6)≈63%（U>1 mm）。CPS4 对照仍保留上述类别，故可用作现象和搜索线索；但不能把 CPS4R 的力或能量直接当高精度基准，两种离散均未完成网格收敛。当前也未新增跨 RR/RL 的独立 beam+contact 预测。',small=True)

book.page('7 共同 principle 与解析模型接口')
book.p('当前最有根据的共同解释是：第一条 slit 改变了结构的弯曲形状与接触承载，从而重写第二条的有效约束；边界柔度的大小及方向，决定这次重分配是让第二条开启、令第一条回闭，还是让局部 x 进入反侧分支。RR 与 RL 是该路径选择问题的不同实现，不是互不相关的两个故事。')
book.eq('2',r'\mathcal{L}=\Pi_{\rm el}(q,a;U)+\nu^T B-\mu^T g,\qquad g\geq0,\ \mu\geq0,\ \mu^Tg=0')
book.eq('3',r'K_{\rm eff}=K_{qq}-K_{qa}K_{aa}^{-1}K_{aq}')
book.eq('4',r'K^{\rm eff}_{22}\,dq_2=-K^{\rm eff}_{21}\,dq_1-K^{\rm eff}_{2U}\,dU')
book.p('式 (2)：q 保留 slit 开口及全局平面运动，a 是有限中央 ligament / panel 的内部模态，B 为端部和兼容约束，g 为 lip 法向 gap。式 (3) 在固定活动接触集合的约束切空间凝聚内部模态；要求 Kaa 可逆。式 (4) 由第二自由端口的平衡残量微分得到，仅为分支局部关系，不跨越接触切换或突跳。q2 若选开口角，其抑制对应拮抗；口中心 x2 仍需由运动学计算。')
book.p('对应原推导：参考几何 / EA、EI 和端口运动学（§§2-5）；有限 panel 能量与凝聚（§5.3、§7、§12.2）；BC / KKT / 单边接触（§§9-10）；接触集合切换后重新求解耦合支和可达性（§§11-14）。本轮现象与此框架相容，但尚未证明中央剪切或接触点迁移是唯一主导项。',small=True)
book.h('后续优先级：围绕模式边界补点')
book.p('优先一：RR(.2,.3/.5/.6) 及交换对，定位“第二条开启 / 第一条回闭”的窗口。优先二：RL(.8,.65/.70/.75)，分开跟踪第二条开口时刻和后续 x 过零，定位渐进反号到强跳转的变化。优先三：RL(.7,.7)、(.9,.9)，检查等宽组的阈值趋势。以上是建议，未计入已完成 63 个 job。')
book.p('搜索变量可用有符号端部刚度对比 (T^3-B^3)/(T^3+B^3) 与绝对柔度代理 T^(-3)+B^(-3)，前提为相同材料 / 长度的平面梁近似；不是短颈精确刚度。设计空间指标应分别描述输入覆盖和输出模式覆盖。现有 24 种几何只覆盖一个几何家族；不得把两种单元当作两倍独立设计样本，也不足以给出全参数的可靠 ML 重要性排序。',small=True)
book.h('可放进论文的主线句')
book.p('持续压缩下，端部约束调制接触受限的构件耦合，使同一类预倾斜多 slit 梁在同向顺序激活、拮抗回闭和局部反号跳转之间切换。新贡献应落在这种路径选择及其边界的可迁移预测，而非仅声称首次观察到 slit 相互作用。')

book.page('8 完整曲线与数据索引')
book.fig('F1_PAIRED_X_TRENDS.png','图 6 | 全部 12 个宽比组合的 slit 2 x(U)：RR 青色，RL 红色；CPS4R 实线，CPS4 虚线。每面板四条真实 FE 曲线；保持原始时间顺序，未平滑或拼接不同 job。末端竖向变化来自相同 U 下的保持段。',maxh=345)
book.p('EVENT_TABLE.csv：每个 job 的事件类别、开口顺序、原始 / 强筛查反号区间和能量诊断。RESULTS.json：所有 63 个 job 的完整派生结果与 crossing 列表。PAIRED_AGREEMENT_AND_QA.json：24 对类别 / 顺序比对和阈值敏感性。INPUT_PAIR_VERIFICATION.json：配对输入仅更换四边形类型的逐字验证与 SHA256。RR_ANTAGONISM.json：图 2 的数值。',small=True)
book.p('extracted/ 中保存时间序列和几何；status/ 保留成功与失败状态。jobs/ 原始 ODB 保存在 F 盘计算目录，交付目录只复制输入、诊断与后处理，避免重复上传大 ODB。所有图同时提供 PNG / SVG，源脚本放入 code/。这些曲线来自本轮新计算，不是实验数据。',small=True)
book.ref(1,'Durà Faulí, Kwakernaak & van Hecke. Slit-snapping and multistability in buckled beams with partial cuts. 可访问的作者全文，含 Methods 与多 slit 结果。','https://arxiv.org/html/2509.07696v1')
book.ref(2,'Abaqus *DYNAMIC 参考：HHT、IMPACT 与 INCREMENTATION 参数。在线文档版本 2025；本轮实际求解器为 2019。','https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-dynamic.htm')
book.save()
print('CREATED',OUT/'output'/'pdf'/(book.name+'.pdf'))
print('PAIRED INPUTS VERIFIED',len(checks))
