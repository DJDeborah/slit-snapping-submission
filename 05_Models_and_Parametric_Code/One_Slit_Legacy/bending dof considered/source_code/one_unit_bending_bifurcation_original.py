"""One-slit active-set continuation with one bending coordinate per carrier.

This is a no-refit extension of the calibrated asymmetric one-slit model.  The
rigid-carrier model is imported unchanged.  In the bending model, each reflected
half-cell receives a signed centerline turning angle psi.  The exact equal-half
closure gives chord = arc*cos(psi/2); the root angle uses the beam-end tangent,
and the distributed EB coefficient is transferred by 4*EI/L = k_alpha.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import root


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
OLD_ROOT = WORKSPACE / "work" / "asymmetric_pretilted_one_slit_20260717"
sys.path.insert(0, str(OLD_ROOT))
import asymmetric_reduced_model as rigid  # noqa: E402


FIG = HERE / "figures"
TAB = HERE / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

CASE = "opening_favored_yplus05pctL"
HALF_HEIGHT_MM = 50.0
TOTAL_HEIGHT_MM = 100.0
TAN5 = math.tan(math.radians(5.0))


@dataclass(frozen=True)
class BendingParams:
    ks: float = rigid.Params().ks
    ka: float = rigid.Params().ka
    kt: float = rigid.Params().kt
    lH: float = rigid.Params().lH
    lx: float = TAN5
    kink_y_ratio: float = 0.05
    axial_length_scaling: bool = True
    # Transfer rule, not a response fit: 4 EI/L = k_alpha and
    # U_b = 1/2(EI/L) psi^2, hence coefficient k_alpha/8.
    eb_coefficient_ratio_to_ka: float = 1.0 / 8.0

    @property
    def lower_span(self) -> float:
        return 1.0 + 2.0 * self.kink_y_ratio

    @property
    def upper_span(self) -> float:
        return 1.0 - 2.0 * self.kink_y_ratio

    @property
    def kb(self) -> float:
        return self.eb_coefficient_ratio_to_ka * self.ka


P = BendingParams()


def clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def half_energy_bending(
    eps: float,
    u: float,
    theta: float,
    base_z: float,
    span0: float,
    psi: float,
    p: BendingParams | None = None,
) -> tuple[float, dict[str, float]]:
    """Reflected half-cell energy with one equal-half beam turning coordinate."""
    p = P if p is None else p
    eta = 0.5 * theta
    c = math.cos(eta)
    s = math.sin(eta)
    x = p.lx + u + p.lH * (c - 1.0)
    z = base_z - p.lH * s
    chord = max(math.hypot(x, z), 1.0e-13)
    reference_arc = math.hypot(p.lx, span0)
    beta0 = math.atan2(span0, p.lx)
    alpha_chord = math.acos(clamp((c * x - s * z) / chord))

    cos_half = max(math.cos(0.5 * psi), 0.20)
    current_arc = chord / cos_half
    # End tangent rotates by +psi/2 relative to the chord in the reflected cell.
    delta_alpha_end = alpha_chord - 0.5 * psi - beta0
    axial_weight = 1.0 / span0 if p.axial_length_scaling else 1.0
    axial = axial_weight * p.ks * (current_arc - reference_arc) ** 2
    root_transfer = p.ka * delta_alpha_end**2
    distributed_bending = p.kb * psi**2
    return axial + root_transfer + distributed_bending, {
        "x": x,
        "z": z,
        "chord": chord,
        "reference_arc": reference_arc,
        "current_arc": current_arc,
        "alpha_chord": alpha_chord,
        "delta_alpha_end": delta_alpha_end,
        "axial": axial,
        "root_transfer": root_transfer,
        "distributed_bending": distributed_bending,
    }


def energy(eps: float, q: np.ndarray, p: BendingParams | None = None) -> float:
    """q = [u, v, theta, psi_lower_local, psi_upper_reflected]."""
    p = P if p is None else p
    u, v, theta, psi_l, psi_u = map(float, q)
    lower_z = p.lower_span * (1.0 - eps) + v
    upper_z = p.upper_span * (1.0 - eps) - v
    lower, _ = half_energy_bending(eps, u, theta, lower_z, p.lower_span, psi_l, p)
    upper, _ = half_energy_bending(eps, u, theta, upper_z, p.upper_span, psi_u, p)
    return 0.5 * (lower + upper) + 0.5 * p.kt * theta**2


STEPS = np.array([2.0e-6, 2.0e-6, 2.0e-6, 2.0e-6, 2.0e-6])
CLOSED_ACTIVE = np.array([0, 1, 3, 4], dtype=int)
OPEN_ACTIVE = np.arange(5, dtype=int)


def gradient(eps: float, q: np.ndarray, active: np.ndarray) -> np.ndarray:
    out = np.empty(len(active))
    for local, index in enumerate(active):
        dq = np.zeros(5)
        dq[index] = STEPS[index]
        out[local] = (energy(eps, q + dq) - energy(eps, q - dq)) / (2.0 * STEPS[index])
    return out


def hessian(eps: float, q: np.ndarray, active: np.ndarray) -> np.ndarray:
    H = np.empty((len(active), len(active)))
    h = 2.0e-5
    for col, index in enumerate(active):
        dq = np.zeros(5)
        dq[index] = h
        H[:, col] = (gradient(eps, q + dq, active) - gradient(eps, q - dq, active)) / (2.0 * h)
    return 0.5 * (H + H.T)


def opening_drive(eps: float, q_closed: np.ndarray) -> float:
    return float(gradient(eps, q_closed, OPEN_ACTIVE)[2])


def solve_closed(eps: float, previous: np.ndarray) -> dict | None:
    seeds = [previous[CLOSED_ACTIVE], np.zeros(4)]
    for du in (-0.025, 0.025):
        for dv in (-0.012, 0.012):
            seeds.append(previous[CLOSED_ACTIVE] + np.array([du, dv, 0.0, 0.0]))
    rows = []
    for seed in seeds:
        def fun(z: np.ndarray) -> np.ndarray:
            q = np.array([z[0], z[1], 0.0, z[2], z[3]])
            return gradient(eps, q, CLOSED_ACTIVE)

        sol = root(fun, seed, method="hybr", options={"xtol": 1.0e-9, "maxfev": 900})
        if not sol.success:
            continue
        q = np.array([sol.x[0], sol.x[1], 0.0, sol.x[2], sol.x[3]], dtype=float)
        if abs(q[0]) > 0.8 or abs(q[1]) > 0.35 or np.max(np.abs(q[3:])) > 1.5:
            continue
        residual = gradient(eps, q, CLOSED_ACTIVE)
        if np.linalg.norm(residual) > 2.0e-7:
            continue
        H = hessian(eps, q, CLOSED_ACTIVE)
        eig = np.linalg.eigvalsh(H)
        if any(np.linalg.norm(q - old["q"]) < 2.0e-5 for old in rows):
            continue
        rows.append({"q": q, "energy": energy(eps, q), "min_eig": float(eig[0]), "stable": bool(np.all(eig > 0))})
    if not rows:
        return None
    stable = [row for row in rows if row["stable"]]
    pool = stable or rows
    return min(pool, key=lambda row: np.linalg.norm(row["q"] - previous))


def closed_continuation(n: int = 401) -> tuple[pd.DataFrame, float]:
    previous = np.zeros(5)
    rows = []
    previous_g = None
    switch = math.nan
    eps_values = np.linspace(0.0, 0.10, n)
    for index, eps in enumerate(eps_values):
        row = solve_closed(float(eps), previous)
        if row is None:
            rows.append({"eps": eps, "ok": False, "branch": "closed"})
            continue
        q = row["q"]
        g = opening_drive(float(eps), q)
        if previous_g is not None and previous_g >= 0.0 > g and not np.isfinite(switch):
            e0 = eps_values[index - 1]
            switch = float(e0 - previous_g * (eps - e0) / (g - previous_g))
        rows.append({
            "eps": eps,
            "ok": True,
            "branch": "closed",
            "u": q[0],
            "v": q[1],
            "theta": 0.0,
            "psi_lower_local": q[3],
            "psi_upper_reflected": q[4],
            "psi_lower_global": q[3],
            "psi_upper_global": -q[4],
            "energy": row["energy"],
            "min_eig": row["min_eig"],
            "stable": row["stable"],
            "g_theta": g,
            "admissible": g >= -1.0e-8,
        })
        previous = q
        previous_g = g
    return pd.DataFrame(rows), switch


def solve_open(eps: float, seed: np.ndarray) -> dict | None:
    sol = root(lambda z: gradient(eps, z, OPEN_ACTIVE), seed, method="hybr", options={"xtol": 1.0e-9, "maxfev": 1400})
    if not sol.success:
        return None
    q = np.asarray(sol.x, dtype=float)
    if abs(q[0]) > 0.8 or abs(q[1]) > 0.35 or abs(q[2]) > 2.5 or np.max(np.abs(q[3:])) > 1.5:
        return None
    if np.linalg.norm(gradient(eps, q, OPEN_ACTIVE)) > 7.0e-7:
        return None
    H = hessian(eps, q, OPEN_ACTIVE)
    eig = np.linalg.eigvalsh(H)
    return {
        "q": q,
        "energy": energy(eps, q),
        "min_eig": float(eig[0]),
        "max_eig": float(eig[-1]),
        "stable": bool(np.all(eig > 0.0)),
        "admissible": bool(q[2] >= 0.0),
    }


def unique_append(rows: list[dict], row: dict, tol: float = 4.0e-4) -> None:
    if all(np.linalg.norm(row["q"] - old["q"]) > tol for old in rows):
        rows.append(row)


def rigid_reference_roots() -> pd.DataFrame:
    path = OLD_ROOT / "tables" / "all_equilibrium_roots_free_vertical.csv"
    roots = pd.read_csv(path)
    return roots[roots["case"] == CASE].copy()


def bending_root_inventory(closed: pd.DataFrame, n: int = 81) -> pd.DataFrame:
    rigid_roots = rigid_reference_roots()
    eps_values = np.linspace(0.0, 0.10, n)
    previous: list[np.ndarray] = []
    rows: list[dict] = []
    for index, eps in enumerate(eps_values):
        seeds: list[np.ndarray] = [q.copy() for q in previous]
        for q in previous:
            seeds.extend(q + np.array([du, dv, dt, 0.0, 0.0]) for du in (-0.01, 0.01) for dv in (-0.006, 0.006) for dt in (-0.02, 0.02))

        nearest_eps = rigid_roots.iloc[(rigid_roots["eps"] - eps).abs().argsort()[:8]]["eps"].iloc[0]
        nearby = rigid_roots[np.isclose(rigid_roots["eps"], nearest_eps)]
        for old in nearby.itertuples():
            seeds.append(np.array([old.u, old.v, old.theta, 0.0, 0.0], dtype=float))
        c = closed.iloc[(closed["eps"] - eps).abs().argsort()[:1]].iloc[0]
        if bool(c.get("ok", False)):
            q0 = np.array([c.u, c.v, 0.0, c.psi_lower_local, c.psi_upper_reflected])
            for theta in (-1.2, -0.7, -0.25, 0.12, 0.35, 0.75, 1.2):
                s = q0.copy()
                s[2] = theta
                seeds.append(s)
        if index % 8 == 0 or len(previous) < 2:
            for u in (-0.35, 0.0, 0.35):
                for theta in (-1.1, -0.35, 0.2, 0.65, 1.1):
                    seeds.append(np.array([u, 0.0, theta, 0.0, 0.0]))

        found: list[dict] = []
        for seed in seeds:
            row = solve_open(float(eps), seed)
            if row is None or abs(row["q"][2]) < 1.0e-5:
                continue
            unique_append(found, row)
        previous = [row["q"] for row in found]
        for branch_id, row in enumerate(sorted(found, key=lambda item: item["q"][2])):
            q = row["q"]
            rows.append({
                "eps": eps,
                "branch": "open",
                "branch_id_at_eps": branch_id,
                "u": q[0],
                "v": q[1],
                "theta": q[2],
                "psi_lower_local": q[3],
                "psi_upper_reflected": q[4],
                "psi_lower_global": q[3],
                "psi_upper_global": -q[4],
                "energy": row["energy"],
                "min_eig": row["min_eig"],
                "max_eig": row["max_eig"],
                "stable": row["stable"],
                "admissible": row["admissible"],
                "physical": row["stable"] and row["admissible"],
            })
    return pd.DataFrame(rows)


def reachable_path(closed: pd.DataFrame, switch: float) -> pd.DataFrame:
    kept = closed[(closed["ok"] == True) & (closed["eps"] <= switch)].copy()
    if not np.isfinite(switch):
        return kept
    eps_values = closed.loc[closed["eps"] > switch, "eps"].to_numpy(float)
    last = kept.iloc[-1]
    previous = np.array([last.u, last.v, 0.015, last.psi_lower_local, last.psi_upper_reflected])
    open_rows = []
    for eps in eps_values:
        seeds = [previous]
        for theta in (max(previous[2], 0.01), 0.03, 0.08, 0.18, 0.4, 0.8, 1.2):
            seed = previous.copy()
            seed[2] = theta
            seeds.append(seed)
        candidates = []
        for seed in seeds:
            row = solve_open(float(eps), seed)
            if row is None or not row["stable"] or row["q"][2] <= 1.0e-7:
                continue
            unique_append(candidates, row)
        if not candidates:
            open_rows.append({"eps": eps, "ok": False, "branch": "open"})
            continue
        chosen = min(candidates, key=lambda row: np.linalg.norm((row["q"] - previous) * np.array([1.0, 1.0, 0.35, 0.4, 0.4])))
        q = chosen["q"]
        open_rows.append({
            "eps": eps,
            "ok": True,
            "branch": "open",
            "u": q[0],
            "v": q[1],
            "theta": q[2],
            "psi_lower_local": q[3],
            "psi_upper_reflected": q[4],
            "psi_lower_global": q[3],
            "psi_upper_global": -q[4],
            "energy": chosen["energy"],
            "min_eig": chosen["min_eig"],
            "stable": chosen["stable"],
            "g_theta": 0.0,
            "admissible": True,
        })
        previous = q
    return pd.concat([kept, pd.DataFrame(open_rows)], ignore_index=True)


def rigid_path() -> pd.DataFrame:
    path = pd.read_csv(OLD_ROOT / "tables" / "active_set_continuation_paths_free_vertical.csv")
    return path[(path["case"] == CASE) & (path["ok"] == True)].copy().sort_values("eps")


def add_plot_coordinates(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out["U2_mm"] = TOTAL_HEIGHT_MM * out["eps"]
    out["slit_x_mm"] = HALF_HEIGHT_MM * out["u"]
    out["theta_deg"] = np.degrees(out["theta"])
    if "psi_lower_global" in out:
        out["psi_lower_deg"] = np.degrees(out["psi_lower_global"])
        out["psi_upper_deg"] = np.degrees(out["psi_upper_global"])
    return out


def make_plots(rigid_selected: pd.DataFrame, closed: pd.DataFrame, atlas: pd.DataFrame, bending_selected: pd.DataFrame, switch: float) -> None:
    r = add_plot_coordinates(rigid_selected)
    b = add_plot_coordinates(bending_selected[bending_selected["ok"] == True])
    a = add_plot_coordinates(atlas) if not atlas.empty else atlas

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.7), constrained_layout=True)
    if not a.empty:
        screened = a[~a["physical"]]
        physical = a[a["physical"]]
        axes[0].scatter(screened["U2_mm"], screened["theta_deg"], s=6, color="0.82", alpha=0.32, label="screened bending roots")
        axes[0].scatter(physical["U2_mm"], physical["theta_deg"], s=9, color="#56B4E9", alpha=0.65, label="stable/admissible bending roots")
    axes[0].plot(r["U2_mm"], r["theta_deg"], "--", color="black", lw=2.0, label="rigid carrier path")
    axes[0].plot(b["U2_mm"], b["theta_deg"], color="#0072B2", lw=2.5, label="beam-bending path")
    rigid_event = float(r.loc[r["branch"] == "open", "U2_mm"].min())
    axes[0].axvline(rigid_event, color="black", lw=1.0, ls="--", alpha=0.75)
    if np.isfinite(switch):
        axes[0].axvline(TOTAL_HEIGHT_MM * switch, color="#0072B2", lw=1.1, ls=":")
        axes[0].text(TOTAL_HEIGHT_MM * switch + 0.08, 0.94, f"bending onset {TOTAL_HEIGHT_MM * switch:.2f} mm", transform=axes[0].get_xaxis_transform(), color="#0072B2", fontsize=8, va="top")
    axes[0].text(rigid_event + 0.08, 0.82, f"rigid onset {rigid_event:.2f} mm", transform=axes[0].get_xaxis_transform(), color="black", fontsize=8, va="top")
    axes[0].axhline(0.0, color="0.45", lw=0.8)
    axes[0].set_xlabel(r"top compression $U_2$ [mm]")
    axes[0].set_ylabel(r"total slit opening $\Theta$ [deg]")
    axes[0].set_title("A. Active-set bifurcation map")

    axes[1].plot(r["U2_mm"], r["slit_x_mm"], "--", color="black", lw=2.0, label="rigid carrier")
    axes[1].plot(b["U2_mm"], b["slit_x_mm"], color="#0072B2", lw=2.5, label="with beam bending")
    axes[1].axhline(0.0, color="0.45", lw=0.8)
    axes[1].set_xlabel(r"top compression $U_2$ [mm]")
    axes[1].set_ylabel(r"slit-mouth $\Delta x_s=50u$ [mm]")
    axes[1].set_title("B. Slit lateral path")

    axes[2].plot(b["U2_mm"], b["psi_lower_deg"], color="#0072B2", lw=2.4, label=r"lower beam $\psi^-$")
    axes[2].plot(b["U2_mm"], b["psi_upper_deg"], color="#D55E00", lw=2.4, label=r"upper beam $\psi^+$")
    axes[2].axhline(0.0, color="0.45", lw=0.8)
    axes[2].set_xlabel(r"top compression $U_2$ [mm]")
    axes[2].set_ylabel("signed carrier bending [deg]")
    axes[2].set_title("C. Condensed beam bending coordinates")

    for ax in axes:
        ax.grid(alpha=0.20)
        ax.set_xlim(0.0, 10.0)
        ax.legend(fontsize=7.5, loc="best")
    fig.suptitle("One asymmetric pretilted slit under compression: rigid carriers vs one-midpoint beam bending", fontweight="bold")
    fig.savefig(FIG / "one_unit_bending_vs_rigid_bifurcation.png", dpi=320)
    fig.savefig(FIG / "one_unit_bending_vs_rigid_bifurcation.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(8.2, 9.0), sharex=True, constrained_layout=True)
    axes[0].plot(r["U2_mm"], r["theta_deg"], "--", color="black", lw=2.0, label="rigid")
    axes[0].plot(b["U2_mm"], b["theta_deg"], color="#0072B2", lw=2.5, label="bending")
    axes[0].set_ylabel(r"$\Theta$ [deg]")
    axes[1].plot(r["U2_mm"], r["slit_x_mm"], "--", color="black", lw=2.0)
    axes[1].plot(b["U2_mm"], b["slit_x_mm"], color="#0072B2", lw=2.5)
    axes[1].set_ylabel(r"$\Delta x_s$ [mm]")
    axes[2].plot(b["U2_mm"], b["psi_lower_deg"], color="#0072B2", lw=2.4, label=r"lower $\psi^-$")
    axes[2].plot(b["U2_mm"], b["psi_upper_deg"], color="#D55E00", lw=2.4, label=r"upper $\psi^+$")
    axes[2].set_ylabel("bending [deg]")
    axes[2].set_xlabel(r"top compression $U_2$ [mm]")
    for ax in axes:
        ax.grid(alpha=0.20)
        ax.axhline(0.0, color="0.45", lw=0.8)
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            ax.legend(fontsize=8, loc="best")
    fig.suptitle("Selected unilateral paths", fontweight="bold")
    fig.savefig(FIG / "one_unit_selected_paths_stacked.png", dpi=300)
    fig.savefig(FIG / "one_unit_selected_paths_stacked.pdf")
    plt.close(fig)


def interpolate_event(frame: pd.DataFrame) -> float:
    opened = frame[(frame["ok"] == True) & (frame["branch"] == "open")]
    return float(opened["eps"].min()) if not opened.empty else math.nan


def main() -> None:
    closed, switch = closed_continuation()
    atlas = bending_root_inventory(closed)
    bending_selected = reachable_path(closed, switch)
    rigid_selected = rigid_path()

    closed.to_csv(TAB / "bending_closed_branch.csv", index=False)
    atlas.to_csv(TAB / "bending_open_root_inventory.csv", index=False)
    bending_selected.to_csv(TAB / "bending_selected_unilateral_path.csv", index=False)
    rigid_selected.to_csv(TAB / "rigid_selected_unilateral_path.csv", index=False)
    make_plots(rigid_selected, closed, atlas, bending_selected, switch)

    rigid_event = float(rigid_selected.loc[rigid_selected["branch"] == "open", "eps"].min())
    bending_event = interpolate_event(bending_selected)
    b = add_plot_coordinates(bending_selected[bending_selected["ok"] == True])
    r = add_plot_coordinates(rigid_selected)
    summary = {
        "case": CASE,
        "parameter_policy": "no refit; inherit ks, ka, kt, lH and use 4EI/L=k_alpha",
        "kb_coefficient": P.kb,
        "rigid_opening_event_eps": rigid_event,
        "rigid_opening_event_U2_mm": TOTAL_HEIGHT_MM * rigid_event,
        "bending_closed_reaction_zero_eps": switch,
        "bending_opening_event_eps_sampled": bending_event,
        "bending_opening_event_U2_mm_sampled": TOTAL_HEIGHT_MM * bending_event,
        "event_shift_U2_mm": TOTAL_HEIGHT_MM * (bending_event - rigid_event),
        "rigid_end_slit_x_mm": float(r.iloc[-1]["slit_x_mm"]),
        "bending_end_slit_x_mm": float(b.iloc[-1]["slit_x_mm"]),
        "bending_end_lower_psi_deg": float(b.iloc[-1]["psi_lower_deg"]),
        "bending_end_upper_psi_deg": float(b.iloc[-1]["psi_upper_deg"]),
        "bending_root_rows": int(len(atlas)),
    }
    (TAB / "comparison_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
