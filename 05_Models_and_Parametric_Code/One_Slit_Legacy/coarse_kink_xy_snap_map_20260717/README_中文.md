# 折角坐标 (xₖ,yₖ) 的粗网格 slit-snapping 相图

## 本图是什么

这是一个 **primitive analytical map**，不是逐点 Abaqus 相图。固定左侧 slit、frame width、slit depth/gap/tip radius、材料与加载历史，只改变物理折角坐标 `(xₖ,yₖ)`：

- `xₖ = -10 … +10 mm`，间隔 2.5 mm；
- `yₖ = -20 … +20 mm`，间隔 5 mm；
- 额外加入 `yₖ=+24.5 mm`，覆盖已验证的几何上限附近；
- 总计 9×10 = 90 个解析 continuation 点；
- 以 `εmax=0.08` 为加载窗口。

二值定义：reachable closed path 在 ε≤0.08 内穿过 `gθ=0` 并进入 analytical open branch，则标为 snap/open；否则标为 closed。

## 物理坐标约定

横轴直接使用 FE 图中的 physical kink x：

`reduced l_x = -xₖ / 50 mm`

所以：

- `xₖ<0`：折角向左，靠近左侧 slit；
- `xₖ>0`：折角向右，远离左侧 slit；
- `xₖ=0`：无横向预倾偏置，continuation 跟随哪一个侧向 branch 会对初值和微小 imperfection 敏感。因此代码主动不将这一列归入 open 或 closed，而标为 **unclassified centered reference**。这是分类约定，不是第三种物理相。

## 粗网格结果

除顶部极限附近外，primitive analytical boundary 基本由 x 控制：

| 区域 | 解析结果，ε≤0.08 |
|---|---|
| `xₖ=-10,-7.5,-5,-2.5 mm` | reachable open branch |
| `xₖ=+2.5,+5,+7.5,+10 mm` | stays closed |
| `xₖ=0` | unclassified centered reference; branch-selection sensitive |

在 `yₖ=+24.5 mm` 顶部附近，opening 区缩小：

| xₖ (mm) | 解析 switch ε | primitive classification |
|---:|---:|---|
| -10.0 | 0.02213 | snap/open |
| -7.5 | 0.05211 | snap/open |
| -5.0 | 0.07889 | snap/open，接近加载上限 |
| -2.5 | 无 | closed |
| >0 | 无 | closed |
| =0 | 不作二值判定 | centered reference; branch-selection sensitive |

因此这个 coarse map 已经给出一个清楚的第一版趋势：**左侧 slit 下，折角向左是 opening/snap-capable 区，折角向右是 closed 区；上移到接近端部时，opening 区向更负的 x 收缩。**

## Abaqus anchors 告诉我们的修正

图上叠加了六个客观 Abaqus 点：

- `(-4.374,+5)` 与 `(-4.374,+10)`：tip re-opens，和解析 open 区一致；
- `(+4.374,+5)` 与 `(+4.374,+10)`：closed，和解析 closed 区一致；
- `(-4.374,+22.5)`：只有 mouth 0.014D 局部 flare，tip closed；
- `(-4.374,+24.5)`：15 对 straight-lip 节点全部闭合。

最后两个高-y FE 点落在 coarse analytical open cell 内，说明 reduced θ 在高不对称/短上段区域会把 mouth 局部变形或解析 open branch 误读成完整 slit snapping。**所以这张图适合决定下一轮 sampling，不适合直接作为最终 FE phase boundary。**

## 下一轮最值得细化的位置

建议只细化目前边界和 FE mismatch 所在的子域：

- `xₖ ∈ [-7.5,-2.5] mm`；
- `yₖ ∈ [15,24.5] mm`；
- primitive refinement 可取 `Δx=1.25 mm, Δy=2.5 mm`；
- Abaqus 优先取 `xₖ≈-4.37 mm` 上的 y=15、17.5、20、22.5、24.5 mm，以及 y=22.5/24.5 上的 x 扫描。

这样可以用较少的新 FE jobs 把“完整 snap / mouth-only flare / fully closed”三分类边界分开。

## 文件

- `figures/00_coarse_kink_xy_snap_binary_map.png`：二值图与 switch-strain colormap。
- `tables/coarse_kink_xy_snap_map.csv`：90 个网格点的全部结果。
- `tables/coarse_snap_region_by_y.csv`：每个 y 截面的 snap x 区间。
- `tables/FE_anchor_points.csv`：已叠加的 Abaqus anchors。
- `tables/map_configuration.json`：网格、加载与固定参数。
