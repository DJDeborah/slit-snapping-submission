#!/usr/bin/env python3
"""Compare the old theta1/theta2 constrained model with the current 3-DOF model.

The comparison intentionally uses one shared parameter set.  It demonstrates
the effect of changing the kinematic variables and the hard single-mouth
constraint; it is not a new calibration of the theta1/theta2 formulation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import root

from asymmetric_reduced_model import Params, continuation_free_vertical


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
TABLES.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)


@dataclass(frozen=True)
class ComparisonCase:
    rho: float = 0.05
    sigma_p: float = -1.0
    eps_max: float = 0.08

    @property
    def params(self) -> Params:
        return Params(
            lx=-self.sigma_p * math.tan(math.radians(5.0)),
            kink_y_ratio=self.rho,
        )


def fd_gradient(function, point: np.ndarray, step: float = 1.0e-6) -> np.ndarray:
    point = np.asarray(point, dtype=float)
    out = np.zeros_like(point)
    for index in range(point.size):
        delta = np.zeros_like(point)
        delta[index] = step
        out[index] = (function(point + delta) - function(point - delta)) / (2.0 * step)
    return out


def fd_hessian(function, point: np.ndarray, step: float = 2.0e-5) -> np.ndarray:
    point = np.asarray(point, dtype=float)
    size = point.size
    out = np.zeros((size, size))
    for column in range(size):
        delta = np.zeros(size)
        delta[column] = step
        out[:, column] = (
            fd_gradient(function, point + delta) - fd_gradient(function, point - delta)
        ) / (2.0 * step)
    return 0.5 * (out + out.T)


def theta12_coordinates(
    eps: float,
    z: np.ndarray,
    p: Params,
) -> dict[str, float]:
    """Eliminate y exactly from g=h2*Y1*X2-h1*Y2*X1=0."""
    x, theta1, theta2 = map(float, z)
    h1 = p.upper_span
    h2 = p.lower_span
    support_height = 2.0 * (1.0 - eps)
    link = p.lH
    c1, s1 = math.cos(theta1), math.sin(theta1)
    c2, s2 = math.cos(theta2), math.sin(theta2)
    X1 = x + link * c1
    X2 = x + link * c2
    denominator = h2 * X2 + h1 * X1
    if abs(denominator) < 1.0e-10:
        raise FloatingPointError("theta1/theta2 constraint parameterization is singular")
    y = (
        h2 * X2 * (support_height - link * s1)
        + h1 * X1 * link * s2
    ) / denominator
    Y1 = support_height - y - link * s1
    Y2 = y - link * s2
    g = h2 * Y1 * X2 - h1 * Y2 * X1
    return {
        "x": x,
        "y": y,
        "theta1": theta1,
        "theta2": theta2,
        "Theta": theta1 + theta2,
        "X1": X1,
        "Y1": Y1,
        "X2": X2,
        "Y2": Y2,
        "g": g,
    }


def theta12_energy(eps: float, z: np.ndarray, p: Params) -> float:
    try:
        geom = theta12_coordinates(eps, z, p)
    except FloatingPointError:
        return 1.0e8
    total = 0.5 * p.kt * geom["Theta"] ** 2
    for index, height in ((1, p.upper_span), (2, p.lower_span)):
        X = geom[f"X{index}"]
        Y = geom[f"Y{index}"]
        theta = geom[f"theta{index}"]
        radius = math.hypot(X, Y)
        radius0 = math.hypot(p.lx, height)
        beta = math.atan2(Y, X)
        beta0 = math.atan2(height, p.lx)
        angle = theta + beta - beta0
        axial = p.ks / height if p.axial_length_scaling else p.ks
        total += 0.5 * axial * (radius - radius0) ** 2
        total += 0.5 * p.ka * angle * angle
    return total


def solve_stationary(eps: float, seed: np.ndarray, p: Params) -> dict | None:
    function = lambda q: theta12_energy(eps, q, p)
    result = root(lambda q: fd_gradient(function, q), np.asarray(seed, dtype=float), method="hybr")
    if not result.success:
        return None
    q = np.asarray(result.x, dtype=float)
    residual = fd_gradient(function, q)
    if not np.all(np.isfinite(q)) or np.linalg.norm(residual) > 2.0e-7:
        return None
    try:
        geom = theta12_coordinates(eps, q, p)
    except FloatingPointError:
        return None
    stiffness = fd_hessian(function, q)
    eigenvalues = np.linalg.eigvalsh(stiffness)
    return {
        **geom,
        "eps": eps,
        "energy": function(q),
        "min_eig": float(eigenvalues[0]),
        "max_eig": float(eigenvalues[-1]),
        "stable": bool(eigenvalues[0] > 1.0e-7),
        "residual": float(np.linalg.norm(residual)),
    }


def closed_theta12_path(case: ComparisonCase, n: int = 401) -> pd.DataFrame:
    p = case.params
    x0 = p.lx - p.lH
    previous_x = x0
    rows: list[dict] = []
    for eps in np.linspace(0.0, case.eps_max, n):
        function = lambda value: theta12_energy(eps, np.array([value[0], 0.0, 0.0]), p)
        result = root(lambda value: fd_gradient(function, value), np.array([previous_x]))
        if not result.success:
            rows.append({"eps": eps, "ok": False})
            continue
        x = float(result.x[0])
        previous_x = x
        z = np.array([x, 0.0, 0.0])
        try:
            geom = theta12_coordinates(eps, z, p)
        except FloatingPointError:
            # The eliminated-y chart loses rank when
            # h2*X2+h1*X1=0.  This is a genuine singularity of the
            # single-mouth parameterization, not a failed equilibrium solve.
            rows.append(
                {
                    "eps": eps,
                    "ok": False,
                    "constraint_singular": True,
                }
            )
            break
        full_function = lambda q: theta12_energy(eps, q, p)
        angular_gradient = fd_gradient(full_function, z)[1:]

        # At theta1=theta2=0, a fixed-y angular tangent to g=0 has
        # nu1:nu2=h1:h2.  Normalize so delta(theta1+theta2)=1.
        nu = np.array([p.upper_span, p.lower_span], dtype=float)
        nu /= np.sum(nu)
        opening_drive = float(angular_gradient @ nu)
        curvature_x = float(fd_hessian(function, np.array([x]))[0, 0])
        rows.append(
            {
                **geom,
                "eps": eps,
                "ok": True,
                "constraint_singular": False,
                "u_equiv": x - x0,
                "v_equiv": geom["y"] - p.lower_span * (1.0 - eps),
                "opening_drive": opening_drive,
                "closed_curvature": curvature_x,
                "stable": curvature_x > 1.0e-7,
                "energy": full_function(z),
            }
        )
    return pd.DataFrame(rows)


def crossing_location(frame: pd.DataFrame, column: str) -> float:
    good = frame.loc[frame["ok"]].reset_index(drop=True)
    values = good[column].to_numpy(float)
    eps = good["eps"].to_numpy(float)
    # Ignore the exactly stress-free first point and take the first subsequent
    # positive-to-negative loss of contact admissibility.
    for index in range(1, len(good) - 1):
        if eps[index] < 1.0e-3:
            continue
        if values[index] >= 0.0 and values[index + 1] < 0.0:
            return float(
                eps[index]
                - values[index] * (eps[index + 1] - eps[index])
                / (values[index + 1] - values[index])
            )
    return math.nan


def theta12_root_inventory(
    case: ComparisonCase,
    closed: pd.DataFrame,
    eps_values: np.ndarray,
) -> pd.DataFrame:
    p = case.params
    x0 = p.lx - p.lH
    rows: list[dict] = []
    previous_roots: list[np.ndarray] = []
    angle_seeds = [
        (0.02, 0.02),
        (0.08, 0.08),
        (0.20, 0.20),
        (0.40, 0.40),
        (0.08, 0.20),
        (0.20, 0.08),
        (-0.08, 0.20),
        (0.20, -0.08),
        (-0.20, -0.20),
    ]
    for eps in eps_values:
        nearest = closed.iloc[(closed["eps"] - eps).abs().argmin()]
        x_closed = float(nearest.get("x", x0))
        seeds = list(previous_roots)
        seeds.extend(np.array([x_closed, t1, t2]) for t1, t2 in angle_seeds)
        seeds.extend(
            [
                np.array([x_closed - 0.20, 0.20, 0.20]),
                np.array([x_closed + 0.20, 0.20, 0.20]),
                np.array([x_closed - 0.35, 0.40, 0.15]),
                np.array([x_closed + 0.35, 0.15, 0.40]),
            ]
        )
        roots: list[dict] = []
        for seed in seeds:
            solved = solve_stationary(float(eps), seed, p)
            if solved is None:
                continue
            vector = np.array([solved["x"], solved["theta1"], solved["theta2"]])
            if any(
                np.linalg.norm(vector - np.array([old["x"], old["theta1"], old["theta2"]]))
                < 2.0e-5
                for old in roots
            ):
                continue
            solved["u_equiv"] = solved["x"] - x0
            solved["v_equiv"] = solved["y"] - p.lower_span * (1.0 - eps)
            solved["admissible"] = solved["Theta"] >= -1.0e-8
            solved["physical"] = bool(solved["stable"] and solved["admissible"])
            roots.append(solved)
        previous_roots = [
            np.array([item["x"], item["theta1"], item["theta2"]])
            for item in roots
            if abs(item["Theta"]) < 1.5
        ]
        rows.extend(roots)
    return pd.DataFrame(rows)


def reachable_theta12_path(
    case: ComparisonCase,
    closed: pd.DataFrame,
    switch_eps: float,
    n: int = 401,
) -> pd.DataFrame:
    p = case.params
    x0 = p.lx - p.lH
    output: list[dict] = []
    previous: np.ndarray | None = None
    for eps in np.linspace(0.0, case.eps_max, n):
        closed_row = closed.iloc[(closed["eps"] - eps).abs().argmin()]
        if not math.isfinite(switch_eps) or eps <= switch_eps:
            output.append(
                {
                    **closed_row.to_dict(),
                    "branch": "closed",
                    "theta1": 0.0,
                    "theta2": 0.0,
                    "Theta": 0.0,
                }
            )
            continue

        x_closed = float(closed_row["x"])
        if previous is None:
            nu = np.array([p.upper_span, p.lower_span]) / 2.0
            candidates = [
                np.array([x_closed, *(scale * nu)])
                for scale in (0.005, 0.02, 0.06, 0.12, 0.25)
            ]
        else:
            candidates = [
                previous,
                previous + np.array([0.0, 0.005, 0.005]),
                np.array([x_closed, 0.08, 0.08]),
                np.array([x_closed, 0.20, 0.20]),
            ]
        solved_options = [solve_stationary(float(eps), seed, p) for seed in candidates]
        solved_options = [
            item
            for item in solved_options
            if item is not None and item["Theta"] > 1.0e-6 and item["stable"]
        ]
        if not solved_options:
            output.append({"eps": eps, "ok": False, "branch": "open"})
            continue
        if previous is None:
            solved = min(solved_options, key=lambda item: item["Theta"])
        else:
            solved = min(
                solved_options,
                key=lambda item: np.linalg.norm(
                    np.array([item["x"], item["theta1"], item["theta2"]]) - previous
                ),
            )
        previous = np.array([solved["x"], solved["theta1"], solved["theta2"]])
        output.append(
            {
                **solved,
                "ok": True,
                "branch": "open",
                "u_equiv": solved["x"] - x0,
                "v_equiv": solved["y"] - p.lower_span * (1.0 - eps),
            }
        )
    return pd.DataFrame(output)


def current_theta3_path(case: ComparisonCase, n: int = 401) -> tuple[pd.DataFrame, dict]:
    frame, event = continuation_free_vertical(
        "opening",
        case.params,
        eps_max=case.eps_max,
        n=n,
    )
    frame = frame.copy()
    frame["Theta"] = frame["theta"]
    frame["theta1"] = 0.5 * frame["theta"]
    frame["theta2"] = 0.5 * frame["theta"]
    frame["partition"] = np.where(frame["Theta"] > 1.0e-8, 0.5, np.nan)
    return frame, event


def plot_comparison(
    case: ComparisonCase,
    theta3: pd.DataFrame,
    roots3: pd.DataFrame,
    event3: dict,
    theta12: pd.DataFrame,
    roots12: pd.DataFrame,
    event12: float,
) -> Path:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2), sharex=True)
    ax_open, ax_u, ax_v, ax_partition = axes.ravel()

    good3 = theta3.loc[theta3["ok"].fillna(False)]
    good12 = theta12.loc[theta12["ok"].fillna(False)]
    physical12 = roots12.loc[roots12.get("physical", False)] if not roots12.empty else roots12

    if not roots3.empty:
        ax_open.scatter(
            roots3["eps"], roots3["theta"], s=9, marker="x", color="#1f77b4",
            alpha=0.16, label="3-variable root atlas", zorder=1,
        )
    if not roots12.empty:
        ax_open.scatter(
            roots12["eps"], roots12["Theta"], s=11, facecolors="none",
            edgecolors="#d62728", alpha=0.24,
            label=r"$\theta_1,\theta_2$ root atlas", zorder=2,
        )
    ax_open.plot(good3["eps"], good3["Theta"], color="#1f77b4", lw=2.4,
                 label=r"current 3-variable $\Theta$")
    ax_open.plot(good12["eps"], good12["Theta"], color="#d62728", lw=2.2,
                 label=r"$\theta_1,\theta_2$ reachable $\Theta$")
    ax_open.plot(good12["eps"], good12["theta1"], color="#ff7f0e", lw=1.4, ls="--",
                 label=r"$\theta_1$")
    ax_open.plot(good12["eps"], good12["theta2"], color="#9467bd", lw=1.4, ls=":",
                 label=r"$\theta_2$")
    ax_open.axvline(event3["switch_eps_closed_gtheta"], color="#1f77b4", lw=1.2, ls="--")
    if math.isfinite(event12):
        ax_open.axvline(event12, color="#d62728", lw=1.2, ls="--")
    fe_event = 0.0399022675
    ax_open.axvline(fe_event, color="0.30", lw=1.1, ls=":", label="Abaqus opening event")
    ax_open.set_ylabel("opening angle (rad)")
    ax_open.set_title("A. Opening bifurcation branches")
    ax_open.legend(fontsize=8, ncol=2, loc="upper left")

    ax_u.plot(good3["eps"], good3["u"], color="#1f77b4", lw=2.3,
              label="3-variable")
    ax_u.plot(good12["eps"], good12["u_equiv"], color="#d62728", lw=2.1,
              label=r"$\theta_1,\theta_2+g=0$")
    ax_u.set_ylabel(r"horizontal increment $x-x_0$")
    ax_u.set_title("B. Horizontal branch coordinate")
    ax_u.legend(fontsize=8)

    ax_v.plot(good3["eps"], good3["v"], color="#1f77b4", lw=2.3,
              label=r"3-variable free $v$")
    ax_v.plot(good12["eps"], good12["v_equiv"], color="#d62728", lw=2.1,
              label=r"$g=0$-implied $v$")
    ax_v.axhline(0.0, color="0.35", lw=0.8)
    ax_v.set_ylabel(r"vertical redistribution $v$")
    ax_v.set_title("C. Constraint-induced vertical redistribution")
    ax_v.legend(fontsize=8)

    opened12 = good12.loc[good12["Theta"] > 1.0e-6].copy()
    if not opened12.empty:
        opened12["partition"] = opened12["theta1"] / opened12["Theta"]
        ax_partition.plot(
            opened12["eps"], opened12["partition"], color="#d62728", lw=2.2,
            label=r"$\theta_1/(\theta_1+\theta_2)$",
        )
    ax_partition.axhline(0.5, color="#1f77b4", lw=2.0, ls="--",
                         label=r"3-variable fixed split $1/2$")
    ax_partition.set_ylim(0.0, 1.0)
    ax_partition.set_ylabel("upper-lip share")
    ax_partition.set_title("D. Opening partition")
    ax_partition.legend(fontsize=8)

    for axis in axes[-1, :]:
        axis.set_xlabel(r"compression strain $\epsilon$")
    fig.suptitle(
        "Same parameters, different kinematics: current 3-variable model vs. "
        r"$\theta_1,\theta_2$ single-mouth constraint",
        fontsize=13,
        fontweight="bold",
    )
    fig.text(
        0.5,
        0.012,
        "Illustrative transfer without refitting: rho=0.05, opening-favoured pretilt. "
        "The theta1/theta2 model is not FE-recalibrated.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    output = FIGURES / "05_theta12_vs_theta3_bifurcation_example.png"
    fig.savefig(output, dpi=220)
    plt.close(fig)
    return output


def main() -> None:
    case = ComparisonCase()
    theta3, event3 = current_theta3_path(case)
    roots3_file = TABLES / "two_height_all_equilibrium_roots.csv"
    roots3 = pd.read_csv(roots3_file)
    roots3 = roots3.loc[
        (roots3["case"] == "opening_favored_yplus05pctL")
        & (roots3["eps"] <= case.eps_max)
    ].copy()
    closed12 = closed_theta12_path(case)
    event12 = crossing_location(closed12, "opening_drive")
    eps_inventory = np.linspace(0.0, case.eps_max, 41)
    roots12 = theta12_root_inventory(case, closed12, eps_inventory)
    reachable12 = reachable_theta12_path(case, closed12, event12)

    theta3.to_csv(TABLES / "theta3_reachable_path_example.csv", index=False)
    closed12.to_csv(TABLES / "theta12_closed_path_example.csv", index=False)
    roots12.to_csv(TABLES / "theta12_root_inventory_example.csv", index=False)
    reachable12.to_csv(TABLES / "theta12_reachable_path_example.csv", index=False)

    opened12 = reachable12.loc[reachable12.get("Theta", 0.0) > 1.0e-6]
    partition_end = math.nan
    theta12_max = math.nan
    if not opened12.empty:
        last = opened12.iloc[-1]
        partition_end = float(last["theta1"] / last["Theta"])
        theta12_max = float(opened12["Theta"].max())
    summary = pd.DataFrame(
        [
            {
                "case": "rho_0.05_opening_favoured",
                "theta3_opening_event_epsilon": event3["switch_eps_closed_gtheta"],
                "theta12_opening_event_epsilon": event12,
                "event_shift_theta12_minus_theta3": event12
                - event3["switch_eps_closed_gtheta"],
                "event_shift_percent_of_theta3": 100.0
                * (event12 - event3["switch_eps_closed_gtheta"])
                / event3["switch_eps_closed_gtheta"],
                "abaqus_opening_event_epsilon": 0.0399022675,
                "theta3_error_vs_abaqus_percent": 100.0
                * (event3["switch_eps_closed_gtheta"] - 0.0399022675)
                / 0.0399022675,
                "theta12_error_vs_abaqus_percent": 100.0
                * (event12 - 0.0399022675)
                / 0.0399022675,
                "theta3_max_Theta": float(theta3["Theta"].max()),
                "theta12_max_Theta": theta12_max,
                "theta12_final_theta1_share": partition_end,
                "theta12_root_count": len(roots12),
                "note": "same parameters; theta12 formulation not refitted to FE",
            }
        ]
    )
    summary.to_csv(TABLES / "theta12_vs_theta3_bifurcation_summary.csv", index=False)
    reachable_open = reachable12.loc[
        (reachable12.get("branch", "") == "open")
        & reachable12.get("ok", False).fillna(False)
    ]
    audit = pd.DataFrame(
        [
            {
                "theta12_root_count": len(roots12),
                "theta12_physical_root_count": int(roots12["physical"].sum()),
                "max_root_residual_norm": float(roots12["residual"].max()),
                "max_absolute_constraint_g": float(roots12["g"].abs().max()),
                "reachable_open_count": len(reachable_open),
                "reachable_open_min_eigenvalue": float(reachable_open["min_eig"].min()),
                "reachable_open_max_absolute_g": float(reachable_open["g"].abs().max()),
                "first_discrete_open_epsilon": float(reachable_open["eps"].min()),
                "first_discrete_open_Theta": float(reachable_open.iloc[0]["Theta"]),
            }
        ]
    )
    audit.to_csv(TABLES / "theta12_numerical_audit_example.csv", index=False)
    figure = plot_comparison(case, theta3, roots3, event3, reachable12, roots12, event12)
    print(summary.to_string(index=False))
    print(figure)


if __name__ == "__main__":
    main()
