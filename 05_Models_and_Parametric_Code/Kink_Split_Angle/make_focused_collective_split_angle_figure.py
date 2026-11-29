#!/usr/bin/env python3
"""Create the focused manuscript figure comparing collective and split angles.

The figure deliberately omits the coarse position map and screened root clouds.
It combines a kinematic schematic with the two FE-checked opening paths so that
one figure answers one question: whether an off-centre slit needs an independent
rotational-partition coordinate in addition to the collective opening Theta.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, FancyArrowPatch, Rectangle
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "tables"
FE_DIR = ROOT / "fe_evidence"
FIGURES = ROOT / "figures"
FIGURES.mkdir(exist_ok=True)

# Close to the preceding visual language, but focused on three persistent roles.
COLLECTIVE = "#126E75"  # collective-angle reduced path
SPLIT = "#76518A"       # split-angle constrained path
FE = "#D28A2E"          # objective Abaqus evidence
FE_LIGHT = "#E8B96B"
INK = "#25282B"
GRID = "#D8D5CF"
MUTED = "#747A7D"
SPAN_1 = "#DCEBED"
SPAN_2 = "#F1E6D4"


def configure() -> None:
    plt.rcParams.update(
        {
            "font.family": "Arial",
            "font.size": 9.4,
            "axes.titlesize": 11.0,
            "axes.labelsize": 10.2,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.3,
            "axes.linewidth": 0.8,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def load_case(height_mm: int) -> dict[str, pd.DataFrame | float]:
    stem = f"yplus{height_mm:02d}_kink_left"
    collective = pd.read_csv(TABLES / f"{stem}_theta3_reachable.csv")
    split = pd.read_csv(TABLES / f"{stem}_theta12_reachable.csv")
    fe = pd.read_csv(FE_DIR / f"{stem}_objective_gap_timeseries.csv")
    for frame in (collective, split):
        frame["ok"] = frame["ok"].astype(str).str.lower().eq("true")
    collective = collective.loc[collective["ok"]].copy()
    split = split.loc[split["ok"]].copy()

    fraction = (height_mm + 50.0) / 100.0
    fe["opening_FE"] = pd.to_numeric(fe["tip_normal_opening_over_depth"], errors="coerce")
    fe["v_FE"] = (
        pd.to_numeric(fe["mid_u2"], errors="coerce")
        + fraction * 100.0 * pd.to_numeric(fe["epsilon"], errors="coerce")
    ) / 50.0

    metrics = pd.read_csv(TABLES / "two_model_objective_FE_path_and_event_metrics.csv")
    row = metrics.loc[metrics["case"] == stem].iloc[0]
    return {
        "collective": collective,
        "split": split,
        "fe": fe,
        "event_collective": float(row["theta3_release_epsilon"]),
        "event_split": float(row["theta12_release_epsilon"]),
        "event_fe": float(row["objective_FE_developed_0p05D_epsilon"]),
    }


def double_arrow(ax: plt.Axes, xy0: tuple[float, float], xy1: tuple[float, float], text: str, color: str) -> None:
    arrow = FancyArrowPatch(xy0, xy1, arrowstyle="<->", mutation_scale=9, lw=1.0, color=color)
    ax.add_patch(arrow)
    ax.text(xy0[0] - 0.035, 0.5 * (xy0[1] + xy1[1]), text, color=color, ha="right", va="center")


def draw_schematic(ax: plt.Axes) -> None:
    ax.set_xlim(-0.46, 0.50)
    ax.set_ylim(-0.06, 1.06)
    ax.set_aspect("equal")
    ax.axis("off")

    x0 = 0.0
    y_mid = 0.50
    y_slit = 0.62
    lower = 0.04
    upper = 1.00

    # Unequal reference-span background, centered on the carrier axis.
    ax.add_patch(Rectangle((-0.042, lower), 0.084, y_slit - lower, facecolor=SPAN_1, edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((-0.042, y_slit), 0.084, upper - y_slit, facecolor=SPAN_2, edgecolor="none", zorder=0))
    ax.plot([x0, x0], [lower, y_slit - 0.022], color=INK, lw=3.2, solid_capstyle="round")
    ax.plot([x0, x0], [y_slit + 0.022, upper], color=INK, lw=3.2, solid_capstyle="round")
    ax.scatter([x0, x0], [lower, upper], s=30, color=INK, zorder=4)
    ax.text(0.032, lower, r"$P_1$", va="center")
    ax.text(0.032, upper, r"$P_3$", va="center")

    # Reference mid-span and the offset y_k.
    ax.plot([-0.27, 0.27], [y_mid, y_mid], color=MUTED, lw=0.75, ls=(0, (2, 2)))
    ax.text(0.28, y_mid, "carrier mid-span", color=MUTED, va="center", fontsize=8)
    double_arrow(ax, (-0.19, y_mid), (-0.19, y_slit), r"$y_k$", MUTED)

    # Slit lips shown in a counter-rotated open state.
    lip = 0.19
    angle1 = np.deg2rad(17.0)
    angle2 = np.deg2rad(26.0)
    left_tip = (-lip * np.cos(angle1), y_slit - lip * np.sin(angle1))
    right_tip = (lip * np.cos(angle2), y_slit + lip * np.sin(angle2))
    ax.plot([x0, left_tip[0]], [y_slit, left_tip[1]], color=SPLIT, lw=4.0, solid_capstyle="round")
    ax.plot([x0, right_tip[0]], [y_slit, right_tip[1]], color=SPLIT, lw=4.0, solid_capstyle="round")
    ax.scatter([x0], [y_slit], s=32, facecolor="white", edgecolor=INK, lw=1.0, zorder=5)
    ax.text(0.025, y_slit - 0.015, r"$S$", va="top")

    ax.add_patch(Arc((x0, y_slit), 0.21, 0.21, angle=0, theta1=180, theta2=197, color=SPLIT, lw=1.5))
    ax.add_patch(Arc((x0, y_slit), 0.25, 0.25, angle=0, theta1=0, theta2=26, color=SPLIT, lw=1.5))
    ax.text(-0.19, y_slit - 0.08, r"$\theta_1$", color=SPLIT, ha="center")
    ax.text(0.20, y_slit + 0.07, r"$\theta_2$", color=SPLIT, ha="center")

    # Collective opening is the sum of the counter-rotations.
    ax.add_patch(Arc((x0, y_slit), 0.47, 0.47, angle=0, theta1=163, theta2=206, color=COLLECTIVE, lw=2.0))
    ax.text(0.01, y_slit - 0.25, r"$\Theta=\theta_1+\theta_2$", color=COLLECTIVE, ha="center", weight="bold")

    double_arrow(ax, (-0.32, lower), (-0.32, y_slit), r"$h_1$", COLLECTIVE)
    double_arrow(ax, (-0.32, y_slit), (-0.32, upper), r"$h_2$", "#9A713B")

    ax.text(
        0.02,
        0.085,
        r"split-angle closure ansatz" "\n" r"$\tan\theta_1/\tan\theta_2=h_1/h_2$",
        ha="center",
        va="bottom",
        fontsize=8.8,
        color=INK,
    )
    ax.text(-0.10, 1.015, "off-centre slit", ha="center", va="bottom", color=INK, weight="bold")
    ax.text(-0.13, 1.035, "a", transform=ax.transAxes, fontsize=15, weight="bold", va="top")


def style_axis(ax: plt.Axes, bottom: bool, left: bool) -> None:
    ax.set_xlim(0.0, 0.10)
    ax.axhline(0.0, color=MUTED, lw=0.55, zorder=0)
    ax.axvspan(0.08, 0.10, color="#EFEDEA", alpha=0.75, zorder=-2)
    ax.grid(color=GRID, alpha=0.58, lw=0.55)
    ax.spines[["top", "right"]].set_visible(False)
    if bottom:
        ax.set_xlabel(r"compressive strain $\varepsilon$")
    else:
        ax.tick_params(labelbottom=False)
    if not left:
        ax.set_ylabel("")


def plot_case(ax_open: plt.Axes, ax_v: plt.Axes, height_mm: int, data: dict[str, pd.DataFrame | float]) -> None:
    collective = data["collective"]
    split = data["split"]
    fe = data["fe"]
    assert isinstance(collective, pd.DataFrame)
    assert isinstance(split, pd.DataFrame)
    assert isinstance(fe, pd.DataFrame)

    loading = fe.loc[fe["phase"] == "loading"].sort_values("epsilon")
    unloading = fe.loc[fe["phase"] == "unloading"].sort_values("epsilon")

    ax_open.plot(collective["eps"], collective["theta"], color=COLLECTIVE, lw=2.25, zorder=4)
    ax_open.plot(split["eps"], split["Theta"], color=SPLIT, lw=2.10, ls=(0, (5, 2)), zorder=4)
    ax_open.plot(loading["epsilon"], loading["opening_FE"], color=FE, lw=1.75, zorder=5)
    ax_open.plot(unloading["epsilon"], unloading["opening_FE"], color=FE_LIGHT, lw=1.05, ls=":", zorder=3)

    ax_v.plot(collective["eps"], collective["v"], color=COLLECTIVE, lw=2.25, zorder=4)
    ax_v.plot(split["eps"], split["v_equiv"], color=SPLIT, lw=2.10, ls=(0, (5, 2)), zorder=4)
    ax_v.plot(loading["epsilon"], loading["v_FE"], color=FE, lw=1.75, zorder=5)
    ax_v.plot(unloading["epsilon"], unloading["v_FE"], color=FE_LIGHT, lw=1.05, ls=":", zorder=3)

    event_items = [
        (float(data["event_fe"]), FE, "FE"),
        (float(data["event_collective"]), COLLECTIVE, r"$\Theta$"),
        (float(data["event_split"]), SPLIT, r"$\theta_{1,2}$"),
    ]
    for event, color, _ in event_items:
        ax_open.axvline(event, color=color, lw=0.95, ls=(0, (2, 2)), alpha=0.85, zorder=2)
        ax_open.scatter([event], [0.405], marker="v", s=27, color=color, clip_on=False, zorder=7)
    event_text = "  ".join(f"{label} {event:.3f}" for event, _, label in event_items)
    ax_open.text(0.5, 0.965, event_text, transform=ax_open.transAxes, ha="center", va="top", fontsize=7.6, color=INK)

    ax_open.set_title(fr"$y_k={height_mm}\,\mathrm{{mm}}$")
    ax_open.set_ylim(-0.035, 0.42)
    if height_mm == 5:
        ax_v.set_ylim(-0.013, 0.021)
    else:
        ax_v.set_ylim(-0.022, 0.039)


def main() -> None:
    configure()
    data5 = load_case(5)
    data10 = load_case(10)

    fig = plt.figure(figsize=(13.2, 6.15), facecolor="white")
    grid = fig.add_gridspec(2, 3, width_ratios=(0.88, 1.0, 1.0), height_ratios=(1.0, 1.0), wspace=0.27, hspace=0.16)
    ax_schematic = fig.add_subplot(grid[:, 0])
    axes_open = [fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[0, 2])]
    axes_v = [fig.add_subplot(grid[1, 1]), fig.add_subplot(grid[1, 2])]

    draw_schematic(ax_schematic)
    plot_case(axes_open[0], axes_v[0], 5, data5)
    plot_case(axes_open[1], axes_v[1], 10, data10)

    axes_open[0].set_ylabel(r"opening coordinate $\Theta$" "\n" r"/ FE $a_{\rm tip}/D$")
    axes_v[0].set_ylabel(r"vertical redistribution $v/H$")
    for index, ax in enumerate(axes_open):
        style_axis(ax, bottom=False, left=index == 0)
    for index, ax in enumerate(axes_v):
        style_axis(ax, bottom=True, left=index == 0)

    axes_open[0].text(-0.18, 1.16, "b", transform=axes_open[0].transAxes, fontsize=15, weight="bold", va="top")
    axes_open[0].text(
        1.04,
        1.16,
        "bifurcation paths and objective FE verification",
        transform=axes_open[0].transAxes,
        ha="center",
        va="top",
        fontsize=11.2,
        weight="bold",
    )

    handles = [
        Line2D([0], [0], color=COLLECTIVE, lw=2.25, label=r"collective coordinate $\Theta$"),
        Line2D([0], [0], color=SPLIT, lw=2.10, ls=(0, (5, 2)), label=r"split angles $\theta_1,\theta_2$ + slope constraint"),
        Line2D([0], [0], color=FE, lw=1.75, label="objective Abaqus loading"),
        Line2D([0], [0], color=FE_LIGHT, lw=1.05, ls=":", label="objective Abaqus unloading"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.67, 0.012), ncol=4, frameon=False, handlelength=2.7, columnspacing=1.5)
    fig.text(0.685, 0.955, "markers report the developed opening event; gray band is analytical-only beyond the FE loading window", ha="center", color=MUTED, fontsize=8.2)
    fig.subplots_adjust(left=0.035, right=0.988, top=0.895, bottom=0.125)

    stem = "03_collective_split_angle_offcenter_slit_instability"
    for extension in ("png", "pdf", "svg"):
        fig.savefig(FIGURES / f"{stem}.{extension}", dpi=500, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(FIGURES / f"{stem}.png")


if __name__ == "__main__":
    main()

