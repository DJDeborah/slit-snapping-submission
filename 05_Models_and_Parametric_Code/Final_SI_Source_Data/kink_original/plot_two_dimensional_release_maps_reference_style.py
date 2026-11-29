"""Two genuinely two-dimensional kink-position maps in the requested style."""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
TAB = ROOT / "tables"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

# ==================== EDIT PLOTTING STYLE HERE =============================
FONT = "Arial"
AXIS_FS = 17
TITLE_FS = 18
PANEL_FS = 24
LEGEND_FS = 11
AXIS_LW = 1.4
CONTOUR_LW = 1.7

INK = "#151515"
GRID = "#B8B8B8"
OPEN_008 = "#3D78B8"
DELAYED = "#E6AF45"
NO_SWITCH = "#E7E5E1"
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
    return np.r_[values[0] - (mids[0] - values[0]), mids,
                 values[-1] + (values[-1] - mids[-1])]


audit = pd.read_csv(TAB / "analytical_switch_horizon_audit_to_40pct.csv")
fe = pd.read_csv(TAB / "FE_anchor_traceability.csv")
x = np.sort(audit.physical_kink_x_mm.unique())
y = np.sort(audit.physical_kink_y_mm.unique())

classes = {
    "release_within_FE_window_le_0p08": 0,
    "release_only_in_analytical_extrapolation_0p08_to_0p40": 1,
    "no_analytical_release_found_through_0p40": 2,
    "centered_reference_unclassified": 3,
}
class_grid = (
    audit.assign(code=audit.horizon_class.map(classes))
    .pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="code")
    .reindex(index=y, columns=x)
    .to_numpy(float)
)
switch_grid = (
    audit.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="analytical_switch_epsilon")
    .reindex(index=y, columns=x)
    .to_numpy(float)
)

fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.1))
fig.subplots_adjust(left=0.075, right=0.93, bottom=0.22, top=0.86, wspace=0.28)
fig.suptitle(
    "Directional and positional control of unilateral slit release",
    fontsize=21,
    fontweight="bold",
    y=0.965,
)

# ---- a. finite-horizon categorical map -----------------------------------
ax = axes[0]
cat_cmap = ListedColormap([OPEN_008, DELAYED, NO_SWITCH, UNCLASSIFIED])
ax.pcolormesh(
    cell_edges(x), cell_edges(y), class_grid,
    cmap=cat_cmap, vmin=-0.5, vmax=3.5, shading="flat",
)
ax.axvline(0, color=INK, lw=1.35, ls="--")
ax.axhline(0, color=GRID, lw=0.8)
ax.text(-10.5, -18.3, "release accessible\nwithin 8% strain", color="white", fontweight="bold")
ax.text(5.5, -18.3, "no release found\nto 40% strain", color=INK, fontweight="bold", ha="center")
ax.text(0.22, 25.4, r"$x_k=0$: unclassified", ha="left", va="top", fontsize=12, fontweight="bold")
ax.set_title("Finite-horizon release accessibility", pad=12)

# ---- b. continuous 2D analytical switch-strain map -----------------------
ax2 = axes[1]
ax2.set_facecolor(NO_SWITCH)
masked = np.ma.masked_invalid(switch_grid)
mesh = ax2.pcolormesh(
    cell_edges(x), cell_edges(y), masked,
    cmap=SWITCH_CMAP, norm=Normalize(0.0, 0.11), shading="flat",
)
contour_levels = [0.02, 0.04, 0.06, 0.08, 0.10]
cs = ax2.contour(x, y, masked, levels=contour_levels, colors=INK, linewidths=CONTOUR_LW)
ax2.clabel(cs, fmt=lambda value: f"{value:.02f}", inline=True, fontsize=11, colors=INK)
ax2.axvline(0, color=INK, lw=1.35, ls="--")
ax2.axhline(0, color=GRID, lw=0.8)
ax2.text(5.5, -18.3, "no release found\nto 40% strain", color=INK, fontweight="bold", ha="center")
ax2.set_title(r"Analytical contact-release strain $\varepsilon_{sw}$", pad=12)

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
            row.physical_kink_x_mm, row.physical_kink_y_mm,
            marker=marker, s=size, color=color, edgecolor="white",
            linewidth=1.2, zorder=6,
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

for ax, panel in zip(axes, "ab"):
    ax.text(
        -0.14, 1.10, panel,
        transform=ax.transAxes,
        fontsize=PANEL_FS,
        fontweight="bold",
        va="top",
    )

cb = fig.colorbar(mesh, ax=ax2, fraction=0.046, pad=0.025)
cb.set_label(r"Analytical release strain $\varepsilon_{sw}$", fontweight="bold")
cb.set_ticks([0.00, 0.02, 0.04, 0.06, 0.08, 0.10])
cb.ax.tick_params(width=AXIS_LW, length=5)

cat_legend = [
    Patch(facecolor=OPEN_008, label=r"release by $\varepsilon=0.08$"),
    Patch(facecolor=DELAYED, label=r"release only for $0.08<\varepsilon\leq0.40$"),
    Patch(facecolor=NO_SWITCH, edgecolor="#AAA7A1", label=r"no release found to $\varepsilon=0.40$"),
    Patch(facecolor=UNCLASSIFIED, edgecolor="#AAA7A1", label=r"$x_k=0$ unclassified"),
]
fe_legend = [
    Line2D([0], [0], marker="*", color="none", markerfacecolor=FE_OPEN,
           markeredgecolor="white", markersize=14, label="FE tip reopens"),
    Line2D([0], [0], marker="^", color="none", markerfacecolor=FE_PARTIAL,
           markeredgecolor="white", markersize=10, label="FE mouth flare; tip closed"),
    Line2D([0], [0], marker="X", color="none", markerfacecolor=FE_CLOSED,
           markeredgecolor="white", markersize=10, label="FE closed through 8%"),
]
fig.legend(
    handles=cat_legend + fe_legend,
    loc="lower center",
    bbox_to_anchor=(0.50, 0.045),
    ncol=4,
    frameon=False,
    columnspacing=1.3,
    handlelength=1.5,
)
fig.text(
    0.5, 0.015,
    "Cells and contours are reduced-model results; only F1-F6 are Abaqus simulations.",
    ha="center", va="bottom", fontsize=11, color=INK,
)

out_png = FIG / "02_two_dimensional_release_maps_reference_style.png"
out_pdf = FIG / "02_two_dimensional_release_maps_reference_style.pdf"
fig.savefig(out_png, dpi=400, facecolor="white")
fig.savefig(out_pdf, facecolor="white")
print(out_png)
print(out_pdf)
