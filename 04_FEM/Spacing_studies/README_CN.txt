受控多 slit 间距与输出形态研究  2026-10-20

先看 Manuscripts/Controlled_Multislit_Main_and_SI_Section.docx。
这是可插入当前 Main/SI 的7页增补稿；原 Main 和 SI 未改写。

本轮 gap 明确定义为相邻 slit 中心高度之差。所有 kerf 固定0.30mm。
五条 slit 均在100×12.5mm试样内，切深10.7mm、圆头半径0.20mm、两端余量各20mm。
材料统一为C10=0.130872MPa、D1=0.153846MPa^-1。二维平面应力、单位厚度、完整端面约束。
本组是新的控制变量算例，不替换之前六个打印样品的STL文件。

主要结果
1. 同为RLRLR，间距[10,20,20,10]形成S2/S3/S4共同大开口；[20,10,10,20]主要打开S3。
   两者的间距集合、平均间距、方向代码、局部slit尺寸及端部条件完全相同。
   原生Abaqus两例均完成14mm压缩和3s保持；S2/S4末态开口约14.04mm与1.37mm。
2. 开放参考态的S2-S4归一化松弛交叉刚度在加密网格上分别为0.5823与0.8095。
   因此空间分配是平均间距之外的独立描述变量。这不是一条已验证的普遍序列定律。
3. 相同均匀间距下，把RLRLR的S2/S3方向交换成RRLLR，保持3R+2L，可在共同加载区间
   把主要开口从S3移到S2。该比较使用实际保存帧，RRLLR未完成末端保持。

论文主图与SI图
Figures/08_Paper_Controlled_Spacing.png/.pdf  主要受控形态对照
Figures/09_Paper_ODB_Stages.png/.pdf          每次主要变化前后实际ODB截面
Figures/10_Paper_Span_Coupling.png/.pdf       松弛耦合与网格复核
Figures/11_Native_Direction_Control.png/.pdf  方向交换对照
Figures/06_Native_Events_*.png/.pdf          三个完成案例的逐event截面
Figures/07_Native_History_and_Energy.png/.pdf 原始力、开口和能量记录

证据分级
NativeData：实际原生Abaqus ODB后处理。A/B/C默认接触及B的十倍接触刚度案例均完成。
NativeStopped：有序停止后的ODB后处理，不能当成完成末端保持的案例。
NativePreview/E_two_flip：方向对照所用已到达区间；与停止后的同一ODB帧进行了核对。
Data、Refinement、Figures/00至04：探索性的局部接触能量求解器结果。
其中A的大变形发生非相邻表面相交，不能用其第二次变化直接证明物理snap。
最终主要形态图改为全部外表面自接触的原生ODB数据。

质量与限制
B的十倍接触刚度复核完成，最大末态开口差0.01336mm，三开口形态保留。
A/C的十倍接触刚度延续因反复小接触增量而在当天限定范围内停止，未通过完整复核。
参考态耦合的网格检查已完成；有限路径的完整网格、速率和接触收敛未建立。
QUASI-STATIC是数值耗散的隐式动态过程，不等于平衡临界点求解或瞬态动力学保真。
不据此声称任意snap序列、静态snap-back、外部可编程横向边界或打印实验验证。

可复现性
NativeInputs保留各原生INP、注册文件与STA；INP本身可直接提交Abaqus。
NativeData含实际X、连通关系、全帧U/V、mouth和Q节点、能量、源ODB路径与哈希。
Code/extract_native_odb.py用Abaqus Python读取ODB，Code/analyze_native.py等用现代Python作图。
Code/run_controlled.py等探索性求解脚本依赖原工作区Controlled_Parallel_Slit_Study_20261012。
原生ODB仍保留在F:/codex-home%/abaqus-runs/controlled_multislit_spacing_20261020。
研究与写作审计只核对来源和声明链条，不替代物理收敛验证。

贡献—证据—边界—下一检验
空间分配改变输出 | B/C完成的ODB保持末态 | 二维注册模型 | 完成C的强接触及完整路径网格/速率控制
空间分配改变耦合 | 初始能量切线与两网格 | 开放参考态条件交叉刚度 | 当前分支上的受约束开口阻力和曲率
方向排列改变输出位置 | 同一加载区间的A/E实际帧 | E无最终保持 | 完整E路径及保持复核
内外span配比设计轴 | 三个对称分配和全相互作用矩阵 | 候选原则，非普遍单参数定律 | 新配比与不对称分配的未拟合检验
