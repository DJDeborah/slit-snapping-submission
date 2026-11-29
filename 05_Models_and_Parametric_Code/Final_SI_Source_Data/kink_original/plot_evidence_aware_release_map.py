"""Evidence-aware redesign of the kink-position/slit-release map.

The left panel deliberately reports the reduced active-set release criterion,
not objective slit-tip opening.  The right panel exposes where that analytical
proxy agrees with, and where it departs from, objective Abaqus lip kinematics.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
FIGURES.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# EDIT FIGURE STYLE HERE / 在这里改字体、字号、线宽和颜色
# ---------------------------------------------------------------------------
FONT_NAME = "Arial"
AXIS_FONT_SIZE = 12
TITLE_FONT_SIZE = 13
PANEL_FONT_SIZE = 18
LEGEND_FONT_SIZE = 9
LINE_WIDTH = 2.0

COLORS = {
    "release_fe": "#386CB0",       # blue: analytical release by epsilon=0.08
    "release_late": "#E5AC42",     # gold: analytical release only after 0.08
    "no_release_040": "#E8E6E2",   # warm gray: no analytical release to 0.40
    "unclassified": "#FAF5E8",     # pale cream: x_k=0 reference, not a phase
    "open_fe": "#1F78B4",
    "partial_fe": "#E18A2C",
    "closed_fe": "#B23A33",
    "ink": "#202020",
    "grid": "#B8B8B8",
}

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": [FONT_NAME, "DejaVu Sans"],
        "font.size": AXIS_FONT_SIZE,
        "axes.titlesize": TITLE_FONT_SIZE,
        "axes.titleweight": "bold",
        "axes.labelsize": AXIS_FONT_SIZE,
        "axes.labelweight": "bold",
        "axes.linewidth": 1.1,
        "xtick.labelsize": AXIS_FONT_SIZE - 1,
        "ytick.labelsize": AXIS_FONT_SIZE - 1,
        "legend.fontsize": LEGEND_FONT_SIZE,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def cell_edges(values):
    values = np.asarray(values, dtype=float)
    mids = 0.5 * (values[:-1] + values[1:])
    return np.r_[values[0] - (mids[0] - values[0]), mids,
                 values[-1] + (values[-1] - mids[-1])]


audit = pd.read_csv(TABLES / "analytical_switch_horizon_audit_to_40pct.csv")
fe = pd.read_csv(TABLES / "FE_anchor_traceability.csv")
height = pd.read_csv(
    Path(r"C:\Users\Dell\Documents\Codex\2026-07-17\nature-level\outputs")
    / "slit_upward_nonopening_transition_20260717"
    / "tables"
    / "analytical_upward_sweep.csv"
)

x_values = np.sort(audit["physical_kink_x_mm"].unique())
y_values = np.sort(audit["physical_kink_y_mm"].unique())

class_to_code = {
    "release_within_FE_window_le_0p08": 0,
    "release_only_in_analytical_extrapolation_0p08_to_0p40": 1,
    "no_analytical_release_found_through_0p40": 2,
    "centered_reference_unclassified": 3,
}
grid = (
    audit.assign(code=audit["horizon_class"].map(class_to_code))
    .pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="code")
    .reindex(index=y_values, columns=x_values)
    .to_numpy()
)

cmap = ListedColormap(
    [
        COLORS["release_fe"],
        COLORS["release_late"],
        COLORS["no_release_040"],
        COLORS["unclassified"],
    ]
)

fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(14.2, 6.6))
fig.subplots_adjust(left=0.075, right=0.985, top=0.84, bottom=0.29, wspace=0.30)
fig.suptitle(
    "Directional and positional gates for objective slit release",
    fontsize=16,
    fontweight="bold",
    y=0.97,
)

# Panel a: analytical evidence horizon.
ax_a.pcolormesh(
    cell_edges(x_values),
    cell_edges(y_values),
    grid,
    cmap=cmap,
    vmin=-0.5,
    vmax=3.5,
    shading="flat",
    edgecolors="none",
)
ax_a.axvline(0, color=COLORS["ink"], lw=1.2, ls="--")
ax_a.axhline(0, color=COLORS["grid"], lw=0.8)
ax_a.set_xlim(-11.25, 11.25)
ax_a.set_ylim(-22.25, 26.75)
ax_a.set_xlabel(r"Physical kink coordinate $x_k$ (mm)")
ax_a.set_ylabel(r"Physical kink/slit coordinate $y_k$ (mm)")
ax_a.set_title("Reduced active-set release horizon\n(not an objective opening map)", pad=11)
ax_a.text(
    -9.9,
    -18.0,
    "left-buckling branch\ncan reach release",
    color="white",
    weight="bold",
    va="bottom",
)
ax_a.text(
    2.1,
    -18.0,
    "no analytical release found\nthrough $\\varepsilon=0.40$",
    color=COLORS["ink"],
    weight="bold",
    va="bottom",
)
ax_a.text(
    0.12,
    25.5,
    "$x_k=0$: unclassified reference",
    fontsize=9,
    ha="left",
    va="top",
)

# Objective FE anchors are the only symbols on the map.
for row in fe.itertuples(index=False):
    outcome = row.objective_FE_outcome
    if outcome == "tip_reopens":
        marker, color, size = "*", COLORS["open_fe"], 165
    elif "mouth_flares" in outcome:
        marker, color, size = "^", COLORS["partial_fe"], 105
    else:
        marker, color, size = "X", COLORS["closed_fe"], 92
    ax_a.scatter(
        row.physical_kink_x_mm,
        row.physical_kink_y_mm,
        marker=marker,
        s=size,
        color=color,
        edgecolor="white",
        linewidth=0.9,
        zorder=5,
    )
    dx = 0.35
    dy = -1.4 if row.FE_ID == "F3" else 1.2
    if row.FE_ID == "F4":
        dy = 1.05
    ax_a.text(
        row.physical_kink_x_mm + dx,
        row.physical_kink_y_mm + dy,
        row.FE_ID,
        fontsize=9,
        weight="bold",
        color=COLORS["ink"],
        zorder=6,
    )

legend_a = [
    Patch(facecolor=COLORS["release_fe"], label=r"analytical release, $\varepsilon_{sw}\leq0.08$"),
    Patch(facecolor=COLORS["release_late"], label=r"analytical release only for $0.08<\varepsilon_{sw}\leq0.40$"),
    Patch(facecolor=COLORS["no_release_040"], edgecolor="#AAA7A1", label=r"no analytical release found to $\varepsilon=0.40$"),
    Patch(facecolor=COLORS["unclassified"], edgecolor="#AAA7A1", label=r"$x_k=0$ excluded from phase classification"),
]
ax_a.legend(
    handles=legend_a,
    loc="upper left",
    bbox_to_anchor=(-0.01, -0.26),
    frameon=False,
    ncol=2,
    columnspacing=1.2,
    handlelength=1.4,
)

# Panel b: exact one-dimensional height sweep at the calibrated 5-degree kink.
valid = height["analytical_active_set_switch_epsilon"].notna() & (height["kink_slit_y_mm"] <= 25.0)
ax_b.plot(
    height.loc[valid, "kink_slit_y_mm"],
    height.loc[valid, "analytical_active_set_switch_epsilon"],
    color=COLORS["ink"],
    lw=LINE_WIDTH,
    label="reduced active-set prediction",
    zorder=2,
)
ax_b.axhspan(0.08, 0.11, color=COLORS["release_late"], alpha=0.16, lw=0)
ax_b.axhline(0.08, color=COLORS["ink"], lw=1.2, ls="--")
ax_b.text(0.6, 0.0816, "Abaqus loading horizon", fontsize=9, va="bottom")

fe_left = fe[fe["physical_kink_x_mm"] < 0].copy()
for row in fe_left.itertuples(index=False):
    if row.objective_FE_outcome == "tip_reopens":
        marker, color, size = "*", COLORS["open_fe"], 180
        y_plot = row.objective_event_epsilon_or_horizon
    elif "mouth_flares" in row.objective_FE_outcome:
        marker, color, size = "^", COLORS["partial_fe"], 115
        y_plot = row.objective_event_epsilon_or_horizon
    else:
        marker, color, size = "X", COLORS["closed_fe"], 100
        y_plot = row.objective_event_epsilon_or_horizon
    ax_b.scatter(
        row.physical_kink_y_mm,
        y_plot,
        marker=marker,
        s=size,
        color=color,
        edgecolor="white",
        linewidth=0.9,
        zorder=5,
    )
    ax_b.text(
        row.physical_kink_y_mm + 0.55,
        y_plot + (0.002 if row.FE_ID in {"F1", "F2"} else -0.0046),
        row.FE_ID,
        fontsize=9,
        weight="bold",
        color=COLORS["ink"],
    )

# Make the high-y proxy/observable mismatch explicit.
ax_b.annotate(
    "F3: analytical release proxy is crossed,\nbut the FE tip remains closed",
    xy=(22.5, 0.0802602863),
    xytext=(13.1, 0.101),
    fontsize=9,
    ha="left",
    va="center",
    arrowprops=dict(arrowstyle="->", color=COLORS["ink"], lw=1.0),
)
ax_b.annotate(
    "F4: all sampled lip pairs remain closed",
    xy=(24.5, 0.0803446770),
    xytext=(15.3, 0.0675),
    fontsize=9,
    ha="left",
    va="center",
    arrowprops=dict(arrowstyle="->", color=COLORS["ink"], lw=1.0),
)
ax_b.set_xlim(0, 25.5)
ax_b.set_ylim(0.03, 0.11)
ax_b.set_xlabel(r"Upward kink/slit translation $y_k$ (mm)")
ax_b.set_ylabel(r"Strain $\varepsilon$")
ax_b.set_title(
    r"Height tunes the release threshold after $x_k<0$ selects the branch",
    pad=11,
)
ax_b.grid(True, color=COLORS["grid"], lw=0.55, alpha=0.45)

legend_b = [
    Line2D([0], [0], color=COLORS["ink"], lw=LINE_WIDTH, label="reduced active-set prediction"),
    Line2D([0], [0], marker="*", color="none", markerfacecolor=COLORS["open_fe"], markeredgecolor="white", markersize=12, label="objective FE tip reopening"),
    Line2D([0], [0], marker="^", color="none", markerfacecolor=COLORS["partial_fe"], markeredgecolor="white", markersize=8, label="FE mouth flare; tip closed"),
    Line2D([0], [0], marker="X", color="none", markerfacecolor=COLORS["closed_fe"], markeredgecolor="white", markersize=8, label="FE closed through loading horizon"),
]
ax_b.legend(handles=legend_b, loc="upper left", frameon=False)

for ax, panel in ((ax_a, "a"), (ax_b, "b")):
    ax.tick_params(direction="out", length=4.5, width=1.0)
    ax.text(
        -0.12,
        1.09,
        panel,
        transform=ax.transAxes,
        fontsize=PANEL_FONT_SIZE,
        fontweight="bold",
        va="top",
    )

fig.text(
    0.5,
    0.035,
    "Colored cells are reduced-model classifications, not Abaqus simulations. "
    "Only F1-F6 are FE anchors; analytical results beyond 8% strain are unvalidated extrapolations.",
    ha="center",
    va="center",
    fontsize=10,
    color=COLORS["ink"],
)

png = FIGURES / "01_evidence_aware_directional_positional_release_map.png"
pdf = FIGURES / "01_evidence_aware_directional_positional_release_map.pdf"
fig.savefig(png, dpi=400, facecolor="white")
fig.savefig(pdf, facecolor="white")
print(png)
print(pdf)
