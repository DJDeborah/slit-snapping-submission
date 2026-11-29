from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parents[1] / "outputs" / "pretilted_kink_slit_position_5level_20260717"
sys.path.insert(0, str(ROOT if (ROOT / "asymmetric_reduced_model.py").exists() else SOURCE))
from asymmetric_reduced_model import Params, closed_continuation_free_vertical  # noqa: E402


EPS_MAX = 0.08
HALF_HEIGHT_MM = 50.0
TOTAL_HEIGHT_MM = 100.0
X_VALUES_MM = np.arange(-10.0, 10.0001, 2.5)
Y_VALUES_MM = np.array([-20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0, 24.5])


def centers_to_edges(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    mids = 0.5 * (values[:-1] + values[1:])
    return np.r_[values[0] - (mids[0] - values[0]), mids, values[-1] + (values[-1] - mids[-1])]


def solve_grid() -> pd.DataFrame:
    rows = []
    for y_mm in Y_VALUES_MM:
        for x_mm in X_VALUES_MM:
            # The reduced horizontal coordinate is reflected relative to the
            # physical FE frame coordinate used in the geometry plot.
            lx = -x_mm / HALF_HEIGHT_MM
            ratio = y_mm / TOTAL_HEIGHT_MM
            params = Params(lx=lx, kink_y_ratio=ratio)
            case = f"x{x_mm:+06.2f}_y{y_mm:+06.2f}"
            frame, summary = closed_continuation_free_vertical(case, params, eps_max=EPS_MAX, n=161)
            valid = frame[frame["ok"].fillna(False).astype(bool)]
            switch = float(summary["switch_eps_closed_gtheta"])
            reached_horizon = bool(not valid.empty and abs(float(valid.iloc[-1]["eps"]) - EPS_MAX) < 1e-9)
            g_at_horizon = float(valid.iloc[-1]["g_theta"]) if reached_horizon else math.nan
            neutral = bool(abs(x_mm) < 1.0e-12)
            snap = bool((not neutral) and reached_horizon and np.isfinite(switch) and switch <= EPS_MAX)
            if neutral:
                state = "neutral x=0; branch-selection sensitive"
                class_code = 2
            elif snap:
                state = "snap/open branch reached"
                class_code = 1
            else:
                state = "closed through epsilon_max"
                class_code = 0
            rows.append({
                "physical_kink_x_mm": x_mm,
                "physical_kink_y_mm": y_mm,
                "equivalent_signed_pretilt_deg": math.degrees(math.atan2(x_mm, HALF_HEIGHT_MM)),
                "reduced_lx": lx,
                "kink_y_ratio": ratio,
                "upper_span_mm": HALF_HEIGHT_MM - y_mm,
                "lower_span_mm": HALF_HEIGHT_MM + y_mm,
                "epsilon_max": EPS_MAX,
                "analytical_active_set_switch_epsilon": switch,
                "g_theta_at_epsilon_max": g_at_horizon,
                "closed_continuation_reached_horizon": reached_horizon,
                "primitive_snap_binary": int(snap),
                "primitive_class_code": class_code,
                "primitive_state": state,
            })
    frame = pd.DataFrame(rows)
    (ROOT / "tables").mkdir(parents=True, exist_ok=True)
    frame.to_csv(ROOT / "tables" / "coarse_kink_xy_snap_map.csv", index=False)
    return frame


def plot_grid(frame: pd.DataFrame) -> None:
    (ROOT / "figures").mkdir(parents=True, exist_ok=True)
    binary = frame.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="primitive_snap_binary").loc[Y_VALUES_MM, X_VALUES_MM]
    classes = frame.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="primitive_class_code").loc[Y_VALUES_MM, X_VALUES_MM]
    switch = frame.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="analytical_active_set_switch_epsilon").loc[Y_VALUES_MM, X_VALUES_MM]
    x_edges = centers_to_edges(X_VALUES_MM)
    y_edges = centers_to_edges(Y_VALUES_MM)
    X, Y = np.meshgrid(X_VALUES_MM, Y_VALUES_MM)
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.8), constrained_layout=True)

    binary_cmap = ListedColormap(["#d9d9d9", "#1b9e77", "#fdae6b"])
    mesh = axes[0].pcolormesh(x_edges, y_edges, classes.to_numpy(float), cmap=binary_cmap,
                              norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5], binary_cmap.N), shading="flat")
    axes[0].contour(X, Y, binary.to_numpy(float), levels=[0.5], colors="#2b2b2b", linewidths=1.4)
    cbar = fig.colorbar(mesh, ax=axes[0], ticks=[0, 1, 2], shrink=0.82)
    cbar.ax.set_yticklabels(["closed", "snap/open", "x=0 neutral"])
    axes[0].set_title(r"Primitive binary map: reachable open branch by $\epsilon=0.08$", fontweight="bold")

    switch_values = switch.to_numpy(float)
    switch_values[classes.to_numpy(int) == 2] = np.nan
    masked = np.ma.masked_invalid(switch_values)
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#d9d9d9")
    mesh2 = axes[1].pcolormesh(x_edges, y_edges, masked, cmap=cmap, vmin=0.03, vmax=EPS_MAX, shading="flat")
    axes[1].contour(X, Y, binary.to_numpy(float), levels=[0.5], colors="#2b2b2b", linewidths=1.4)
    fig.colorbar(mesh2, ax=axes[1], shrink=0.82, label=r"analytical switch strain $\epsilon$")
    axes[1].set_title("Switch strain; gray cells stay closed through the loading window", fontweight="bold")

    fe_points = [
        (-4.374433, 5.0, "open", "*", "#006d2c"),
        (-4.374433, 10.0, "open", "*", "#006d2c"),
        (-4.374433, 22.5, "mouth flare; tip closed", "^", "#e6550d"),
        (-4.374433, 24.5, "all lips closed", "X", "#b2182b"),
        (+4.374433, 5.0, "closed", "X", "#b2182b"),
        (+4.374433, 10.0, "closed", "X", "#b2182b"),
    ]
    for ax in axes:
        used = set()
        for x_mm, y_mm, label, marker, color in fe_points:
            legend_label = f"FE: {label}" if label not in used else None
            used.add(label)
            ax.scatter(x_mm, y_mm, marker=marker, s=105, color=color, edgecolor="white", linewidth=0.8,
                       zorder=5, label=legend_label)
        ax.axvline(0.0, color="0.4", lw=0.7)
        ax.axhline(0.0, color="0.4", lw=0.7)
        ax.set_xlim(x_edges[0], x_edges[-1])
        ax.set_ylim(y_edges[0], min(y_edges[-1], 25.0))
        ax.set_xlabel(r"physical kink coordinate $x_k$ (mm); slit is on left")
        ax.set_ylabel(r"physical kink/slit coordinate $y_k$ (mm)")
        ax.set_xticks(X_VALUES_MM)
        ax.set_yticks(Y_VALUES_MM)
        ax.grid(color="white", alpha=0.25, lw=0.6)
    axes[0].legend(fontsize=7.2, loc="lower left")
    fig.suptitle("Coarse two-parameter kink-position map with Abaqus anchors", fontweight="bold")
    fig.savefig(ROOT / "figures" / "00_coarse_kink_xy_snap_binary_map.png", dpi=320)
    fig.savefig(ROOT / "figures" / "00_coarse_kink_xy_snap_binary_map.pdf")
    plt.close(fig)


def summarize(frame: pd.DataFrame) -> None:
    rows = []
    for y_mm, group in frame.groupby("physical_kink_y_mm", sort=True):
        snapped = group[group["primitive_class_code"] == 1]
        neutral = group[group["primitive_class_code"] == 2]
        rows.append({
            "physical_kink_y_mm": y_mm,
            "snap_cell_count": len(snapped),
            "closed_cell_count": int((group["primitive_class_code"] == 0).sum()),
            "neutral_cell_count": len(neutral),
            "snap_x_min_mm": float(snapped["physical_kink_x_mm"].min()) if not snapped.empty else math.nan,
            "snap_x_max_mm": float(snapped["physical_kink_x_mm"].max()) if not snapped.empty else math.nan,
        })
    pd.DataFrame(rows).to_csv(ROOT / "tables" / "coarse_snap_region_by_y.csv", index=False)
    config = {
        "map_type": "primitive analytical active-set classification",
        "physical_coordinate_mapping": "reduced_lx = -physical_kink_x_mm / 50",
        "epsilon_max": EPS_MAX,
        "x_values_mm": X_VALUES_MM.tolist(),
        "y_values_mm": Y_VALUES_MM.tolist(),
        "fixed_slit_and_frame_parameters": {
            "slit_side": "left",
            "slit_depth_mm": 7.5,
            "slit_gap_mm": 0.05,
            "tip_radius_mm": 1.25,
            "frame_width_mm": 12.5,
        },
        "warning": "binary cells are analytical predictions; only overlaid markers are Abaqus anchors",
    }
    (ROOT / "tables" / "map_configuration.json").write_text(json.dumps(config, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reuse", action="store_true", help="reuse the existing CSV and only regenerate classification/figures")
    args = parser.parse_args()
    cached = ROOT / "tables" / "coarse_kink_xy_snap_map.csv"
    if args.reuse and cached.exists():
        frame = pd.read_csv(cached)
        neutral = frame["physical_kink_x_mm"].abs() < 1.0e-12
        frame.loc[neutral, "primitive_snap_binary"] = 0
        frame["primitive_class_code"] = frame["primitive_snap_binary"].astype(int)
        frame.loc[neutral, "primitive_class_code"] = 2
        frame.loc[neutral, "primitive_state"] = "neutral x=0; branch-selection sensitive"
        frame.to_csv(cached, index=False)
    else:
        frame = solve_grid()
    plot_grid(frame)
    summarize(frame)
    print(frame.groupby(["physical_kink_y_mm", "primitive_state"]).size().to_string())


if __name__ == "__main__":
    main()
