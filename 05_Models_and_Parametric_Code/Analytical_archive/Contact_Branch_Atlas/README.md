# Clamped RR and RL bifurcation section

本包为几何定义之后的核心bifurcation小节和对应SI，不替代整篇论文。
固定比较RR_T8_B8和RL_T8_B8：上下端颈均8 mm、各长5 mm，夹持面轴向间距120 mm。RR2/4、TcBr/TrBc留到boundary章节。

## 文件入口

- CC_RR_RL_Main_Section.docx：正文、Figure 2、可编辑公式。
- CC_RR_RL_Supplementary_Section.docx：Hessian、分支延拓、事件能量、相互作用推导及4张补充图。
- Figures：全部图的矢量PDF/SVG和400dpi PNG。
- Data/interaction_at_U6_verified.csv：机制量与独立有限差分。
- Data/event_certificates.csv及fresh_event_audit.csv：同一U的source/landing、能量、特征值和跃迁。
- Inputs/FEM/ODB：两份匹配本图的原始ODB。

## 新完成的计算

重新计算0.125 mm步长的冻结参数RR/RL加载路径；四contact chart、六个固定U、1,008个初值尝试，共保留219个不同chart根（22稳定、37不稳定可容许、160接触不可容许）。这不是219条独立分支。
134条新方向延拓轨迹，加6条重新审核的旧RL事件轨迹，共10,911个平衡样本；不宣称穷尽所有孤立解支。
三个精确事件U上重新计算798个有效条件能量样本；重算路径前两个物理度量Hessian特征值；在U=6 mm独立差分核对K_rel、k_U、dp2/dU，最大误差小于5e-13。

## 图例

蓝/红为下/上mouth输出。粗实线为选中平衡路径；细点划线为其他稳定平衡；虚线为可容许不稳定平衡（主图index-one，SI保留更高指数）；浅灰点线为接触不可容许驻点（仅SI）。空心小圆为Abaqus动态历史。能量图黑色空心/实心点为source/candidate landing；灰箭头仅关联端点。
未被当前加载选中，不等于绝对不可达。

## 结论边界

RR8/8只有下slit连续释放，上slit保持接触；不能挪用RR2/4的有限事件。
RL早期E1=2.984615 mm、E2=3.014510 mm十分接近，现有FEM采样不构成两个分别验证的物理snap。晚期E3=11.903875 mm原contact子空间仍正定，新增可容许opening方向负曲率。
两种chirality使用各自已识别参数，此处是in-sample calibration comparison，不是相同系数下只改变chirality。未重新拟合、未新跑Abaqus、未新做实验。
能量是实际assembled model的条件松弛计算，不是通用示意势，也不是全局MEP或activation barrier。数值误差小不等于物理模型误差小，力/绝对能量偏差保留。
核心机制量：U=6 mm时直接k12均正，但RR/RL松弛K12分别正/负；下slit开口对上contact反馈不同，dp2/dU分别约+1.0151e-4、-8.2141e-5。
原slit-snapping paper已有interacting/multiple slits和跨侧转变，不把这些现象本身说成它无法描述。

## 复现

需要Python、NumPy、SciPy、pandas、Matplotlib。在本包目录依次执行：

    python Code/recover_branches.py
    python Code/compute_event_profiles.py
    python Code/make_figures.py
    python Code/check_and_export.py

仅重画：python Code/make_figures.py --plot-only。
数值模型读取本包Inputs，不依赖原H盘路径。Word生成器另需python-docx、Pillow、lxml、latex2mathml及Office MML2OMML.XSL。

## Abaqus溯源

F_A050_MN.csv与原低阻尼campaign提取文件SHA256完全一致。
Inputs/FEM/Run_decks是真实Standard输入；RR_T8_B8.inp等为父几何deck，节点逐点相同。不能拿父deck的6 s Explicit设置解释当前12+1 s Standard历史。
真实protocol：implicit transient fidelity，alpha=-0.05；12 s smooth displacement到24.2 mm，hold 1 s，输出约0.02 s。
ODB已复制到Inputs/FEM/ODB；原路径和哈希在Checks/FEM_source_trace.json；原提取脚本在Inputs/FEM/Extraction_source。

用户另给的7月4日P1e13_RL_e70_rerun目录和slides5的experiment snap BACK目录已定位。前者是另一job，后者含6组STL/视频及多批FE；未建立与当前两个8/8样品逐点几何和观测点注册前，不将它们冒充本图的同几何实验验证。
历史多分支atlas含10q、11q、16q等不同谱系；本包重算当前冻结版本，未将不同谱系的旧根拼入新图。

公式用B1–B4、SB1–SB11局部编号，整合最终论文时统一重编号。Checks/Render*为内部排版检查，不属于提交图。
