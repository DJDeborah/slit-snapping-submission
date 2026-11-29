# 非对称预倾斜单裂隙：校准迁移、分岔图、Abaqus 验证与匹配

## 结论

这次把原来位于 `y=0` 的中间折角和 slit 上移到 `y=+5 mm=0.05L`。总高仍为 `L=100 mm`，所以上下跨度从 `50/50 mm` 变成 `55/45 mm`。水平折角幅值、恒定法向宽度、slit 尺寸、材料、网格、接触和循环压缩协议全部保持不变。

严格的非对称解析模型使用三个坐标：

`q=[u,v,theta]`

- `u`：折角/slit 的横向坐标；
- `v`：相对于仿射 55/45 分配的竖向重分配；
- `theta>=0`：单边约束的总开口角。

没有重新拟合任何刚度，沿用 symmetric FE 独立标定得到的：

- `ks=1`
- `lH=0.1894283011561008`
- `kappa_alpha=0.04366321288248944`
- `kappa_theta=0.016070754369099924`

主要结果：

- opening-favoured 解析开口事件：`epsilon_o=0.04024795`；
- opening-favoured Abaqus developed-opening (`opening/slit_depth>0.05`)：`epsilon_o_FE=0.03990227`；
- 绝对误差：`0.00034568`；相对误差：`0.87%`；
- reverse-control 解析可达路径不打开；Abaqus 最大开口比仅 `9.42e-7`；
- 新非对称 FE 相比旧 symmetric-pretilt FE 的开口推迟 `+0.00108025` strain；
- `KE/IE` 最大值为 `1.59e-4` 和 `3.07e-4`，两组显式计算均满足准静态审计；
- 三坐标模型在最大压缩附近预测 `v*50=0.714 mm`，FE 测得相对仿射位置偏差 `0.679 mm`。

路径幅值误差单独报告：到 `epsilon=0.08`，opening-favoured / reverse-control 的横向 reduced-coordinate RMSE 分别为 `0.02344 / 0.00933`；开口后解析 `theta` 与 FE opening/depth proxy 的 RMSE 为 `0.03104`。事件匹配优于幅值匹配，而且 `theta` 与 opening/depth 并不是完全相同的观测量。

## 为什么不重新拟合三项刚度

预倾斜且上下不等长的构型是 imperfect system；原 symmetric specimen 中用于单独识别 `kappa_alpha` 的无偏 pitchfork 已经展开。用同一条 asymmetric FE 曲线重新拟合全部三个刚度会欠识别，并且把 verification 变成 self-fit。因此这里采用更严格的迁移验证：只改变 relaxed geometry，用 symmetric 独立标定的刚度预测 opening-favoured，再用 reverse-control 验证符号和不可达分支。

## 主要文件

- `RESULTS_SUMMARY.md`：完整英文结果与方法说明；
- `figures/03_asymmetric_bifurcation_root_atlas_free_vertical.png`：三坐标完整 root atlas；
- `figures/05_asymmetric_analytical_vs_FE_matching.png`：解析–FE 路径与事件匹配；
- `figures/07_FE_deformed_stress_snapshots.png`：两组峰值压缩 Abaqus 变形网格与 Mises 应力；
- `tables/analytical_FE_matching_summary.csv`：事件误差；
- `tables/analytical_FE_path_shape_metrics.csv`：路径幅值 RMSE；
- `tables/all_equilibrium_roots_free_vertical.csv`：过滤前全部求得的平衡根；
- `runs/`：Abaqus builder、`.inp`、`.odb`、提取脚本和 timeseries；
- `REPRODUCE.md`：复现命令；
- `PROVENANCE.md`：与旧 symmetric calibration、two-unit atlas 和后续 root-atlas 工作的来源链。
