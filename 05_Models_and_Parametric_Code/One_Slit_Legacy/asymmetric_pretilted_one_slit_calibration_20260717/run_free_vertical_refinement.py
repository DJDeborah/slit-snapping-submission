from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import asymmetric_reduced_model as model


ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
TAB = ROOT / "tables"
TAN5 = math.tan(math.radians(5.0))
CASES = [
    ("opening_favored_yplus05pctL", model.Params(lx=TAN5, kink_y_ratio=0.05), "#d95f02"),
    ("reverse_control_yplus05pctL", model.Params(lx=-TAN5, kink_y_ratio=0.05), "#1b9e77"),
]


def paths_and_summary() -> tuple[pd.DataFrame, pd.DataFrame]:
    paths = []
    summaries = []
    for case, params, _ in CASES:
        path_file = TAB / f"{case}_free_vertical_path.csv"
        if path_file.exists():
            path = pd.read_csv(path_file)
            full_closed_name = "open_free_y_closed_path.csv" if case.startswith("opening") else "reverse_free_y_closed_path.csv"
            full_closed_file = TAB / full_closed_name
            closed_source = pd.read_csv(full_closed_file) if full_closed_file.exists() else path
            closed = closed_source[(closed_source["branch"] == "closed") & (closed_source["ok"] == True)]
            opened = path[(path["branch"] == "open") & (path["ok"] == True)]
            g = closed["g_theta"].to_numpy(float)
            eps = closed["eps"].to_numpy(float)
            switch = math.nan
            for index in range(len(g) - 1):
                if g[index] >= 0.0 > g[index + 1]:
                    switch = eps[index] - g[index] * (eps[index + 1] - eps[index]) / (g[index + 1] - g[index])
                    break
            summary = {
                "case": case,
                "kink_y_ratio": params.kink_y_ratio,
                "lx": params.lx,
                "switch_eps_closed_gtheta": switch,
                "first_open_eps": float(opened["eps"].min()) if not opened.empty else math.nan,
                "max_open_theta": float(opened["theta"].max()) if not opened.empty else math.nan,
                "min_open_lambda": float(opened["min_eig"].min()) if not opened.empty else math.nan,
                "max_abs_v": float(path.loc[path["ok"] == True, "v"].abs().max()),
                "open_count": int(len(opened)),
            }
        else:
            path, summary = model.continuation_free_vertical(case, params, n=501)
            path.to_csv(path_file, index=False)
        paths.append(path)
        summaries.append(summary)
    all_paths = pd.concat(paths, ignore_index=True)
    all_summary = pd.DataFrame(summaries)
    all_paths.to_csv(TAB / "active_set_continuation_paths_free_vertical.csv", index=False)
    all_summary.to_csv(TAB / "active_set_continuation_summary_free_vertical.csv", index=False)
    return all_paths, all_summary


def inventories() -> pd.DataFrame:
    output = TAB / "all_equilibrium_roots_free_vertical.csv"
    if output.exists():
        return pd.read_csv(output)
    eps_values = np.linspace(0.0, 0.10, 101)
    roots = []
    for case, params, _ in CASES:
        roots.append(model.root_inventory_free_vertical(case, params, eps_values))
    frame = pd.concat(roots, ignore_index=True)
    frame.to_csv(output, index=False)
    return frame


def position_sensitivity_free_vertical() -> pd.DataFrame:
    rows = []
    for ratio in (0.0, 0.025, 0.05, 0.10):
        for physical, lx in (("opening_favored", TAN5), ("reverse_control", -TAN5)):
            _, summary = model.closed_continuation_free_vertical(f"{physical}_y{ratio}", model.Params(lx=lx, kink_y_ratio=ratio), n=401)
            rows.append(summary)
    result = pd.DataFrame(rows)
    result.to_csv(TAB / "kink_position_sensitivity_free_vertical.csv", index=False)
    return result


def plots(paths: pd.DataFrame, roots: pd.DataFrame, summary: pd.DataFrame, sensitivity: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 2, figsize=(11.2, 9.8), sharex="col", constrained_layout=True)
    for column, (case, _, color) in enumerate(CASES):
        inv = roots[roots["case"] == case]
        path = paths[(paths["case"] == case) & (paths["ok"] == True)]
        bad = inv[~inv["physical"]]
        closed = inv[(inv["branch"] == "closed") & inv["physical"]]
        opened = inv[(inv["branch"] == "open") & inv["physical"]]
        for row, variable, label in ((0, "u", "horizontal coordinate u"), (1, "v", "vertical redistribution v"), (2, "theta", r"total opening $\theta$")):
            axes[row, column].scatter(bad["eps"], bad[variable], s=5, color="0.82", alpha=0.32, label="screened roots" if row == 0 else None)
            axes[row, column].scatter(closed["eps"], closed[variable], s=8, color="#5e3c99", label="closed stable/admissible" if row == 0 else None)
            axes[row, column].scatter(opened["eps"], opened[variable], s=8, color="#1b9e77", label="open stable/admissible" if row == 0 else None)
            axes[row, column].plot(path["eps"], path[variable], color="black", lw=2.0, label="reachable path" if row == 0 else None)
            axes[row, column].set_ylabel(label)
            axes[row, column].grid(alpha=0.20)
            axes[row, column].set_xlim(0.0, 0.10)
        axes[0, column].set_title(case.replace("_", " "), color=color, fontweight="bold")
        axes[2, column].set_xlabel(r"strain $\epsilon$")
    axes[0, 0].legend(fontsize=7, loc="upper left")
    fig.suptitle("Strict asymmetric root atlas: horizontal, vertical, and opening coordinates", fontweight="bold")
    fig.savefig(FIG / "03_asymmetric_bifurcation_root_atlas_free_vertical.png", dpi=320)
    fig.savefig(FIG / "03_asymmetric_bifurcation_root_atlas_free_vertical.pdf")
    plt.close(fig)

    affine = pd.read_csv(TAB / "active_set_continuation_summary.csv")
    affine = affine[affine["kink_y_ratio"] == 0.05][["case", "switch_eps_closed_gtheta"]].rename(columns={"switch_eps_closed_gtheta": "affine_vertical_event"})
    compare = summary.merge(affine, on="case", how="left")
    compare["free_vertical_shift"] = compare["switch_eps_closed_gtheta"] - compare["affine_vertical_event"]
    compare.to_csv(TAB / "affine_vs_free_vertical_model_comparison.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    for case, _, color in CASES:
        path = paths[(paths["case"] == case) & (paths["ok"] == True)]
        axes[0].plot(path["eps"], path["v"], color=color, lw=2.0, label=case.replace("_", " "))
    axes[0].axhline(0.0, color="0.45", lw=0.8)
    axes[0].set_xlabel(r"strain $\epsilon$")
    axes[0].set_ylabel("equilibrated vertical redistribution v")
    axes[0].legend(fontsize=7)
    opening = sensitivity[sensitivity["case"].str.startswith("opening")]
    axes[1].plot(100 * opening["kink_y_ratio"], opening["switch_eps_closed_gtheta"], "o-", color="#d95f02", lw=2.2)
    axes[1].set_xlabel("upward kink shift (% of L)")
    axes[1].set_ylabel(r"opening event $\epsilon_o$")
    axes[1].text(0.03, 0.07, "reverse-control: no opening through $\\epsilon=0.10$", transform=axes[1].transAxes, color="#1b9e77", fontsize=9)
    for ax in axes:
        ax.grid(alpha=0.22)
    fig.suptitle("Vertical-equilibrium refinement and kink-position sensitivity", fontweight="bold")
    fig.savefig(FIG / "02_kink_position_sensitivity_free_vertical.png", dpi=300)
    fig.savefig(FIG / "02_kink_position_sensitivity_free_vertical.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 6.8), sharex="col", constrained_layout=True)
    for column, (case, _, color) in enumerate(CASES):
        path = paths[(paths["case"] == case) & (paths["ok"] == True)]
        closed = path[path["branch"] == "closed"]
        opened = path[path["branch"] == "open"]
        axes[0, column].plot(closed["eps"], closed["g_theta"], color="#5e3c99", lw=2.0, label=r"closed $g_\theta$")
        axes[0, column].axhline(0.0, color="0.35", lw=0.8)
        axes[1, column].plot(opened["eps"], opened["min_eig"], color="#1b9e77", lw=2.0, label=r"open $\lambda_{min}$")
        axes[1, column].axhline(0.0, color="0.35", lw=0.8)
        axes[0, column].set_title(case.replace("_", " "), color=color, fontweight="bold")
        axes[0, column].set_ylabel("closed reaction")
        axes[1, column].set_ylabel("open stability")
        axes[1, column].set_xlabel(r"strain $\epsilon$")
        for ax in axes[:, column]:
            ax.grid(alpha=0.20)
            ax.legend(fontsize=8)
    fig.suptitle("Three-coordinate unilateral and stability criteria", fontweight="bold")
    fig.savefig(FIG / "04_active_set_criteria_free_vertical.png", dpi=300)
    fig.savefig(FIG / "04_active_set_criteria_free_vertical.pdf")
    plt.close(fig)


def main() -> None:
    paths, summary = paths_and_summary()
    roots = inventories()
    sensitivity = position_sensitivity_free_vertical()
    plots(paths, roots, summary, sensitivity)
    print(summary.to_string(index=False))
    print("root rows", len(roots))


if __name__ == "__main__":
    main()
