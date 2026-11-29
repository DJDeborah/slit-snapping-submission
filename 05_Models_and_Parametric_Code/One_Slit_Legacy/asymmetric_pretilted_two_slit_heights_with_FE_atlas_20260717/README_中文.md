# 非对称预倾斜单 slit：两个上移高度的分岔图与 Abaqus 叠加

## 完成内容

在原来的 `y=+5 mm=0.05L` 非对称 slit 基础上，又建立并完整复算了
`y=+10 mm=0.10L` 的模型。两种高度都包括 opening-favoured 和
reverse-control 两个预倾斜方向。

- 总高 `L=100 mm`，恒定法向宽度 `W=12.5 mm`。
- `+5 mm`：上下跨度 `55/45 mm`。
- `+10 mm`：上下跨度 `60/40 mm`。
- 水平折角幅值、slit 深度/间隙/圆端、材料、网格尺度、接触、质量缩放和
  24 s 循环压缩协议均保持不变。
- 沿用 symmetric calibration 的全部刚度，没有针对任何新 FE 曲线重新拟合。

## Abaqus 是否和 bifurcation map 对上

Abaqus loading/unloading 已经直接画在完整三坐标 root atlas 上，而不是另画一张
不含分支的比较图。图中同时保留：

- 筛选前的全部平衡根；
- 稳定且满足 unilateral admissibility 的 closed/open 根；
- 从初始状态继续得到的解析可达路径；
- Abaqus loading 和 unloading；
- 解析 `g_theta=0` 与 FE `opening/slit_depth>0.05` 的事件线。

事件匹配结果：

| slit/kink 高度 | opening-favoured 解析 | opening-favoured FE | 相对误差 | reverse-control |
|---:|---:|---:|---:|---|
| `+5 mm` | `0.04024795` | `0.03990227` | `0.87%` | 解析与 FE 均不打开 |
| `+10 mm` | `0.04437965` | `0.04555809` | `2.59%` | 解析与 FE 均不打开 |

因此，slit 从 `+5 mm` 再上移到 `+10 mm` 后，开口事件确实推迟：解析预测
`+0.00413170` strain，FE 测得 `+0.00565582` strain。两个高度的分支选择、
临界事件和反向不打开结论一致。

## 路径幅值与准静态审计

- `+10 mm` opening-favoured：`u` RMSE `0.02373`，`v` RMSE `0.00207`，
  开口后 `theta` 对 FE opening/depth proxy 的 RMSE `0.01212`。
- `+10 mm` reverse-control：`u` RMSE `0.01199`，`v` RMSE `0.00319`。
- `+10 mm` opening/reverse 最大 `KE/IE` 分别为 `6.5e-5` 和 `5.3e-4`。
- `+10 mm` reverse-control 最大正 opening/depth 仅 `1.03e-6`，远低于 `0.05`。

解析 `theta` 与 FE opening/depth 是不同的广义量，所以事件线匹配比逐点幅值匹配
更严格可解释；尽管如此，三个坐标的 FE 曲线都落在正确的可达分支附近。

## 主要文件

- `COMPLETE_DERIVATION_中文.md`：主推导；优先沿用前期文档的 `P_i,R_i,S_i`、
  `q=(x,y,Theta)^T`、`X_i,Y_i,r_i,beta_i,a_i`、`U_l,U_alpha,U_theta` 和
  `c_Theta` notation；
- `COMPLETE_DERIVATION_中文.tex`：对应的 UTF-8、`ctexart` 独立 LaTeX 文档；
- `COMPLETE_DERIVATION_CODE_NOTATION_ARCHIVE_中文.*`：改 notation 前的代码符号版本；
- `harmonize_previous_notation.py`：可复现的 notation 重写；
- `verify_previous_notation_mapping.py`：验证换符号前后能量、梯度和 Hessian 等价；
- `tables/previous_notation_crosswalk.csv`：前期 notation 与代码变量逐项映射；
- `tables/previous_notation_mapping_audit.csv`：7 个状态的数值等价核验；
- `THETA12_VS_THETA3_EXAMPLE_中文.md`：同一参数下，旧 `theta_1,theta_2+g=0`
  formulation 与当前三变量 formulation 的分岔图差异；
- `figures/05_theta12_vs_theta3_bifurcation_example.png`：opening、水平路径、竖向重分配和
  opening partition 四联对照图；
- `compare_theta12_vs_theta3_bifurcation.py`：上述 comparison 的可复现计算；
- `generate_latex_derivation.py`：从 Markdown 可复现生成 LaTeX；
- `LATEX_STATIC_AUDIT.txt`：22 节、11 个子节、189 个公式块、3 个长表的结构审计；
- `OVERLEAF_COMPILE.md`：Overleaf 的 XeLaTeX 设置与 pdfLaTeX 自动回退说明；
- `tables/complete_geometry_points_all_cases.csv`：四个 case 的全部 96 个命名点坐标；
- `tables/complete_segment_angle_variables_all_cases.csv`：每段切向、法向、长度和角度；
- `tables/closed_form_derivative_audit.csv`：闭式导数与代码中心差分逐项核验；
- `figures/01_yplus05_bifurcation_map_with_Abaqus.png`
- `figures/02_yplus10_bifurcation_map_with_Abaqus.png`
- `figures/03_two_height_opening_event_comparison.png`
- `figures/04_yplus10_FE_deformed_stress_snapshots.png`
- `tables/two_height_analytical_FE_event_matching.csv`
- `tables/two_height_opening_event_shift.csv`
- `tables/two_height_path_shape_metrics.csv`
- `tables/two_height_all_equilibrium_roots.csv`（1326 个求得的平衡根）
- `runs/`：两种高度、两种方向的 `.inp`、`.cae`、`.odb` 和 timeseries
- `REPRODUCE.md`：复现命令

Reverse-control 的 atlas 中虽然存在较高应变处的离散稳定 open roots，但它们与
松弛初态的主动集 continuation 不连通；黑色解析可达路径和 Abaqus 路径都保持在
closed branch。这一区分避免把“存在数学根”误判成“实际加载会到达该根”。
