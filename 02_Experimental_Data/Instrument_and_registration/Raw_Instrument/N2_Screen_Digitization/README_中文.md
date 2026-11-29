# Asymmetric mixed-BC F–δ 匹配交付

## 已完成

- 四条试验曲线统一截取到 0–15 mm，并按组号/视频/几何映射为：1 RR TrBc、2 RL TcBr、3 RR TcBr、4 RL TrBc。
- 截图曲线完成中心线数字化和保形平滑；Abaqus Explicit 反力完成稳健平滑。
- 四个算例共同使用一组位移比例和一组力比例；没有逐例拟合。
- 输出论文风格的实验总图、2×2 Abaqus 对比图、PDF 矢量图、可复算工作簿、CSV、图注和正文分析。

## 重要数据限制

本次 asymmetric experiment 文件夹中只有四段 MP4，没有新批次试验机原始 CSV/XLSX。当前实验 F–δ 数据来自所提供截图的数字化，因此属于可追溯的暂定数据。正式论文归档前，应把 `Digitized_Experiment` 替换成试验机原始导出后重跑。

## 主要结论

- RR：交换上下 clamp/hinge 后，峰值由 4.15 N 提高到 15.60 N，并由稳定低平台转变为突跳式卸载。
- RL：交换边界后，峰值由 3.90 N 提高到 14.55 N，并由柔顺支路转变为高载荷渐进软化支路。
- RR TcBr 匹配最好：RMSE 0.404 N，0–15 mm 做功误差约 2.0%。
- RR TrBc 的终态低载荷平台得到复现，但峰值和突降锐度被低估。
- RL TrBc 的后峰软化没有被当前模型复现，是后续局部 slit/contact compliance 和材料本构校准的重点。

## 文件索引

- `Fig1_experimental_force_displacement.png/pdf`：四条平滑试验曲线。
- `Fig2_experiment_vs_abaqus_force_matching.png/pdf`：四算例试验–Abaqus 对比。
- `asymmetric_BC_force_displacement_matching_20260804.xlsx`：8 个 sheet 的可复算工作簿。
- `matched_curves_0_to_15mm.csv`：统一网格上的试验与 Abaqus 曲线。
- `screenshot_digitized_control_points.csv`：截图数字化控制点。
- `abaqus_smoothed_force_raw_scale.csv`：Abaqus 原始与平滑反力。
- `matching_metrics.csv`、`matching_audit.json`：匹配参数与误差审计。
- `MANUSCRIPT_CAPTIONS_AND_ANALYSIS_EN.md`：可直接贴入英文稿的图注与正文。
- `FIGURE_CAPTION_AND_ANALYSIS_中文.md`：中文核对稿。
