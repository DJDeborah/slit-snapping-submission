已完成的机制补充，不新增 FEM 求解、不拟合实验响应。

优先阅读：
  Mechanism_Derivation_CN.txt：完整能量、My/transverse 定义、δ 选择规则、实际数值和边界。
  Paper_Paragraph_EN.txt：可融入论文的英文段落，已限制动态/静态与能量说法。
  Figures/Word_Mechanism.png/.pdf：6.6×4.8in、8.5–9pt 主字，适合约17cm宽Word。
  Figures/01_First_Interval_Recruitment_Output_Energy.*：完整6panel，原版保留。
  Figures/02_Transverse_Output_Parity.*：even/odd横向输出路径。

表格：
  Data/First_Interval_Compact_Table.csv：首区间口距、同材料输出、反力、SE/WK/KE和未分辨能量余额。
  Data/First_Interval_Quantitative_Comparison.json：before/end/display-after完整指标。
  Data/Near_Common_Input_Native_Frames.csv/.json：直接原生帧，不插值，实际U与请求U均保留。
  Data/Equal_Input_Smooth_Interpolation_DERIVED.json：仅事件后相邻smooth帧插值至U5.5/6.0，清楚登记bracket，不替代原生帧证据。
  Data/Native_Transverse_Energy_States.csv：621帧全路径；后期可能有crossing，须使用标志，不可全数接受为物理形态。
  Data/Full_Energy_Parity_Equations.json 与 Claims_Evidence_Limits.json：便于报告或HTML复用。

单位：图和Word主表使用原source H100mm、depth1mm的反力N/能量Nmm，形态和横轴U映射0.6。CSV另有条件式打印材料场缩放，不作为新打印动态仿真，不用于正文混合。没有生成条件打印KE，以免混淆时间/速度相似律。

最重要限制：My是上下反射，不禁止横向弯曲。破My允许混合，不保证提前/更多snap或确定左右方向。初态K不是有限U失稳证据；finite-U稳定性所需完整接触配对/乘子、一致切线、自由残差未保存。SE下降不是势垒，记录能量通道存在未闭合余额。uniform15未在本批打印。
