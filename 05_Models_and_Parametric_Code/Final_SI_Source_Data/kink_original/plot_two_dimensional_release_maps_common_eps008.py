"""Publication-style two-dimensional contact-release maps at one common horizon.

Both panels answer the same loading question: what happens by eps_max = 0.08?
The 40% analytical continuation is intentionally excluded from the main figure.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


DATA_ROOT = Path(
    r"H:\OneDriveTemp\D2\Research\slide6\slit snapping writing\Data and codes\Si"
    r"\coarse_kink_xy_snap_map_20260717"
)
ROOT = Path(__file__).resolve().parent
TAB = DATA_ROOT / "tables"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

# ==================== EDIT PLOTTING STYLE HERE =============================
FONT = "Arial"                 # Font family / 字体
AXIS_FS = 17                   # Axis labels and ticks / 坐标字体
TITLE_FS = 18                  # Panel titles / 子图标题
SUPER_TITLE_FS = 21            # Figure title / 总标题
PANEL_FS = 24                  # Panel labels a,b / 面板标签
LEGEND_FS = 10.5               # Legend / 图例
ANNOTATION_FS = 11.5           # Direct labels / 图内标注
AXIS_LW = 1.4                  # Axis width / 坐标轴线宽
CONTOUR_LW = 1.65              # Contour width / 等值线线宽

EPS_MAX = 0.08                 # COMMON LOADING HORIZON / 两图共同加载上限

INK = "#151515"
GRID = "#B8B8B8"
RELEASE = "#3D78B8"
CLOSED_WINDOW = "#E7E5E1"
UNCLASSIFIED = "#FAF6EA"
FE_OPEN = "#2474B5"
FE_PARTIAL = "#DF8A2E"
FE_CLOSED = "#B23A33"

# New gradient: midnight -> Atlantic blue -> sage teal -> sand gold.
SWITCH_CMAP = LinearSegmentedColormap.from_list(
    "midnight_sage_gold",
    ["#101B3D", "#244F78", "#3D7F98", "#65A9A3", "#BCD4AF", "#EAC16A"],
    N=256,
)

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": [FONT, "DejaVu Sans"],
        "font.size": AXIS_FS,
        "axes.labelsize": AXIS_FS,
        "axes.labelweight": "bold",
        "axes.titlesize": TITLE_FS,
        "axes.titleweight": "bold",
        "axes.linewidth": AXIS_LW,
        "xtick.labelsize": AXIS_FS - 1,
        "ytick.labelsize": AXIS_FS - 1,
        "xtick.major.width": AXIS_LW,
        "ytick.major.width": AXIS_LW,
        "xtick.major.size": 6,
        "ytick.major.size": 6,
        "legend.fontsize": LEGEND_FS,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def cell_edges(values):
    values = np.asarray(values, dtype=float)
    mids = 0.5 * (values[:-1] + values[1:])
    return np.r_[
        values[0] - (mids[0] - values[0]),
        mids,
        values[-1] + (values[-1] - mids[-1]),
    ]


audit = pd.read_csv(TAB / "analytical_switch_horizon_audit_to_40pct.csv")
fe = pd.read_csv(TAB / "FE_anchor_traceability.csv")
x = np.sort(audit.physical_kink_x_mm.unique())
y = np.sort(audit.physical_kink_y_mm.unique())

# 0: release by the common horizon; 1: no release within that same horizon;
# 2: x_k = 0 is a centered reference for which branch selection is undefined.
release_by_horizon = (
    np.isfinite(audit.analytical_switch_epsilon)
    & (audit.analytical_switch_epsilon <= EPS_MAX + 1e-12)
)
class_code = np.where(release_by_horizon, 0.0, 1.0)
class_code[np.isclose(audit.physical_kink_x_mm, 0.0)] = 2.0
class_grid = (
    audit.assign(code=class_code)
    .pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="code")
    .reindex(index=y, columns=x)
    .to_numpy(float)
)

switch_grid = (
    audit.pivot(
        index="physical_kink_y_mm",
        columns="physical_kink_x_mm",
        values="analytical_switch_epsilon",
    )
    .reindex(index=y, columns=x)
    .to_numpy(float)
)
switch_within_horizon = np.ma.masked_where(
    (~np.isfinite(switch_grid)) | (switch_grid > EPS_MAX + 1e-12), switch_grid
)

fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.1))
fig.subplots_adjust(left=0.075, right=0.93, bottom=0.22, top=0.86, wspace=0.28)
fig.suptitle(
    r"Directional and positional control of unilateral slit release "
    r"($\varepsilon_{\max}=0.08$)",
    fontsize=SUPER_TITLE_FS,
    fontweight="bold",
    y=0.965,
)

# ---- a. categorical accessibility at eps_max = 0.08 ----------------------
ax = axes[0]
cat_cmap = ListedColormap([RELEASE, CLOSED_WINDOW, UNCLASSIFIED])
ax.pcolormesh(
    cell_edges(x),
    cell_edges(y),
    class_grid,
    cmap=cat_cmap,
    vmin=-0.5,
    vmax=2.5,
    shading="flat",
)
ax.axvline(0, color=INK, lw=1.35, ls="--")
ax.axhline(0, color=GRID, lw=0.8)
ax.text(
    -7.0,
    -17.8,
    "closed path loses\nunilateral admissibility",
    color="white",
    fontweight="bold",
    fontsize=ANNOTATION_FS,
    ha="center",
)
ax.text(
    5.2,
    -17.8,
    "closed within the\ncommon loading window",
    color=INK,
    fontweight="bold",
    fontsize=ANNOTATION_FS,
    ha="center",
)
ax.text(
    0.0,
    19.0,
    "centered\nreference",
    ha="center",
    va="center",
    rotation=90,
    fontsize=ANNOTATION_FS - 1,
    fontweight="bold",
)
ax.set_title(r"Closed-path accessibility by $\varepsilon=0.08$", pad=12)

# ---- b. continuous switch strain, clipped to the SAME horizon ------------
ax2 = axes[1]
base_cmap = ListedColormap([CLOSED_WINDOW, CLOSED_WINDOW, UNCLASSIFIED])
ax2.pcolormesh(
    cell_edges(x),
    cell_edges(y),
    class_grid,
    cmap=base_cmap,
    vmin=-0.5,
    vmax=2.5,
    shading="flat",
)
mesh = ax2.pcolormesh(
    cell_edges(x),
    cell_edges(y),
    switch_within_horizon,
    cmap=SWITCH_CMAP,
    norm=Normalize(0.0, EPS_MAX),
    shading="flat",
)
contour_levels = [0.02, 0.04, 0.06, 0.08]
cs = ax2.contour(
    x,
    y,
    switch_within_horizon,
    levels=contour_levels,
    colors=INK,
    linewidths=CONTOUR_LW,
)
ax2.clabel(cs, fmt=lambda value: f"{value:.02f}", inline=True, fontsize=11, colors=INK)
ax2.axvline(0, color=INK, lw=1.35, ls="--")
ax2.axhline(0, color=GRID, lw=0.8)
ax2.text(
    5.25,
    -17.8,
    "no analytical release\nwithin the common window",
    color=INK,
    fontweight="bold",
    fontsize=ANNOTATION_FS,
    ha="center",
)
ax2.set_title(r"Analytical contact-release strain within $\varepsilon\leq0.08$", pad=12)

# Abaqus markers are overlaid identically on both maps.
for current_ax in axes:
    for row in fe.itertuples(index=False):
        if row.objective_FE_outcome == "tip_reopens":
            marker, color, size = "*", FE_OPEN, 230
        elif "mouth_flares" in row.objective_FE_outcome:
            marker, color, size = "^", FE_PARTIAL, 145
        else:
            marker, color, size = "X", FE_CLOSED, 125
        current_ax.scatter(
            row.physical_kink_x_mm,
            row.physical_kink_y_mm,
            marker=marker,
            s=size,
            color=color,
            edgecolor="white",
            linewidth=1.2,
            zorder=6,
        )
        dy = -2.2 if row.FE_ID == "F3" else 1.25
        if row.FE_ID == "F4":
            dy = 1.0
        current_ax.text(
            row.physical_kink_x_mm + 0.35,
            row.physical_kink_y_mm + dy,
            row.FE_ID,
            fontsize=12,
            fontweight="bold",
            color=INK,
            zorder=7,
        )
    current_ax.set_xlim(-11.25, 11.25)
    current_ax.set_ylim(-22.25, 26.75)
    current_ax.set_xlabel(r"Physical kink coordinate $x_k$ (mm)")
    current_ax.set_ylabel(r"Physical kink/slit coordinate $y_k$ (mm)")
    current_ax.tick_params(direction="out", top=True, right=True)

for current_ax, panel in zip(axes, "ab"):
    current_ax.text(
        -0.14,
        1.10,
        panel,
        transform=current_ax.transAxes,
        fontsize=PANEL_FS,
        fontweight="bold",
        va="top",
    )

cb = fig.colorbar(mesh, ax=ax2, fraction=0.046, pad=0.025)
cb.set_label(r"Analytical release strain $\varepsilon_{sw}$", fontweight="bold")
cb.set_ticks([0.00, 0.02, 0.04, 0.06, 0.08])
cb.ax.tick_params(width=AXIS_LW, length=5)

cat_legend = [
    Patch(facecolor=RELEASE, label=r"analytical release by $\varepsilon=0.08$"),
    Patch(
        facecolor=CLOSED_WINDOW,
        edgecolor="#AAA7A1",
        label=r"no analytical release within $\varepsilon\leq0.08$",
    ),
    Patch(
        facecolor=UNCLASSIFIED,
        edgecolor="#AAA7A1",
        label=r"$x_k=0$ centered reference",
    ),
]
fe_legend = [
    Line2D(
        [0],
        [0],
        marker="*",
        color="none",
        markerfacecolor=FE_OPEN,
        markeredgecolor="white",
        markersize=14,
        label="FE tip reopens",
    ),
    Line2D(
        [0],
        [0],
        marker="^",
        color="none",
        markerfacecolor=FE_PARTIAL,
        markeredgecolor="white",
        markersize=10,
        label="FE mouth flare; tip closed",
    ),
    Line2D(
        [0],
        [0],
        marker="X",
        color="none",
        markerfacecolor=FE_CLOSED,
        markeredgecolor="white",
        markersize=10,
        label="FE closed through 8%",
    ),
]
fig.legend(
    handles=cat_legend + fe_legend,
    loc="lower center",
    bbox_to_anchor=(0.50, 0.045),
    ncol=3,
    frameon=False,
    columnspacing=1.3,
    handlelength=1.5,
)
fig.text(
    0.5,
    0.015,
    r"All cells use the same loading horizon $\varepsilon_{\max}=0.08$; "
    "cells and contours are reduced-model results, and only F1-F6 are Abaqus.",
    ha="center",
    va="bottom",
    fontsize=11,
    color=INK,
)

out_png = FIG / "02_two_dimensional_release_maps_common_eps008.png"
out_pdf = FIG / "02_two_dimensional_release_maps_common_eps008.pdf"
fig.savefig(out_png, dpi=400, facecolor="white")
fig.savefig(out_pdf, facecolor="white")
print(out_png)
print(out_pdf)
