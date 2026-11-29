"""Build the audited one-slit bending-stiffness figure and notation plate.

The legacy sweep stated 4*EI/L = f*k_alpha but inserted f*k_alpha/8
inside a half-energy that is multiplied by 1/2 at assembly.  Here the
coefficient is set to EI/L = f*k_alpha/4, so the assembled carrier term is
exactly U_b = 1/2*(EI/L)*psi**2.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, FancyArrowPatch
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "figures"
TAB = ROOT / "tables"
RUN = ROOT / "abaqus_verification"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(HERE))
import one_unit_bending_bifurcation_portable as model  # noqa: E402


FACTORS = (0.25, 1.0, 4.0, 16.0, 64.0)
COLORS = {
    "navy": "#0E1C3D",
    "ink_blue": "#1E3C70",
    "blue": "#3267B1",
    "soft_blue": "#7899BF",
    "stone": "#C3C0A0",
    "gold": "#E3A847",
    "orange": "#D67B2A",
    "red": "#B43C36",
    "green": "#119E7A",
    "magenta": "#A6419D",
    "ink": "#111111",
    "gray": "#777777",
    "pale": "#ECEAE6",
}
FACTOR_COLORS = [
    COLORS["navy"],
    COLORS["ink_blue"],
    COLORS["blue"],
    COLORS["soft_blue"],
    COLORS["gold"],
]


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.weight": "bold",
            "axes.titleweight": "bold",
            "axes.labelweight": "bold",
            "axes.linewidth": 1.15,
            "axes.unicode_minus": True,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def run_corrected_sweep() -> tuple[pd.DataFrame, pd.DataFrame]:
    path_cache = TAB / "one_unit_bending_stiffness_sweep_paths_energy_normalized.csv"
    summary_cache = TAB / "one_unit_bending_stiffness_sweep_summary_energy_normalized.csv"
    if path_cache.exists() and summary_cache.exists():
        return pd.read_csv(path_cache), pd.read_csv(summary_cache)
    paths: list[pd.DataFrame] = []
    summaries: list[dict[str, float]] = []
    for factor in FACTORS:
        # Correct assembly: 0.5*kb*psi^2 = 0.5*(EI/L)*psi^2.
        model.P = model.BendingParams(eb_coefficient_ratio_to_ka=factor / 4.0)
        closed, switch = model.closed_continuation(n=401)
        path = model.reachable_path(closed, switch)
        path = model.add_plot_coordinates(path[path["ok"] == True]).copy()
        path["EI_factor"] = factor
        path["four_EI_over_L_over_ka"] = factor
        path["EI_over_L"] = model.P.kb
        opened = path[path["branch"] == "open"]
        onset = float(opened["U2_mm"].min()) if not opened.empty else math.nan
        u2 = path["U2_mm"].to_numpy(float)
        theta = path["theta_deg"].to_numpy(float)
        slope = np.diff(theta) / np.diff(u2)
        summaries.append(
            {
                "EI_factor": factor,
                "four_EI_over_L_over_ka": factor,
                "EI_over_L": model.P.kb,
                "opening_onset_U2_mm": onset,
                "max_theta_slope_deg_per_mm": float(np.max(np.abs(slope))),
                "theta_at_10mm_deg": float(theta[-1]),
                "slit_x_at_10mm_mm": float(path["slit_x_mm"].iloc[-1]),
                "lower_psi_at_10mm_deg": float(path["psi_lower_deg"].iloc[-1]),
                "upper_psi_at_10mm_deg": float(path["psi_upper_deg"].iloc[-1]),
            }
        )
        paths.append(path)

    all_paths = pd.concat(paths, ignore_index=True)
    summary = pd.DataFrame(summaries)
    all_paths.to_csv(TAB / "one_unit_bending_stiffness_sweep_paths_energy_normalized.csv", index=False)
    summary.to_csv(TAB / "one_unit_bending_stiffness_sweep_summary_energy_normalized.csv", index=False)
    return all_paths, summary


def load_fe() -> pd.DataFrame:
    candidates = sorted(RUN.glob("*_timeseries.csv"))
    if not candidates:
        raise FileNotFoundError("Run the Abaqus ODB extractor before building the figure.")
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

    up = fe[["upper_tip_x", "upper_tip_y"]].to_numpy(float) - fe[["mouth_mid_x", "mouth_mid_y"]].to_numpy(float)
    lo = fe[["lower_tip_x", "lower_tip_y"]].to_numpy(float) - fe[["mouth_mid_x", "mouth_mid_y"]].to_numpy(float)
    cross = up[:, 0] * lo[:, 1] - up[:, 1] * lo[:, 0]
    dot = np.einsum("ij,ij->i", up, lo)
    included = np.abs(np.arctan2(cross, dot))
    fe["theta_fe_deg"] = np.degrees(included - included[0])
    fe["U2_mm"] = 100.0 * pd.to_numeric(fe["epsilon"], errors="coerce")
    # The reduced x coordinate is reflected relative to the FE drawing.
    fe["slit_x_reduced_mm"] = -(fe["mouth_mean_x"] - float(fe["mouth_mean_x"].iloc[0]))
    return fe


def draw_angle_schematic(ax: plt.Axes) -> None:
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.25)
    ax.set_ylim(-2.15, 2.15)
    ax.axis("off")

    p0 = np.array([-0.18, -1.85])
    b0 = np.array([-0.48, -0.85])
    r0 = np.array([-0.25, -0.20])
    s = np.array([0.58, 0.0])
    r1 = np.array([-0.12, 0.23])
    b1 = np.array([0.10, 0.92])
    p1 = np.array([-0.02, 1.85])

    for a, b in ((p0, b0), (b0, r0), (r1, b1), (b1, p1)):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=COLORS["blue"], lw=4, solid_capstyle="round")
    ax.plot([r0[0], s[0]], [r0[1], s[1]], color=COLORS["magenta"], lw=4, solid_capstyle="round")
    ax.plot([s[0], r1[0]], [s[1], r1[1]], color=COLORS["green"], lw=4, solid_capstyle="round")
    for q in (p0, b0, r0, s, r1, b1, p1):
        ax.plot(q[0], q[1], "o", ms=5, color=COLORS["ink"])

    ax.add_patch(Arc(b0, 0.55, 0.55, angle=0, theta1=72, theta2=132, color=COLORS["orange"], lw=2))
    ax.add_patch(Arc(b1, 0.55, 0.55, angle=0, theta1=250, theta2=305, color=COLORS["orange"], lw=2))
    ax.text(-0.93, -0.83, r"$\psi^- = \beta_b^- - \beta_a^-$", color=COLORS["orange"], fontsize=11)
    ax.text(0.20, 1.04, r"$\psi^+ = \beta_b^+ - \beta_a^+$", color=COLORS["orange"], fontsize=11)

    ax.add_patch(Arc(s, 0.78, 0.78, angle=0, theta1=166, theta2=195, color=COLORS["red"], lw=2.2))
    ax.text(0.66, -0.40, r"opening $\Theta$", color=COLORS["red"], fontsize=11, ha="center")
    ax.text(-0.92, 1.82, r"CCW turn: $\psi>0$", fontsize=10, color=COLORS["ink"])
    ax.text(-0.92, 1.56, r"$U_b=\frac{1}{2}\frac{EI}{L}\psi^2$", fontsize=11, color=COLORS["ink"])


def style_axis(ax: plt.Axes, xlabel: str, ylabel: str) -> None:
    ax.set_xlabel(xlabel, fontsize=13)
    ax.set_ylabel(ylabel, fontsize=13)
    ax.grid(axis="both", color="#C9C9C9", lw=0.7, alpha=0.45)
    ax.axhline(0.0, color=COLORS["gray"], lw=0.8)
    ax.tick_params(direction="out", labelsize=11, length=4.5, width=1.0)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontweight("bold")
    for spine in ax.spines.values():
        spine.set_color(COLORS["ink"])
        spine.set_linewidth(1.15)


def build_main_figure(paths: pd.DataFrame, summary: pd.DataFrame, fe: pd.DataFrame) -> None:
    rigid = model.add_plot_coordinates(model.rigid_path())
    fig, axes = plt.subplots(1, 4, figsize=(18.2, 5.0), constrained_layout=True, facecolor="white")

    draw_angle_schematic(axes[0])
    axes[0].set_title("Angle definitions", fontsize=16, pad=10)

    axes[1].plot(rigid["U2_mm"], rigid["theta_deg"], "--", color=COLORS["ink"], lw=2.3, label="rigid carrier")
    axes[2].plot(rigid["U2_mm"], rigid["slit_x_mm"], "--", color=COLORS["ink"], lw=2.3, label="rigid carrier")
    for color, factor in zip(FACTOR_COLORS, FACTORS):
        d = paths[paths["EI_factor"].eq(factor)]
        label = rf"$f={factor:g}$"
        axes[1].plot(d["U2_mm"], d["theta_deg"], color=color, lw=2.1, label=label)
        axes[2].plot(d["U2_mm"], d["slit_x_mm"], color=color, lw=2.1, label=label)

    stride = max(1, len(fe) // 28)
    axes[1].scatter(
        fe["U2_mm"].iloc[::stride],
        fe["theta_fe_deg"].iloc[::stride],
        s=22,
        marker="o",
        facecolor="white",
        edgecolor=COLORS["red"],
        linewidth=1.2,
        zorder=5,
        label="Abaqus rerun",
    )
    axes[2].scatter(
        fe["U2_mm"].iloc[::stride],
        fe["slit_x_reduced_mm"].iloc[::stride],
        s=22,
        marker="o",
        facecolor="white",
        edgecolor=COLORS["red"],
        linewidth=1.2,
        zorder=5,
        label="Abaqus rerun",
    )

    onset_fe = fe.loc[fe["tip_opening_y_norm_depth"].gt(0.05), "U2_mm"]
    if not onset_fe.empty:
        ufe = float(onset_fe.iloc[0])
        for ax in (axes[1], axes[2]):
            ax.axvline(ufe, color=COLORS["red"], lw=1.0, ls=":")
        axes[1].annotate(
            rf"FE release $U_2={ufe:.2f}$ mm",
            xy=(ufe, 0.0),
            xytext=(5.3, 3.0),
            arrowprops={"arrowstyle": "->", "color": COLORS["red"], "lw": 1.1},
            color=COLORS["red"],
            fontsize=10,
        )

    axes[1].set_title("Slit opening", fontsize=16, pad=10)
    axes[2].set_title("Mouth translation", fontsize=16, pad=10)
    style_axis(axes[1], r"top compression $U_2$ (mm)", r"opening $\Theta$ (deg)")
    style_axis(axes[2], r"top compression $U_2$ (mm)", r"opening-favoured $\Delta x_s$ (mm)")
    axes[1].set_xlim(0, 10)
    axes[2].set_xlim(0, 10)
    axes[1].set_ylim(bottom=-1)
    axes[2].set_ylim(bottom=-1)

    for color, factor in zip((COLORS["ink_blue"], COLORS["blue"], COLORS["gold"]), (1.0, 16.0, 64.0)):
        d = paths[paths["EI_factor"].eq(factor)]
        axes[3].plot(d["U2_mm"], d["psi_lower_deg"], color=color, lw=2.1, label=rf"$\psi^-$, $f={factor:g}$")
        axes[3].plot(d["U2_mm"], d["psi_upper_deg"], color=color, lw=1.7, ls=":", label=rf"$\psi^+$, $f={factor:g}$")
    axes[3].set_title("Carrier bending", fontsize=16, pad=10)
    style_axis(axes[3], r"top compression $U_2$ (mm)", r"turning angle $\psi^\pm$ (deg)")
    axes[3].set_xlim(0, 10)

    legend = axes[1].legend(loc="upper left", fontsize=8.5, frameon=False, ncol=1)
    for t in legend.get_texts():
        t.set_fontweight("bold")
    legend = axes[3].legend(loc="best", fontsize=8.0, frameon=False, ncol=1)
    for t in legend.get_texts():
        t.set_fontweight("bold")

    for ax, panel in zip(axes, "abcd"):
        ax.text(-0.13, 1.08, panel, transform=ax.transAxes, fontsize=22, fontweight="bold", va="top")

    fig.text(
        0.52,
        -0.015,
        r"$f\equiv4EI/(Lk_\alpha)$. Abaqus markers verify the inherited continuum specimen; "
        r"the $\Theta_{\rm FE}$ marker is the change in the included angle of the two tip-to-mouth rays.",
        ha="center",
        va="top",
        fontsize=9.5,
        color=COLORS["ink"],
    )
    fig.savefig(FIG / "01_one_unit_bending_stiffness_sweep_reference_style.png", dpi=400, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / "01_one_unit_bending_stiffness_sweep_reference_style.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def unit_cell(ax: plt.Axes, y0: float, sigma: int, upper: bool, label: str) -> None:
    x0 = 0.0
    y = y0
    s = np.array([x0 + (0.74 if sigma < 0 else -0.74), y])
    if upper:
        rminus = np.array([x0, y - 0.20])
        rplus = np.array([x0, y + 0.20])
        ax.plot([rminus[0], s[0]], [rminus[1], s[1]], color=COLORS["green"], lw=3.4)
        ax.plot([s[0], rplus[0]], [s[1], rplus[1]], color=COLORS["magenta"], lw=3.4)
        ax.text(s[0] + 0.05 * np.sign(s[0] + 1e-9), y + 0.28, r"$\rho_{2+}=\gamma_2+\sigma_2\Theta_2$", fontsize=10, ha="center")
        ax.text(x0 - 0.04, y - 0.42, r"$\rho_{2-}=\gamma_2$", fontsize=10, ha="center")
    else:
        rminus = np.array([x0, y - 0.20])
        rplus = np.array([x0, y + 0.20])
        ax.plot([rminus[0], s[0]], [rminus[1], s[1]], color=COLORS["magenta"], lw=3.4)
        ax.plot([s[0], rplus[0]], [s[1], rplus[1]], color=COLORS["green"], lw=3.4)
        ax.text(s[0] + 0.05 * np.sign(s[0] + 1e-9), y - 0.42, r"$\rho_{1-}=\gamma_1-\sigma_1\Theta_1$", fontsize=10, ha="center")
        ax.text(x0 - 0.04, y + 0.36, r"$\rho_{1+}=\gamma_1$", fontsize=10, ha="center")
    for q in (rminus, rplus, s):
        ax.plot(q[0], q[1], "o", ms=4.8, color=COLORS["ink"])
    ax.text(-1.12, y, label, fontsize=12, va="center")


def build_notation_figure() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.2), constrained_layout=True, facecolor="white")

    draw_angle_schematic(axes[0])
    axes[0].set_title("One slit: independent angles", fontsize=16, pad=10)
    axes[0].text(-1.08, -2.05, r"$\Theta$: lip-to-lip opening; $\psi^\pm$: carrier centerline turning", fontsize=10)

    axes[1].set_aspect("equal")
    axes[1].set_xlim(-1.4, 1.4)
    axes[1].set_ylim(-2.15, 2.15)
    axes[1].axis("off")
    axes[1].set_title("Two slits: local opening rules", fontsize=16, pad=10)
    unit_cell(axes[1], -0.85, -1, False, "lower slit")
    unit_cell(axes[1], 0.85, +1, True, "upper slit")
    axes[1].text(0.0, -1.70, r"$\gamma_j=\varphi_j+\delta_j$,  $\Theta_j\geq0$", fontsize=12, ha="center")

    axes[2].axis("off")
    axes[2].set_title("RR/RL sign crosswalk", fontsize=16, pad=10)
    cell_text = [
        ["RR", r"$(-1,-1)$", r"$\rho_{1-}=\gamma_1+\Theta_1$", r"$\rho_{2+}=\gamma_2-\Theta_2$"],
        ["RL", r"$(-1,+1)$", r"$\rho_{1-}=\gamma_1+\Theta_1$", r"$\rho_{2+}=\gamma_2+\Theta_2$"],
    ]
    table = axes[2].table(
        cellText=cell_text,
        colLabels=["case", r"$(\sigma_1,\sigma_2)$", "lower moving lip", "upper moving lip"],
        loc="center",
        cellLoc="center",
        colLoc="center",
        colWidths=[0.13, 0.24, 0.34, 0.34],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.05, 2.0)
    for (row, col), cell in table.get_celld().items():
        cell.set_linewidth(0.8)
        cell.set_edgecolor(COLORS["gray"])
        cell.set_text_props(fontweight="bold")
        if row == 0:
            cell.set_facecolor(COLORS["pale"])
    axes[2].text(
        0.50,
        0.18,
        r"Each carrier: $\psi_{j\pm}=\mathrm{wrap}(\beta_{j\pm,b}-\beta_{j\pm,a})$" "\n"
        r"$\psi>0$: CCW turn along the material path; $\psi<0$: CW turn.",
        transform=axes[2].transAxes,
        ha="center",
        va="center",
        fontsize=10.5,
    )
    for ax, panel in zip(axes, "abc"):
        ax.text(-0.18, 1.06, panel, transform=ax.transAxes, fontsize=22, fontweight="bold", va="top")
    fig.savefig(FIG / "02_bending_angle_notation_one_and_two_slit.png", dpi=400, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG / "02_bending_angle_notation_one_and_two_slit.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def write_audits(paths: pd.DataFrame, summary: pd.DataFrame, fe: pd.DataFrame) -> None:
    legacy = pd.read_csv(TAB / "one_unit_bending_stiffness_sweep_summary_original.csv")
    audit = legacy.merge(summary, on="EI_factor", suffixes=("_legacy", "_corrected"))
    audit.to_csv(TAB / "energy_normalization_audit.csv", index=False)

    metrics = []
    x_fe = fe["U2_mm"].to_numpy(float)
    theta_fe = fe["theta_fe_deg"].to_numpy(float)
    mouth_fe = fe["slit_x_reduced_mm"].to_numpy(float)
    for factor in FACTORS:
        d = paths[paths["EI_factor"].eq(factor)].sort_values("U2_mm")
        x = d["U2_mm"].to_numpy(float)
        theta = np.interp(x_fe, x, d["theta_deg"].to_numpy(float))
        mouth = np.interp(x_fe, x, d["slit_x_mm"].to_numpy(float))
        metrics.append(
            {
                "EI_factor": factor,
                "theta_proxy_RMSE_deg": float(np.sqrt(np.mean((theta - theta_fe) ** 2))),
                "mouth_motion_RMSE_mm": float(np.sqrt(np.mean((mouth - mouth_fe) ** 2))),
                "comparison_range_U2_mm": float(x_fe.max()),
                "note": "Theta_FE is an included-angle proxy, not an identity-calibrated generalized coordinate",
            }
        )
    pd.DataFrame(metrics).to_csv(TAB / "analytical_vs_abaqus_rerun_metrics.csv", index=False)

    release = fe[fe["tip_opening_y_norm_depth"].gt(0.05)]
    peak_i = fe["reaction_compressive"].astype(float).idxmax()
    out = {
        "job": sorted(RUN.glob("*.odb"))[-1].stem if list(RUN.glob("*.odb")) else None,
        "loading_frames": int(len(fe)),
        "developed_opening_U2_mm": float(release["U2_mm"].iloc[0]) if not release.empty else None,
        "developed_opening_strain": float(release["epsilon"].iloc[0]) if not release.empty else None,
        "peak_force": float(fe.loc[peak_i, "reaction_compressive"]),
        "peak_force_strain": float(fe.loc[peak_i, "epsilon"]),
        "max_loading_KE_IE_after_frame10": float(fe.loc[fe["frame"].gt(10), "KE_IE_ratio"].max()),
        "max_full_cycle_KE_IE_after_frame10": float(
            pd.read_csv(sorted(RUN.glob("*_timeseries.csv"))[-1])
            .loc[lambda d: d["frame"].gt(10), "KE_IE_ratio"]
            .max()
        ),
        "max_incremental_included_angle_deg": float(fe["theta_fe_deg"].max()),
        "max_opening_norm_depth": float(fe["tip_opening_y_norm_depth"].max()),
    }
    (TAB / "abaqus_rerun_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    previous_path = TAB / "abaqus_previous_20260717_timeseries.csv"
    if previous_path.exists():
        previous = pd.read_csv(previous_path)
        previous = previous[previous["phase"].eq("loading")].copy().sort_values("epsilon")
        eps_new = fe["epsilon"].to_numpy(float)
        eps_old = previous["epsilon"].to_numpy(float)
        comparison = {}
        for col in ("reaction_compressive", "tip_opening_y_norm_depth", "mouth_mean_x", "KE_IE_ratio"):
            a = fe[col].to_numpy(float)
            b = np.interp(eps_new, eps_old, previous[col].to_numpy(float))
            comparison[f"{col}_max_abs_difference"] = float(np.nanmax(np.abs(a - b)))
            comparison[f"{col}_RMSE"] = float(np.sqrt(np.nanmean((a - b) ** 2)))
        old_release = previous.loc[previous["tip_opening_y_norm_depth"].gt(0.05), "epsilon"]
        comparison["developed_opening_strain_previous"] = float(old_release.iloc[0]) if not old_release.empty else None
        comparison["developed_opening_strain_rerun"] = out["developed_opening_strain"]
        comparison["developed_opening_strain_difference"] = (
            out["developed_opening_strain"] - float(old_release.iloc[0])
            if out["developed_opening_strain"] is not None and not old_release.empty
            else None
        )
        (TAB / "abaqus_rerun_vs_previous.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")


def main() -> None:
    configure_style()
    paths, summary = run_corrected_sweep()
    fe = load_fe()
    fe.to_csv(TAB / "abaqus_rerun_loading_with_angle_proxy.csv", index=False)
    build_main_figure(paths, summary, fe)
    build_notation_figure()
    write_audits(paths, summary, fe)


if __name__ == "__main__":
    main()
