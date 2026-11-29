"""No-refit stiffness sweep for the one-unit condensed beam-bending model."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import one_unit_bending_bifurcation as model


HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
TAB = HERE / "tables"
FACTORS = (0.25, 1.0, 4.0, 16.0, 64.0)


def run_factor(factor: float) -> tuple[pd.DataFrame, dict[str, float]]:
    model.P = model.BendingParams(eb_coefficient_ratio_to_ka=factor / 8.0)
    closed, switch = model.closed_continuation(n=401)
    path = model.reachable_path(closed, switch)
    path = model.add_plot_coordinates(path[path["ok"] == True]).copy()
    path["EI_factor"] = factor
    path["four_EI_over_L_over_ka"] = factor
    path["kb_energy_coefficient"] = model.P.kb
    opened = path[path["branch"] == "open"]
    onset = float(opened["U2_mm"].min()) if not opened.empty else np.nan
    theta = path["theta_deg"].to_numpy(float)
    u2 = path["U2_mm"].to_numpy(float)
    slope = np.diff(theta) / np.diff(u2)
    summary = {
        "EI_factor": factor,
        "four_EI_over_L_over_ka": factor,
        "kb_energy_coefficient": model.P.kb,
        "opening_onset_U2_mm": onset,
        "max_theta_step_deg": float(np.max(np.abs(np.diff(theta)))) if len(theta) > 1 else np.nan,
        "max_theta_slope_deg_per_mm": float(np.max(np.abs(slope))) if len(slope) else np.nan,
        "theta_at_10mm_deg": float(theta[-1]),
        "slit_x_at_10mm_mm": float(path["slit_x_mm"].iloc[-1]),
        "lower_psi_at_10mm_deg": float(path["psi_lower_deg"].iloc[-1]),
        "upper_psi_at_10mm_deg": float(path["psi_upper_deg"].iloc[-1]),
    }
    return path, summary


def main() -> None:
    paths: list[pd.DataFrame] = []
    summaries: list[dict[str, float]] = []
    for factor in FACTORS:
        path, summary = run_factor(factor)
        paths.append(path)
        summaries.append(summary)
    all_paths = pd.concat(paths, ignore_index=True)
    summary = pd.DataFrame(summaries)
    all_paths.to_csv(TAB / "one_unit_bending_stiffness_sweep_paths.csv", index=False)
    summary.to_csv(TAB / "one_unit_bending_stiffness_sweep_summary.csv", index=False)
    (TAB / "one_unit_bending_stiffness_sweep_summary.json").write_text(
        json.dumps(summaries, indent=2), encoding="utf-8"
    )

    rigid = model.add_plot_coordinates(model.rigid_path())
    colors = plt.cm.viridis(np.linspace(0.08, 0.88, len(FACTORS)))
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.8), constrained_layout=True)
    axes[0].plot(rigid["U2_mm"], rigid["theta_deg"], "--", color="black", lw=2.2, label="rigid carrier")
    axes[1].plot(rigid["U2_mm"], rigid["slit_x_mm"], "--", color="black", lw=2.2, label="rigid carrier")
    for color, factor in zip(colors, FACTORS):
        data = all_paths[all_paths["EI_factor"] == factor]
        label = rf"$4EI/L={factor:g}k_\alpha$"
        axes[0].plot(data["U2_mm"], data["theta_deg"], color=color, lw=2.0, label=label)
        axes[1].plot(data["U2_mm"], data["slit_x_mm"], color=color, lw=2.0, label=label)
        axes[2].plot(data["U2_mm"], data["psi_lower_deg"], color=color, lw=2.0, label=label)
        axes[2].plot(data["U2_mm"], data["psi_upper_deg"], color=color, lw=1.3, ls=":")
    axes[0].set_title("A. Slit opening branch")
    axes[0].set_ylabel(r"opening $\Theta$ [deg]")
    axes[1].set_title("B. Slit lateral motion")
    axes[1].set_ylabel(r"mouth $\Delta x_s$ [mm]")
    axes[2].set_title("C. Beam bending absorbed by carriers")
    axes[2].set_ylabel(r"bending $\psi$ [deg]")
    axes[2].text(0.02, 0.04, "solid: lower; dotted: upper", transform=axes[2].transAxes, fontsize=8)
    for ax in axes:
        ax.set_xlabel(r"top compression $U_2$ [mm]")
        ax.set_xlim(0.0, 10.0)
        ax.axhline(0.0, color="0.5", lw=0.8)
        ax.grid(alpha=0.20)
        ax.legend(fontsize=7.2, loc="best")
    fig.suptitle("One-unit stiffness sweep: soft distributed bending smooths the slit snap", fontweight="bold")
    fig.savefig(FIG / "one_unit_bending_stiffness_sweep.png", dpi=320)
    fig.savefig(FIG / "one_unit_bending_stiffness_sweep.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
