from __future__ import annotations

import json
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
for folder in (FIG, TAB):
    folder.mkdir(parents=True, exist_ok=True)

KINK_Y_RATIO = 0.05
TILT_DEG = 5.0
TAN5 = math.tan(math.radians(TILT_DEG))


def normal_left(vector: np.ndarray) -> np.ndarray:
    vector = vector / np.linalg.norm(vector)
    return np.array([-vector[1], vector[0]])


def line_intersection(point: np.ndarray, direction: np.ndarray, other: np.ndarray, other_direction: np.ndarray) -> np.ndarray:
    matrix = np.column_stack([direction, -other_direction])
    return point + np.linalg.solve(matrix, other - point)[0] * direction


def line_at_y(point: np.ndarray, direction: np.ndarray, y: float) -> np.ndarray:
    return point + ((y - point[1]) / direction[1]) * direction


def frame_geometry(sign: float, kink_y_ratio: float = KINK_Y_RATIO) -> dict:
    length = 100.0
    width = 12.5
    bottom = np.array([0.0, -50.0])
    kink = np.array([sign * TAN5 * 50.0, kink_y_ratio * length])
    top = np.array([0.0, 50.0])
    lower_tangent = (kink - bottom) / np.linalg.norm(kink - bottom)
    upper_tangent = (top - kink) / np.linalg.norm(top - kink)
    lower_normal = normal_left(lower_tangent)
    upper_normal = normal_left(upper_tangent)
    half = 0.5 * width
    lower_left_line = bottom + half * lower_normal
    lower_right_line = bottom - half * lower_normal
    upper_left_line = kink + half * upper_normal
    upper_right_line = kink - half * upper_normal
    lower_left = line_at_y(lower_left_line, lower_tangent, -50.0)
    lower_right = line_at_y(lower_right_line, lower_tangent, -50.0)
    upper_left = line_at_y(kink + half * upper_normal, upper_tangent, 50.0)
    upper_right = line_at_y(kink - half * upper_normal, upper_tangent, 50.0)
    left_miter = line_intersection(lower_left_line, lower_tangent, upper_left_line, upper_tangent)
    right_miter = line_intersection(lower_right_line, lower_tangent, upper_right_line, upper_tangent)
    return {
        "bottom": bottom,
        "kink": kink,
        "top": top,
        "left": np.vstack([lower_left, left_miter, upper_left]),
        "right": np.vstack([lower_right, right_miter, upper_right]),
        "lower_tilt_deg": math.degrees(math.atan2(abs(kink[0]), kink[1] - bottom[1])),
        "upper_tilt_deg": math.degrees(math.atan2(abs(kink[0]), top[1] - kink[1])),
        "lower_width": np.linalg.norm((bottom + half * lower_normal) - (bottom - half * lower_normal)),
        "upper_width": np.linalg.norm((top + half * upper_normal) - (top - half * upper_normal)),
    }


def geometry_outputs() -> pd.DataFrame:
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 6.0), sharex=True, sharey=True, constrained_layout=True)
    for ax, sign, case in zip(axes, (-1.0, 1.0), ("opening_favored_FE", "reverse_control_FE")):
        g = frame_geometry(sign)
        center = np.vstack([g["bottom"], g["kink"], g["top"]])
        ax.fill(
            np.r_[g["left"][:, 0], g["right"][::-1, 0]],
            np.r_[g["left"][:, 1], g["right"][::-1, 1]],
            color="#9ecae1",
            alpha=0.55,
            ec="#2171b5",
            lw=1.4,
        )
        ax.plot(center[:, 0], center[:, 1], "-o", color="#08519c", lw=2.0, ms=4, label="shifted centerline")
        ax.plot([-7.5, g["kink"][0] + 2.5], [g["kink"][1], g["kink"][1]], color="#d7301f", lw=3.0, label="slit at kink")
        ax.plot([0.0, sign * TAN5 * 50.0, 0.0], [-50.0, 0.0, 50.0], "--", color="0.55", lw=1.2, label="old symmetric y=0")
        ax.axhline(g["kink"][1], color="#d7301f", lw=0.7, ls=":")
        ax.set_title(case.replace("_", " "))
        ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=0.20)
        ax.set_xlabel("x (mm)")
        rows.append({
            "case": case,
            "sign": sign,
            "kink_x_mm": g["kink"][0],
            "kink_y_mm": g["kink"][1],
            "lower_span_mm": g["kink"][1] + 50.0,
            "upper_span_mm": 50.0 - g["kink"][1],
            "lower_local_tilt_deg": g["lower_tilt_deg"],
            "upper_local_tilt_deg": g["upper_tilt_deg"],
            "lower_normal_width_mm": g["lower_width"],
            "upper_normal_width_mm": g["upper_width"],
        })
    axes[0].set_ylabel("y (mm)")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Asymmetric constant-width pretilted frames: kink and slit shifted to y=+5 mm", fontweight="bold")
    fig.savefig(FIG / "01_asymmetric_geometry_and_width_audit.png", dpi=300)
    fig.savefig(FIG / "01_asymmetric_geometry_and_width_audit.pdf")
    plt.close(fig)
    table = pd.DataFrame(rows)
    table.to_csv(TAB / "geometry_audit.csv", index=False)
    return table


def reduction_audit() -> pd.DataFrame:
    rng = np.random.default_rng(20260717)
    rows = []
    for lx in (0.0, TAN5, -TAN5):
        p = model.Params(lx=lx, kink_y_ratio=0.0)
        for _ in range(160):
            eps = float(rng.uniform(0.0, 0.10))
            u = float(rng.uniform(-0.35, 0.35))
            theta = float(rng.uniform(-0.9, 1.1))
            rows.append({
                "lx": lx,
                "eps": eps,
                "u": u,
                "theta": theta,
                "energy_abs_diff": abs(model.energy(eps, u, theta, p) - model.old_symmetric_energy(eps, u, theta, p)),
            })
    samples = pd.DataFrame(rows)
    samples.to_csv(TAB / "symmetric_limit_reduction_samples.csv", index=False)
    summary = pd.DataFrame([{
        "check": "two_half_model_at_kink_y_0_equals_old_one_half_model",
        "sample_count": len(samples),
        "max_energy_abs_diff": samples["energy_abs_diff"].max(),
    }])
    summary.to_csv(TAB / "symmetric_limit_reduction_summary.csv", index=False)
    return summary


def continuation_sweep() -> tuple[pd.DataFrame, pd.DataFrame]:
    paths = []
    summaries = []
    for ratio in (0.0, 0.025, 0.05, 0.10):
        for physical, lx in (("opening_favored", TAN5), ("reverse_control", -TAN5)):
            case = f"{physical}_yplus{int(round(100 * ratio)):02d}pctL"
            path, summary = model.continuation(case, model.Params(lx=lx, kink_y_ratio=ratio), n=501)
            paths.append(path)
            summaries.append(summary)
    all_paths = pd.concat(paths, ignore_index=True)
    all_summary = pd.DataFrame(summaries)
    all_paths.to_csv(TAB / "active_set_continuation_paths.csv", index=False)
    all_summary.to_csv(TAB / "active_set_continuation_summary.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.1), constrained_layout=True)
    opening = all_summary[all_summary["case"].str.startswith("opening")]
    reverse = all_summary[all_summary["case"].str.startswith("reverse")]
    axes[0].plot(100 * opening["kink_y_ratio"], opening["switch_eps_closed_gtheta"], "o-", color="#d95f02", lw=2.2, label="opening-favored")
    axes[0].plot(100 * reverse["kink_y_ratio"], reverse["switch_eps_closed_gtheta"], "s--", color="#1b9e77", lw=1.8, label="reverse-control")
    if reverse["switch_eps_closed_gtheta"].isna().all():
        axes[0].text(0.03, 0.08, "reverse-control: no opening through $\\epsilon=0.10$", transform=axes[0].transAxes, color="#1b9e77", fontsize=9)
    axes[0].set_xlabel("upward kink shift (% of L)")
    axes[0].set_ylabel(r"analytical opening event $\epsilon_o$")
    axes[0].legend(fontsize=8)
    axes[1].plot(100 * opening["kink_y_ratio"], opening["max_open_theta"], "o-", color="#7570b3", lw=2.2)
    axes[1].set_xlabel("upward kink shift (% of L)")
    axes[1].set_ylabel(r"maximum open-path $\theta$")
    for ax in axes:
        ax.grid(alpha=0.22)
    fig.suptitle("Sensitivity to moving the pretilted kink/slit upward", fontweight="bold")
    fig.savefig(FIG / "02_kink_position_sensitivity.png", dpi=300)
    fig.savefig(FIG / "02_kink_position_sensitivity.pdf")
    plt.close(fig)
    return all_paths, all_summary


def root_atlas(paths: pd.DataFrame) -> pd.DataFrame:
    inventories = []
    cases = [
        ("opening_favored_yplus05pctL", model.Params(lx=TAN5, kink_y_ratio=KINK_Y_RATIO), "#d95f02"),
        ("reverse_control_yplus05pctL", model.Params(lx=-TAN5, kink_y_ratio=KINK_Y_RATIO), "#1b9e77"),
    ]
    eps_values = np.linspace(0.0, 0.10, 121)
    for name, params, _ in cases:
        inventories.append(model.root_inventory(name, params, eps_values))
    roots = pd.concat(inventories, ignore_index=True)
    roots.to_csv(TAB / "all_equilibrium_roots_default_asymmetry.csv", index=False)

    fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.4), sharex="col", constrained_layout=True)
    for col, (name, _, color) in enumerate(cases):
        inv = roots[roots["case"] == name]
        path = paths[paths["case"] == name]
        closed = inv[inv["branch"] == "closed"]
        opened = inv[inv["branch"] == "open"]
        kept_c = closed[closed["physical"]]
        kept_o = opened[opened["physical"]]
        bad = inv[~inv["physical"]]
        axes[0, col].scatter(bad["eps"], bad["u"], s=5, color="0.82", alpha=0.35, label="screened roots")
        axes[0, col].scatter(kept_c["eps"], kept_c["u"], s=8, color="#5e3c99", label="closed stable/admissible")
        axes[0, col].scatter(kept_o["eps"], kept_o["u"], s=8, color="#1b9e77", label="open stable/admissible")
        axes[0, col].plot(path[path["ok"] == True]["eps"], path[path["ok"] == True]["u"], color="black", lw=2.0, label="active-set path")
        axes[1, col].scatter(opened["eps"], opened["theta"], s=5, color="0.82", alpha=0.35)
        axes[1, col].scatter(kept_o["eps"], kept_o["theta"], s=8, color="#1b9e77")
        open_path = path[(path["ok"] == True) & (path["branch"] == "open")]
        axes[1, col].plot(open_path["eps"], open_path["theta"], color="black", lw=2.0)
        axes[0, col].set_title(name.replace("_", " "), color=color, fontweight="bold")
        axes[0, col].set_ylabel("reduced coordinate u")
        axes[1, col].set_ylabel(r"total opening $\theta$")
        axes[1, col].set_xlabel(r"strain $\epsilon$")
        for ax in axes[:, col]:
            ax.grid(alpha=0.20)
            ax.set_xlim(0.0, 0.10)
    axes[0, 0].legend(fontsize=7, loc="upper left")
    fig.suptitle("Asymmetric one-slit complete root atlas and reachable active-set paths", fontweight="bold")
    fig.savefig(FIG / "03_asymmetric_bifurcation_root_atlas.png", dpi=320)
    fig.savefig(FIG / "03_asymmetric_bifurcation_root_atlas.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(11.0, 6.8), sharex="col", constrained_layout=True)
    for col, (name, _, color) in enumerate(cases):
        path = paths[(paths["case"] == name) & (paths["ok"] == True)]
        closed = path[path["branch"] == "closed"]
        opened = path[path["branch"] == "open"]
        axes[0, col].plot(closed["eps"], closed["g_theta"], color="#5e3c99", lw=2.0, label=r"closed $g_\theta$")
        axes[0, col].axhline(0.0, color="0.35", lw=0.8)
        axes[1, col].plot(opened["eps"], opened["min_eig"], color="#1b9e77", lw=2.0, label=r"open $\lambda_{min}$")
        axes[1, col].axhline(0.0, color="0.35", lw=0.8)
        axes[0, col].set_title(name.replace("_", " "), color=color, fontweight="bold")
        axes[0, col].set_ylabel("closed reaction")
        axes[1, col].set_ylabel("open stability")
        axes[1, col].set_xlabel(r"strain $\epsilon$")
        for ax in axes[:, col]:
            ax.grid(alpha=0.20)
            ax.legend(fontsize=8)
    fig.suptitle("Unilateral opening and post-opening stability criteria", fontweight="bold")
    fig.savefig(FIG / "04_active_set_criteria.png", dpi=300)
    fig.savefig(FIG / "04_active_set_criteria.pdf")
    plt.close(fig)
    return roots


def main() -> None:
    geometry = geometry_outputs()
    reduction = reduction_audit()
    paths, summary = continuation_sweep()
    roots = root_atlas(paths)
    configuration = {
        "date": "2026-07-17",
        "L_mm": 100.0,
        "W_mm": 12.5,
        "tilt_parameter_deg": TILT_DEG,
        "default_kink_y_ratio": KINK_Y_RATIO,
        "default_kink_y_mm": 100.0 * KINK_Y_RATIO,
        "slit_depth_ratio_W": 0.60,
        "slit_gap_mm": 0.05,
        "round_tip_radius_mm": 1.25,
        "ks": 1.0,
        "lH": model.Params().lH,
        "kappa_alpha": model.Params().ka,
        "kappa_theta": model.Params().kt,
        "two_half_energy": "0.5*(lower+upper)+0.5*kappa_theta*theta^2",
        "axial_length_scaling": "1/span",
    }
    (TAB / "configuration.json").write_text(json.dumps(configuration, indent=2), encoding="utf-8")
    print(geometry.to_string(index=False))
    print(reduction.to_string(index=False))
    print(summary.to_string(index=False))
    print("root rows", len(roots))
    print("wrote", ROOT)


if __name__ == "__main__":
    main()
