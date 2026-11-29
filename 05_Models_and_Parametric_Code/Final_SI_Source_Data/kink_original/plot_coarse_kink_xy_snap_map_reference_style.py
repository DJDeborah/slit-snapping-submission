from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "tables" / "coarse_kink_xy_snap_map.csv"
FE_DATA = ROOT / "tables" / "FE_anchor_points.csv"
OUT_PNG = ROOT / "figures" / "00_coarse_kink_xy_snap_map_reference_style.png"
OUT_PDF = ROOT / "figures" / "00_coarse_kink_xy_snap_map_reference_style.pdf"

# -------------------------------------------------------------------------
# USER EDIT AREA: reference-style typography, lines, colors, and export.
# -------------------------------------------------------------------------
FONT = "Arial"
AXIS_FONT_SIZE = 18.0
TITLE_FONT_SIZE = 18.0
PANEL_FONT_SIZE = 23.0
LEGEND_FONT_SIZE = 13.0
COLORBAR_FONT_SIZE = 15.0
MAP_LABEL_FONT_SIZE = 14.0

FIGSIZE = (16.0, 6.5)
EXPORT_DPI = 400
AXIS_LINE_WIDTH = 1.15
BOUNDARY_LINE_WIDTH = 2.0
REFERENCE_LINE_WIDTH = 0.8

CLOSED_COLOR = "#ECEAE6"
OPEN_COLOR = "#3267B1"
NEUTRAL_COLOR = "#F8F4E7"
BOUNDARY_COLOR = "#111111"
REFERENCE_COLOR = "#777777"

FE_OPEN_COLOR = "#2458A6"
FE_PARTIAL_COLOR = "#D67B2A"
FE_CLOSED_COLOR = "#B43C36"

SWITCH_CLIM = (0.03, 0.08)
SWITCH_ANCHORS = [
    "#0E1C3D",  # deep navy
    "#1E3C70",  # ink blue
    "#3D6AA2",  # cobalt
    "#7899BF",  # soft blue
    "#C3C0A0",  # pale stone
    "#E3A847",  # warm gold
]

LEFT_TITLE = r"Analytical mode classification at $\epsilon_{\max}=0.08$"
RIGHT_TITLE = r"Analytical contact-release strain $\epsilon_{\mathrm{sw}}$"
X_LABEL = r"Physical kink coordinate $x_k$ (mm)"
Y_LABEL = r"Physical kink/slit coordinate $y_k$ (mm)"
# -------------------------------------------------------------------------
# END USER EDIT AREA
# -------------------------------------------------------------------------


def centers_to_edges(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    mids = 0.5 * (values[:-1] + values[1:])
    return np.r_[
        values[0] - (mids[0] - values[0]),
        mids,
        values[-1] + (values[-1] - mids[-1]),
    ]


def add_fe_markers(ax, fe: pd.DataFrame, with_legend: bool) -> None:
    groups = [
        (
            fe["marker"].eq("open"),
            "*",
            FE_OPEN_COLOR,
            "FE: tip reopens",
            135,
        ),
        (
            fe["marker"].eq("partial"),
            "^",
            FE_PARTIAL_COLOR,
            "FE: mouth flare; tip closed",
            105,
        ),
        (
            fe["marker"].eq("closed"),
            "X",
            FE_CLOSED_COLOR,
            "FE: closed",
            92,
        ),
    ]
    for mask, marker, color, label, size in groups:
        ax.scatter(
            fe.loc[mask, "physical_kink_x_mm"],
            fe.loc[mask, "physical_kink_y_mm"],
            marker=marker,
            s=size,
            color=color,
            edgecolor="white",
            linewidth=1.0,
            zorder=6,
            label=label if with_legend else None,
        )


def main() -> None:
    frame = pd.read_csv(DATA)
    fe = pd.read_csv(FE_DATA)

    x_values = np.sort(frame["physical_kink_x_mm"].unique())
    y_values = np.sort(frame["physical_kink_y_mm"].unique())
    binary = (
        frame.pivot(
            index="physical_kink_y_mm",
            columns="physical_kink_x_mm",
            values="primitive_snap_binary",
        )
        .loc[y_values, x_values]
        .to_numpy(float)
    )
    classes = (
        frame.pivot(
            index="physical_kink_y_mm",
            columns="physical_kink_x_mm",
            values="primitive_class_code",
        )
        .loc[y_values, x_values]
        .to_numpy(float)
    )
    switch = (
        frame.pivot(
            index="physical_kink_y_mm",
            columns="physical_kink_x_mm",
            values="analytical_active_set_switch_epsilon",
        )
        .loc[y_values, x_values]
        .to_numpy(float)
    )

    x_edges = centers_to_edges(x_values)
    y_edges = centers_to_edges(y_values)
    X, Y = np.meshgrid(x_values, y_values)

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [FONT, "Helvetica", "DejaVu Sans"],
            "font.weight": "bold",
            "axes.titleweight": "bold",
            "axes.labelweight": "bold",
            "axes.linewidth": AXIS_LINE_WIDTH,
            "xtick.labelsize": AXIS_FONT_SIZE,
            "ytick.labelsize": AXIS_FONT_SIZE,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, axes = plt.subplots(
        1,
        2,
        figsize=FIGSIZE,
        facecolor="white",
        constrained_layout=True,
    )
    fig.set_constrained_layout_pads(w_pad=0.05, h_pad=0.03, wspace=0.06, hspace=0.02)

    categorical_cmap = ListedColormap([CLOSED_COLOR, OPEN_COLOR, NEUTRAL_COLOR])
    categorical_norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], categorical_cmap.N)
    axes[0].pcolormesh(
        x_edges,
        y_edges,
        classes,
        cmap=categorical_cmap,
        norm=categorical_norm,
        shading="flat",
    )
    axes[0].contour(
        X,
        Y,
        binary,
        levels=[0.5],
        colors=BOUNDARY_COLOR,
        linewidths=BOUNDARY_LINE_WIDTH,
    )
    switch_plot = switch.copy()
    switch_plot[classes == 2] = np.nan
    switch_cmap = LinearSegmentedColormap.from_list(
        "navy_blue_gold", SWITCH_ANCHORS, N=256
    )
    switch_cmap.set_bad(CLOSED_COLOR)
    m1 = axes[1].pcolormesh(
        x_edges,
        y_edges,
        np.ma.masked_invalid(switch_plot),
        cmap=switch_cmap,
        vmin=SWITCH_CLIM[0],
        vmax=SWITCH_CLIM[1],
        shading="flat",
    )
    axes[1].contour(
        X,
        Y,
        binary,
        levels=[0.5],
        colors=BOUNDARY_COLOR,
        linewidths=BOUNDARY_LINE_WIDTH,
    )
    cb1 = fig.colorbar(
        m1,
        ax=axes[1],
        ticks=np.linspace(SWITCH_CLIM[0], SWITCH_CLIM[1], 6),
        shrink=0.84,
        pad=0.025,
    )
    cb1.set_label(
        r"$\epsilon_{\mathrm{sw}}$",
        fontsize=COLORBAR_FONT_SIZE,
        fontweight="bold",
        labelpad=10,
    )
    cb1.ax.tick_params(labelsize=COLORBAR_FONT_SIZE, width=AXIS_LINE_WIDTH, length=4)
    for label in cb1.ax.get_yticklabels():
        label.set_fontweight("bold")
    cb1.outline.set_linewidth(AXIS_LINE_WIDTH)

    axes[0].set_title(LEFT_TITLE, fontsize=TITLE_FONT_SIZE, pad=12)
    axes[1].set_title(RIGHT_TITLE, fontsize=TITLE_FONT_SIZE, pad=12)

    for index, ax in enumerate(axes):
        add_fe_markers(ax, fe, with_legend=index == 0)
        ax.axvline(
            0.0,
            color=REFERENCE_COLOR,
            lw=REFERENCE_LINE_WIDTH,
            zorder=4,
        )
        ax.axhline(
            0.0,
            color=REFERENCE_COLOR,
            lw=REFERENCE_LINE_WIDTH,
            zorder=4,
        )
        ax.set_xlim(x_edges[0], x_edges[-1])
        ax.set_ylim(y_edges[0], 25.0)
        ax.set_xticks([-10, -5, 0, 5, 10])
        ax.set_yticks([-20, -10, 0, 10, 20, 24.5])
        ax.set_xlabel(X_LABEL, fontsize=AXIS_FONT_SIZE, labelpad=8)
        ax.set_ylabel(Y_LABEL, fontsize=AXIS_FONT_SIZE, labelpad=8)
        ax.grid(False)
        ax.tick_params(
            direction="out",
            length=5,
            width=AXIS_LINE_WIDTH,
            colors="#111111",
        )
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            label.set_fontweight("bold")
        for spine in ax.spines.values():
            spine.set_color("#111111")
            spine.set_linewidth(AXIS_LINE_WIDTH)
        ax.text(
            -0.105,
            1.010,
            chr(ord("a") + index),
            transform=ax.transAxes,
            fontsize=PANEL_FONT_SIZE,
            fontweight="bold",
            ha="left",
            va="bottom",
            clip_on=False,
        )

    axes[0].text(
        -6.4,
        -5.0,
        "OPEN-BRANCH\nACCESSIBLE\nrelease by $\\epsilon=0.08$",
        ha="center",
        va="center",
        fontsize=MAP_LABEL_FONT_SIZE,
        fontweight="bold",
        color="white",
        zorder=7,
    )
    axes[0].text(
        6.2,
        -5.0,
        "CLOSED CONTACT\nno release by $\\epsilon=0.08$",
        ha="center",
        va="center",
        fontsize=MAP_LABEL_FONT_SIZE,
        fontweight="bold",
        color="#1F1F1F",
        zorder=7,
    )
    axes[0].text(
        0.0,
        0.0,
        r"$x_k=0$: centered reference (unclassified)",
        ha="center",
        va="center",
        rotation=90,
        fontsize=MAP_LABEL_FONT_SIZE - 1,
        fontweight="bold",
        color="#1F1F1F",
        zorder=7,
    )
    axes[1].text(
        6.0,
        -5.0,
        "NO CONTACT RELEASE\nbefore $\\epsilon=0.08$",
        ha="center",
        va="center",
        fontsize=MAP_LABEL_FONT_SIZE,
        fontweight="bold",
        color="#1F1F1F",
        zorder=7,
    )

    legend = axes[0].legend(
        loc="lower left",
        frameon=False,
        fontsize=LEGEND_FONT_SIZE,
        handletextpad=0.6,
        borderaxespad=0.7,
        labelspacing=0.35,
    )
    for text in legend.get_texts():
        text.set_fontweight("bold")

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG, dpi=EXPORT_DPI, bbox_inches="tight", facecolor="white")
    fig.savefig(OUT_PDF, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(OUT_PNG)
    print(OUT_PDF)


if __name__ == "__main__":
    main()
