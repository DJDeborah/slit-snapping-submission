# 三缝 8 组完整记录：开口顺序与快速事件分别登记

本包读取 `D:\slide summer\raw vedio 3 slits\1.mp4` 至 `8.mp4`，保留全部原始材料。`CASE_RESULTS.json` 使用总归档的 canonical case ID `3slit_1` 至 `3slit_8`；可以直接汇入 50 组总表。

S1 为安装后最下方 slit，S2 为中间，S3 为最上方。历史画点 P1/P2/P3 从上到下，因此 S1=P3、S2=P2、S3=P1。历史名称 RRR/RLR/RLL/RRL 原样保留，另列实际口部朝向和模型登记，避免把旧名称直接当作实体 CAD。

| 原视频 | 历史名称/边界 | 完整可见开口顺序 | 快速 slit 事件 | 最后可见状态 |
|---|---|---|---|---|
| 1 | RRR / TcBr | S1 主开口，保持至结尾 | S1 附近 f285 快速重分配，与力下降关联 | 100 |
| 2 | RRR / TrBc | S3 主开口，保持至结尾 | 未分辨出有限快速 snap | 001 |
| 3 | RLR / TcBr | S2 主开口，保持至结尾 | 连续增长，未分辨出有限快速 snap | 010 |
| 4 | RLR / TrBc | S3 主开口，保持至结尾 | 连续增长，未分辨出有限快速 snap | 001 |
| 5 | RLL / TcBr | S2 主开口，保持至结尾 | 连续增长，未分辨出有限快速 snap | 010 |
| 6 | RLL / TrBc | S3 主开口 → 较晚 S1 小开口 | 次开口逐渐发展，未分辨出第二次 snap | 101 |
| 7 | RRL / TcBr | 早期 S2/S3 微小变化次序未定；后期 S3 明显主开口 | 未分辨出有限快速 snap | 0?1 |
| 8 | RRL / TrBc | S3 主开口 → 较晚 S1 小开口 | 次开口逐渐发展，未分辨出第二次 snap | 101 |

这 8 份完整电影未观察到已展开 slit 的明确再闭合。0/1/? 从下到上记录可见开口：0 为相对初始 kerf 未明显展开，1 为可见展开，? 为未分辨。它们不是接触 active set，也不表示不同 slit 的开口幅值相等。视频 6/8 的 S1 明显小于 S3；视频 7 不强行画成 S2→S3。

## 原图复核和全帧光学量

`evidence/3slit_i_full_overview.png` 含初始、加载全过程、末帧。`mouth_review.png` 从所有 slit 的实际画点附近同时显示左右唇口。`event_mouths.png` 进一步给出局部事件与次开口原图，采用 nearest-neighbour 展示原像素，无生成图像或平滑处理。

全部 24 张最终图谱现已直接使用从原 MP4 首帧逐帧 `cap.read()` 解码保存的 PNG。追加审查发现，211 次旧式随机 seek 与顺序解码比较中只有 75 次原像素完全相同；这种像素差异本身不确定时间偏移量。因此保留原审查数据，同时重生成所有最终证据并复核序列，避免依赖 seek 返回的帧索引。`DECODE_FRAME_TIMING_AUDIT.csv` 保存比较，`sequential_frame_cache/` 保存 152 张原生目标帧，`SEQUENTIAL_EVIDENCE_QA.json` 保存新图谱哈希与复核结论。全帧 probe 从一开始就采用顺序读取，其阈值时间未更改。

对 9,759 个原生帧均运行了三条 slit × 左右两侧 × 三个灰度阈值的光学 probe，共 175,662 行，保存在 `APERTURE_PROBE_HISTORY.csv`。历史 raw mouth words 从上到下为 LRL、LRL、LLL、LLL、LLR、LLR、LRR、LRR；必须按实际口部侧使用 probe。非口部侧的像素变化不列为该 slit 的开口。

Probe 取画点上下各 10 pixel 的白色轮廓，在相应外侧轮廓内移 3 pixel，三像素宽竖直灰度剖面必须同时含暗段和上下白色材料。灰度 <90、相对前 18 帧基线暗段增量 ≥2 pixel、持续 6 个原生帧为名义光学跨阈值。70/90/110 灰度和 1/2/3 pixel 阈值全部保留在 `APERTURE_PROBE_SENSITIVITY.csv`。名义主开口跨阈值帧分别为 322、112、275、42、147、100、600、69。

这些帧只规定一个可复现的投影分辨标准，往往晚于肉眼可见的小幅开启，尤其晚于视频 1 的快速重分配；不能直接报成接触释放载荷、实际法向 gap 或失稳载荷。视频 6 的 S1 在 f360–600 从边缘/微小变化转为可见小开口，名义 2px probe 要到 f890 才通过。视频 8 的 S1 在相同原图窗口可见微小分离，但该 contour probe 一直不通过，故其次开口使用原图、medium confidence 和宽帧区间，不制造精确数值。

## 开口和 snapping 分开

视频 1 的已归档主要快速候选为 f285、9.50s、U=2.935mm，0.2s 平移去除后内部画点增量 1.728mm，力窗口下降为峰值的 19.397%。原图 f278–300 同时显示明显下部形态/口部重分配，因此保留为 S1 快速事件。之后 f322 的光学跨阈值是同一开口的分辨确认，不重复统计第二次 snap。

其他记录的口部逐渐增长。速度峰值、力峰值或平滑峰后下降用于查找窗口，不能单独升格为有限快速 snap。上述结论是原视频有限分辨率下的事件分类；未测实验 Hessian 或准静态临界载荷。

所有事件都给出原生 frame/time。机器 U 取既有实际配对的 physical-track 表，不再次乘 0.8。视频 2 机器同步使用条件恢复：假定第一次可见停止 36.643s 是 36s 机器记录结束，第一次 onset 0.643s。40.629s 后电影有继续加载而无已登记的对应机器记录，故后段 U 保持 null。

## FEM 和 ROM 的对应层次

`N3_FEM_REGISTRATION_AND_SEQUENCE.json` 和每条 case 的 `matchesFEM` 同时保留四个层次：

1. 历史同名原生 FEM：读取现存完成的 8 个 ODB；同名对应已被初始几何复核替代，不能再直接当作最新实验匹配。
2. 最新初始图像支持的全试样 180° 登记假设：raw→native 为 `[4,3,2,1,8,7,6,5]`，S1/S3 对调，采用相反 BC 的源模型，并保留相同原生材料、速率和坐标。原生 pair-distance 增量 ≥0.25 native mm、3 个场帧为归档事件量。这是既有动力学轨迹的条件登记，不是新慢速实际尺寸 FEM。
3. `REGISTERED_FIXED_ETA_ALL8.json` 的同一冻结参数完整 ROM 分支：0.5mm 主开口位置匹配 1–6/8，但小阈值顺序与主阈值顺序可不同；3/5/6 的有限 jump 类型与平滑实验仍有残差。内部模型证书不移植成实验失稳证书。
4. 已实际完成的短程新 Explicit 对照：只有视频 3 相关的 native 控制、registered half-shoulder、stem-only 三个完成作业列入；保留未通过的速率/惯性限制。2s 加速到物理 4mm 的这些结果不等于完整 12mm 实验验证。旧 V=0 三组解析诊断另外保留其历史登记身份。

登记后的归档 FEM 原生顺序为 1:S1、2:S3、3:S2、4:S3、5:S2、6:S3→S1、8:S3→S1。第 7 组 pair-distance 的晚期小阈值事件有负 opening angle、末态 CCC，不能解释实验后期清晰的 S3 主开口。这是需要保留的失败。视频 6/8 的归档 FEM 次开口时机也比原图出现可见小开口早，故仅是口部身份/相对次序的条件比较。

另一任务的 `Three_Single_First_Configurations_CN.html` 是三套设计配置的解析+新 FEM 研究，并非三份新增实验；本包读取其实际节点、端刚度、法向/pair gap、竞争阈值和采样限制，用以保持机制定义一致，不把其设计结果加入实验记录。

## 文件与复现

`CASE_RESULTS.json` 为完整 8 组机器可读记录，`N3_SEQUENCE_SUMMARY.csv` 为总表，`N3_EVENTS.csv` 给出每个声明事件/确认窗口。`N3_SEQUENCE_SUMMARY.png/.pdf` 将开口量的分辨区间、次开口和视频 1 快速事件分开显示。`N3_DELIVERY_QA.json` 登记全部源视频、现存 ODB 和证据文件存在性。

依次运行 `audit_decode_timing.py`（生成顺序解码缓存）、`prepare_review.py`、`probe_apertures.py`、`focus_review.py` 和 `build_deliverables.py`。本轮环境为 `E:\anaconda\python.exe`，OpenCV 4.8.1，Pandas、NumPy、Matplotlib。所有脚本只读取历史原材料并写入本 N3 文件夹，没有启动新 Abaqus 作业。
