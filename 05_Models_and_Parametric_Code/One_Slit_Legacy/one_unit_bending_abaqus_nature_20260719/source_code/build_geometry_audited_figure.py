"""Rebuild the one-slit map with an explicit, audited initial geometry.

This script deliberately separates three quantities that were conflated in the
legacy presentation:

* the pretilted frame centreline, P- -> K -> P+;
* the physical cut, M -> S, whose length is 0.60 W = 7.50 mm here; and
* the condensed carrier turning coordinates psi-/psi+, which are deformation
  coordinates and are not extra physical hinges in the initial specimen.

The user-requested geometry convention is used in the recomputed map:
    l_H = physical slit length = 7.50 mm,
so l_H/(L/2) = 0.15.  The former calibrated effective value 0.189428...
(9.471 mm) is retained only in the legacy tables and audit comparison.

Run one factor per process for fast parallel recomputation, then assemble:
    python build_geometry_audited_figure.py --factor 0.25
    python build_geometry_audited_figure.py --factor 1
    python build_geometry_audited_figure.py --factor 4
    python build_geometry_audited_figure.py --factor 16
    python build_geometry_audited_figure.py --factor 64
    python build_geometry_audited_figure.py --rigid
    python build_geometry_audited_figure.py --plot
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, FancyArrowPatch
import numpy as np
import pandas as pd

import one_unit_bending_bifurcation_portable as model


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "figures"
TAB = ROOT / "tables"
RUN = ROOT / "abaqus_verification"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

L_TOTAL_MM = 100.0
L_REF_MM = 50.0
W_MM = 12.5
KINK_Y_MM = 5.0
TILT_PARAMETER_DEG = 5.0
X_KINK_FE_MM = -L_REF_MM * math.tan(math.radians(TILT_PARAMETER_DEG))
SLIT_LENGTH_MM = 0.60 * W_MM
LH_GEOMETRY = SLIT_LENGTH_MM / L_REF_MM
LH_LEGACY_EFFECTIVE = model.rigid.Params().lH
SLIT_MOUTH_X_MM = -10.646822865580237
SLIT_TIP_X_MM = SLIT_MOUTH_X_MM + SLIT_LENGTH_MM
FACTORS = (0.25, 1.0, 4.0, 16.0, 64.0)

COLORS = {
    "ink": "#202124",
    "gray": "#747474",
    "light": "#B9B9B9",
    "pale": "#E8E8E8",
    "blue": "#356AA0",
    "ink_blue": "#163A5F",
    "teal": "#168C8C",
    "green": "#33A65C",
    "gold": "#C79A00",
    "red": "#D32F2F",
    "orange": "#D97416",
    "magenta": "#B13A9B",
}
FACTOR_COLORS = ("#4A2A73", "#315B8E", "#168C8C", "#33A65C", "#A6CE00")


def configure_style() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 11,
            "axes.linewidth": 1.15,
            "axes.edgecolor": COLORS["ink"],
            "axes.labelcolor": COLORS["ink"],
            "xtick.color": COLORS["ink"],
            "ytick.color": COLORS["ink"],
            "text.color": COLORS["ink"],
            "savefig.dpi": 400,
        }
    )


def factor_tag(factor: float) -> str:
    return f"{factor:g}".replace(".", "p")


def factor_path(factor: float) -> Path:
    return TAB / f"geometry_audited_factor_{factor_tag(factor)}_path.csv"


def compute_factor(factor: float, n: int) -> None:
    # Correct energy assembly: 0.5*kb*psi^2 with kb=EI/L=f*k_alpha/4.
    model.P = model.BendingParams(
        lH=LH_GEOMETRY,
        lx=model.TAN5,
        kink_y_ratio=0.05,
        eb_coefficient_ratio_to_ka=factor / 4.0,
    )
    closed, switch = model.closed_continuation(n=n)
    selected = model.reachable_path(closed, switch)
    selected = model.add_plot_coordinates(selected[selected["ok"] == True]).copy()
    selected["EI_factor"] = factor
    selected["lH_normalized"] = LH_GEOMETRY
    selected["lH_mm"] = SLIT_LENGTH_MM
    selected["switch_eps"] = switch
    selected.to_csv(factor_path(factor), index=False)


def compute_rigid(n: int) -> None:
    params = model.rigid.Params(
        lH=LH_GEOMETRY,
        lx=model.TAN5,
        kink_y_ratio=0.05,
    )
    path, summary = model.rigid.continuation_free_vertical(
        "geometry_audited_opening_favoured", params, n=n
    )
    path = path[path["ok"] == True].copy().sort_values("eps")
    path["U2_mm"] = L_TOTAL_MM * path["eps"]
    path["slit_x_mm"] = L_REF_MM * path["u"]
    path["theta_deg"] = np.degrees(path["theta"])
    path["lH_normalized"] = LH_GEOMETRY
    path["lH_mm"] = SLIT_LENGTH_MM
    path.to_csv(TAB / "geometry_audited_rigid_path.csv", index=False)
    (TAB / "geometry_audited_rigid_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )


def load_fe() -> pd.DataFrame:
    candidates = sorted(RUN.glob("*_timeseries.csv"))
    if not candidates:
        raise FileNotFoundError("Abaqus time-series CSV is missing")
    fe = pd.read_csv(candidates[-1])
    fe = fe[fe["phase"].eq("loading")].copy().sort_values("epsilon")
    for col in (
        "upper_tip_x",
        "upper_tip_y",
        "lower_tip_x",
        "lower_tip_y",
        "mouth_mid_x",
        "mouth_mid_y",
    ):
        fe[col] = pd.to_numeric(fe[col], errors="coerce")
    upper = fe[["upper_tip_x", "upper_tip_y"]].to_numpy(float) - fe[
        ["mouth_mid_x", "mouth_mid_y"]
    ].to_numpy(float)
    lower = fe[["lower_tip_x", "lower_tip_y"]].to_numpy(float) - fe[
        ["mouth_mid_x", "mouth_mid_y"]
    ].to_numpy(float)
    cross = upper[:, 0] * lower[:, 1] - upper[:, 1] * lower[:, 0]
    dot = np.einsum("ij,ij->i", upper, lower)
    included = np.abs(np.arctan2(cross, dot))
    fe["theta_fe_deg"] = np.degrees(included - included[0])
    fe["U2_mm"] = L_TOTAL_MM * pd.to_numeric(fe["epsilon"], errors="coerce")
    # The reduced analytical x-axis is reflected relative to the FE drawing.
    fe["slit_x_reduced_mm"] = -(
        fe["mouth_mean_x"] - float(fe["mouth_mean_x"].iloc[0])
    )
    return fe


def style_axis(ax: plt.Axes, xlabel: str, ylabel: str) -> None:
    ax.set_xlabel(xlabel, fontsize=12.5)
    ax.set_ylabel(ylabel, fontsize=12.5)
    ax.grid(color="#C9C9C9", lw=0.7, alpha=0.45)
    ax.axhline(0.0, color=COLORS["gray"], lw=0.8)
    ax.tick_params(direction="out", labelsize=10.5, length=4.5, width=1.0)
    for spine in ax.spines.values():
        spine.set_linewidth(1.15)


def draw_dimension(ax: plt.Axes, x0: float, x1: float, y: float, text: str) -> None:
    arrow = FancyArrowPatch(
        (x0, y),
        (x1, y),
        arrowstyle="<->",
        mutation_scale=10,
        color=COLORS["red"],
        lw=1.4,
    )
    ax.add_patch(arrow)
    ax.text(0.5 * (x0 + x1), y - 0.055, text, ha="center", va="top", color=COLORS["red"], fontsize=9.2)


def draw_audited_geometry(ax: plt.Axes, include_formulas: bool = True) -> None:
    """Draw only entities present in the initial specimen/model geometry."""
    ax.set_aspect("equal")
    ax.set_xlim(-0.29, 0.10)
    ax.set_ylim(-1.10, 1.10)
    ax.axis("off")

    p_minus = np.array([0.0, -1.0])
    kink = np.array([X_KINK_FE_MM / L_REF_MM, KINK_Y_MM / L_REF_MM])
    p_plus = np.array([0.0, 1.0])
    mouth = np.array([SLIT_MOUTH_X_MM / L_REF_MM, KINK_Y_MM / L_REF_MM])
    tip = np.array([SLIT_TIP_X_MM / L_REF_MM, KINK_Y_MM / L_REF_MM])

    ax.plot([0, 0], [-1.04, 1.04], ls="--", lw=1.0, color=COLORS["light"], zorder=0)
    ax.plot(
        [p_minus[0], kink[0], p_plus[0]],
        [p_minus[1], kink[1], p_plus[1]],
        color=COLORS["blue"],
        lw=4.2,
        solid_capstyle="round",
        label="frame centreline",
    )
    ax.plot([mouth[0], tip[0]], [mouth[1], tip[1]], color=COLORS["red"], lw=4.0, solid_capstyle="round")
    ax.add_patch(plt.Circle(tip, 0.018, facecolor="white", edgecolor=COLORS["red"], lw=1.5, zorder=5))
    for point in (p_minus, kink, p_plus):
        ax.plot(point[0], point[1], "o", ms=5.2, color=COLORS["ink"], zorder=6)

    ax.text(p_minus[0] + 0.015, p_minus[1], r"$P^-$", va="center", fontsize=9.5)
    ax.text(p_plus[0] + 0.015, p_plus[1], r"$P^+$", va="center", fontsize=9.5)
    ax.text(kink[0] + 0.012, kink[1] + 0.055, r"$K$", fontsize=9.5)
    ax.text(mouth[0] - 0.008, mouth[1] + 0.055, r"mouth $M$", ha="left", fontsize=8.8)
    ax.text(tip[0] + 0.008, tip[1] - 0.075, r"rounded tip $S$", ha="left", fontsize=8.8)
    draw_dimension(ax, mouth[0], tip[0], kink[1] - 0.13, r"$l_H^{\rm geom}=S=7.50$ mm")

    lower_tilt = math.degrees(math.atan2(abs(X_KINK_FE_MM), KINK_Y_MM + 50.0))
    upper_tilt = math.degrees(math.atan2(abs(X_KINK_FE_MM), 50.0 - KINK_Y_MM))
    ax.text(-0.285, -0.93, rf"$\alpha_0^-={lower_tilt:.3f}^\circ$", fontsize=8.8, color=COLORS["blue"])
    ax.text(-0.285, 0.86, rf"$\alpha_0^+={upper_tilt:.3f}^\circ$", fontsize=8.8, color=COLORS["blue"])
    ax.text(-0.225, 0.93, r"pretilted FE centreline: two straight segments", fontsize=8.6)
    if include_formulas:
        ax.text(
            -0.285,
            -1.075,
            r"$\psi^\pm=\int_{P^\pm}^{K}\kappa(s)\,ds=\beta_{\rm end}^\pm-\beta_{\rm start}^\pm$",
            fontsize=8.4,
        )


def load_paths() -> pd.DataFrame:
    frames = []
    for factor in FACTORS:
        path = factor_path(factor)
        if not path.exists():
            raise FileNotFoundError(f"Missing {path.name}; compute all factor caches first")
        frames.append(pd.read_csv(path))
    return pd.concat(frames, ignore_index=True)


def summarize(paths: pd.DataFrame, rigid: pd.DataFrame, fe: pd.DataFrame) -> pd.DataFrame:
    rows = []
    x_fe = fe["U2_mm"].to_numpy(float)
    theta_fe = fe["theta_fe_deg"].to_numpy(float)
    mouth_fe = fe["slit_x_reduced_mm"].to_numpy(float)
    for factor in FACTORS:
        d = paths[paths["EI_factor"].eq(factor)].sort_values("U2_mm")
        theta = d["theta_deg"].to_numpy(float)
        slope = np.gradient(theta, d["U2_mm"].to_numpy(float))
        opened = d[d["theta"].gt(1.0e-6)]
        onset = float(opened["U2_mm"].min()) if not opened.empty else math.nan
        theta_interp = np.interp(x_fe, d["U2_mm"], d["theta_deg"])
        mouth_interp = np.interp(x_fe, d["U2_mm"], d["slit_x_mm"])
        rows.append(
            {
                "four_EI_over_L_over_ka": factor,
                "lH_mm": SLIT_LENGTH_MM,
                "lH_over_half_height": LH_GEOMETRY,
                "opening_onset_U2_mm": onset,
                "max_theta_slope_deg_per_mm": float(np.max(np.abs(slope))),
                "theta_at_10mm_deg": float(theta[-1]),
                "slit_x_at_10mm_mm": float(d["slit_x_mm"].iloc[-1]),
                "lower_psi_at_10mm_deg": float(d["psi_lower_deg"].iloc[-1]),
                "upper_psi_at_10mm_deg": float(d["psi_upper_deg"].iloc[-1]),
                "theta_proxy_RMSE_deg": float(np.sqrt(np.mean((theta_interp - theta_fe) ** 2))),
                "mouth_motion_RMSE_mm": float(np.sqrt(np.mean((mouth_interp - mouth_fe) ** 2))),
            }
        )
    summary = pd.DataFrame(rows)
    summary.to_csv(TAB / "one_unit_bending_stiffness_sweep_summary_geometry_audited.csv", index=False)
    paths.to_csv(TAB / "one_unit_bending_stiffness_sweep_paths_geometry_audited.csv", index=False)

    legacy_summary_path = TAB / "one_unit_bending_stiffness_sweep_summary_energy_normalized.csv"
    if legacy_summary_path.exists():
        legacy = pd.read_csv(legacy_summary_path)
        comparison = legacy.merge(
            summary,
            on="four_EI_over_L_over_ka",
            suffixes=("_legacy_effective_lH", "_geometry_audited"),
        )
        for quantity in (
            "opening_onset_U2_mm",
            "theta_at_10mm_deg",
            "slit_x_at_10mm_mm",
            "lower_psi_at_10mm_deg",
            "upper_psi_at_10mm_deg",
        ):
            comparison[f"{quantity}_change_geometry_minus_legacy"] = (
                comparison[f"{quantity}_geometry_audited"]
                - comparison[f"{quantity}_legacy_effective_lH"]
            )
        comparison.to_csv(TAB / "legacy_effective_lH_vs_geometry_audited.csv", index=False)

    rigid_open = rigid[rigid["theta"].gt(1.0e-6)]
    audit = pd.DataFrame(
        [
            ["total height L", L_TOTAL_MM, "mm", "Abaqus builder"],
            ["width W", W_MM, "mm", "Abaqus builder"],
            ["kink x", X_KINK_FE_MM, "mm", "Abaqus builder"],
            ["kink y", KINK_Y_MM, "mm", "Abaqus builder"],
            ["lower local pretilt", math.degrees(math.atan2(abs(X_KINK_FE_MM), 55.0)), "deg", "derived"],
            ["upper local pretilt", math.degrees(math.atan2(abs(X_KINK_FE_MM), 45.0)), "deg", "derived"],
            ["physical slit length S", SLIT_LENGTH_MM, "mm", "0.60 W"],
            ["geometry-audited l_H/(L/2)", LH_GEOMETRY, "-", "user-requested physical convention"],
            ["legacy effective l_H/(L/2)", LH_LEGACY_EFFECTIVE, "-", "previous calibrated model"],
            ["legacy effective l_H", LH_LEGACY_EFFECTIVE * L_REF_MM, "mm", "previous calibrated model"],
            ["geometry-audited rigid onset", float(rigid_open["U2_mm"].min()) if not rigid_open.empty else math.nan, "mm", "recomputed"],
        ],
        columns=["quantity", "value", "unit", "source"],
    )
    audit.to_csv(TAB / "analytical_geometry_audit.csv", index=False)
    return summary


def build_main(paths: pd.DataFrame, rigid: pd.DataFrame, fe: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 4, figsize=(18.4, 5.15), constrained_layout=True, facecolor="white")
    draw_audited_geometry(axes[0])
    axes[0].set_title("Audited initial geometry", fontsize=15, pad=9)

    axes[1].plot(rigid["U2_mm"], rigid["theta_deg"], "--", color=COLORS["ink"], lw=2.2, label="rigid carrier")
    axes[2].plot(rigid["U2_mm"], rigid["slit_x_mm"], "--", color=COLORS["ink"], lw=2.2, label="rigid carrier")
    for color, factor in zip(FACTOR_COLORS, FACTORS):
        d = paths[paths["EI_factor"].eq(factor)]
        axes[1].plot(d["U2_mm"], d["theta_deg"], color=color, lw=2.0, label=rf"$f={factor:g}$")
        axes[2].plot(d["U2_mm"], d["slit_x_mm"], color=color, lw=2.0, label=rf"$f={factor:g}$")

    stride = max(1, len(fe) // 28)
    marker = dict(s=22, marker="o", facecolor="white", edgecolor=COLORS["red"], linewidth=1.2, zorder=5, label="Abaqus rerun")
    axes[1].scatter(fe["U2_mm"].iloc[::stride], fe["theta_fe_deg"].iloc[::stride], **marker)
    axes[2].scatter(fe["U2_mm"].iloc[::stride], fe["slit_x_reduced_mm"].iloc[::stride], **marker)

    release = fe.loc[fe["tip_opening_y_norm_depth"].gt(0.05), "U2_mm"]
    if not release.empty:
        u_release = float(release.iloc[0])
        for ax in axes[1:3]:
            ax.axvline(u_release, color=COLORS["red"], lw=1.0, ls=":")
        axes[1].annotate(
            rf"FE release $U_2={u_release:.2f}$ mm",
            xy=(u_release, 0.0),
            xytext=(5.25, 3.0),
            arrowprops={"arrowstyle": "->", "color": COLORS["red"], "lw": 1.0},
            color=COLORS["red"],
            fontsize=9.5,
        )

    axes[1].set_title("Slit opening", fontsize=15, pad=9)
    axes[2].set_title("Mouth translation", fontsize=15, pad=9)
    style_axis(axes[1], r"top compression $U_2$ (mm)", r"opening $\Theta$ (deg)")
    style_axis(axes[2], r"top compression $U_2$ (mm)", r"opening-favoured $\Delta x_s$ (mm)")
    for ax in axes[1:3]:
        ax.set_xlim(0, 10)
        ax.set_ylim(bottom=-1)

    for color, factor in zip((COLORS["ink_blue"], COLORS["teal"], COLORS["gold"]), (1.0, 16.0, 64.0)):
        d = paths[paths["EI_factor"].eq(factor)]
        axes[3].plot(d["U2_mm"], d["psi_lower_deg"], color=color, lw=2.0, label=rf"$\psi^-$, $f={factor:g}$")
        axes[3].plot(d["U2_mm"], d["psi_upper_deg"], color=color, lw=1.7, ls=":", label=rf"$\psi^+$, $f={factor:g}$")
    axes[3].set_title("Distributed carrier bending", fontsize=15, pad=9)
    style_axis(axes[3], r"top compression $U_2$ (mm)", r"integrated turning $\psi^\pm$ (deg)")
    axes[3].set_xlim(0, 10)

    axes[1].legend(loc="upper left", bbox_to_anchor=(0.01, 0.92), fontsize=8.0, frameon=False)
    axes[3].legend(loc="upper left", bbox_to_anchor=(0.01, 0.92), fontsize=7.7, frameon=False)
    for ax, panel in zip(axes, "abcd"):
        ax.text(0.01, 0.99, panel, transform=ax.transAxes, fontsize=21, fontweight="bold", va="top")
    fig.suptitle(
        "Pretilted one-slit frame: carrier compliance redistributes the geometric release",
        fontsize=17,
        fontweight="bold",
    )
    fig.text(
        0.54,
        -0.012,
        r"Geometry-audited convention: $l_H^{\rm geom}=S=0.60W=7.50$ mm and $l_H^{\rm geom}/(L/2)=0.15$; "
        r"$f\equiv4(EI/L_c)/k_\alpha$. FE $\Theta$ is an included-angle proxy.",
        ha="center",
        va="top",
        fontsize=9.2,
    )
    fig.savefig(FIG / "01_one_unit_bending_stiffness_sweep_reference_style.png", dpi=400, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / "01_one_unit_bending_stiffness_sweep_reference_style.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_vertical_reference(ax: plt.Axes) -> None:
    ax.set_aspect("equal")
    ax.set_xlim(-0.65, 0.35)
    ax.set_ylim(-1.08, 1.08)
    ax.axis("off")
    ax.plot([0, 0], [-1, 1], color=COLORS["blue"], lw=4.2, solid_capstyle="round")
    ax.plot([-0.45, 0], [0, 0], color=COLORS["red"], lw=4.0, solid_capstyle="round")
    for p in ((0, -1), (0, 0), (0, 1)):
        ax.plot(*p, "o", color=COLORS["ink"], ms=5.0)
    ax.text(0.04, -1.0, r"$P^-$", va="center")
    ax.text(0.04, 1.0, r"$P^+$", va="center")
    ax.text(0.04, 0.0, r"$R$", va="center")
    ax.text(-0.47, 0.055, r"$H$", ha="right")
    draw_dimension(ax, -0.45, 0.0, -0.14, r"$l_H^{\rm truss}$")
    ax.text(-0.62, 0.92, r"paper rest state: $P^-\!\!-R-P^+$ is vertical and straight", fontsize=9.2)
    ax.text(-0.62, -0.80, r"closed slit-truss: $\theta=0$", fontsize=9.2)
    ax.text(-0.62, -0.94, r"no pretilt: $x_k=0$", fontsize=9.2)


def draw_two_slit_initial(ax: plt.Axes) -> None:
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.axis("off")
    # Physical-view convention: R points to +x and L points to -x.
    # The tuple order is (lower slit, upper slit).
    for x0, label, directions in ((-0.58, "RR", (1, 1)), (0.58, "RL", (1, -1))):
        ax.plot([x0, x0], [-1.0, 1.0], color=COLORS["blue"], lw=3.5, solid_capstyle="round")
        for y, direction in zip((-0.38, 0.38), directions):
            x1 = x0 + 0.34 * direction
            ax.plot([x0, x1], [y, y], color=COLORS["red"], lw=3.2, solid_capstyle="round")
            ax.plot(x0, y, "o", color=COLORS["ink"], ms=4.2)
        ax.text(x0, 1.05, label, ha="center", fontweight="bold", fontsize=11)
    ax.text(0.0, -1.08, "physical view: R/L is the cut side; opening lips are not frame segments", ha="center", fontsize=8.8)


def build_notation() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.25), constrained_layout=True, facecolor="white")
    draw_audited_geometry(axes[0])
    axes[0].set_title("Our pretilted specimen", fontsize=15, pad=9)
    draw_vertical_reference(axes[1])
    axes[1].set_title("Paper vertical-frame reference", fontsize=15, pad=9)
    draw_two_slit_initial(axes[2])
    axes[2].set_title("Two-slit initial configurations", fontsize=15, pad=9)
    for ax, panel in zip(axes, "abc"):
        ax.text(0.01, 0.99, panel, transform=ax.transAxes, fontsize=21, fontweight="bold", va="top")
    fig.savefig(FIG / "02_bending_angle_notation_one_and_two_slit.png", dpi=400, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / "02_bending_angle_notation_one_and_two_slit.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_all() -> None:
    configure_style()
    paths = load_paths()
    rigid_path = TAB / "geometry_audited_rigid_path.csv"
    if not rigid_path.exists():
        raise FileNotFoundError("Missing geometry_audited_rigid_path.csv")
    rigid = pd.read_csv(rigid_path)
    fe = load_fe()
    summarize(paths, rigid, fe)
    build_main(paths, rigid, fe)
    build_notation()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--factor", type=float)
    parser.add_argument("--rigid", action="store_true")
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--n", type=int, default=301)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    acted = False
    if args.factor is not None:
        if args.factor not in FACTORS:
            raise ValueError(f"factor must be one of {FACTORS}")
        compute_factor(float(args.factor), args.n)
        acted = True
    if args.rigid:
        compute_rigid(args.n)
        acted = True
    if args.plot:
        plot_all()
        acted = True
    if not acted:
        for factor in FACTORS:
            compute_factor(factor, args.n)
        compute_rigid(args.n)
        plot_all()


if __name__ == "__main__":
    main()
