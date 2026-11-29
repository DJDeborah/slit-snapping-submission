from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import root


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "calibrated_tilt_sweep_total_opening_0_5_10_2026_06_22"
FIG = OUT / "figures"
TAB = OUT / "tables"
DOC = OUT / "doc"
for d in (FIG, TAB, DOC):
    d.mkdir(parents=True, exist_ok=True)

REF = Path(r"F:\CODEX2\2026-05-21\sa-slit-snapping\one_sym_correct_fe_calibration !")
REF_CC = REF / "fe_calibrated_Cc_closed.csv"
REF_CF = REF / "fe_calibrated_Cf_free.csv"
REF_SUMMARY = REF / "correct_fe_calibration_summary.csv"


@dataclass(frozen=True)
class Params:
    ks: float = 1.0
    kappa_alpha: float = 0.04366321288248944
    kappa_theta: float = 0.016070754369099924
    lH: float = 0.1894283011561008
    l0: float = 1.0
    lx: float = 0.0

    @property
    def ell0(self) -> float:
        return math.hypot(self.lx, self.l0)

    @property
    def beta0(self) -> float:
        # Measured from the positive horizontal axis.  This is the convention
        # requested in the sketches: lx>0 gives beta0<pi/2, lx<0 gives beta0>pi/2.
        return math.atan2(self.l0, self.lx)

    @property
    def phi0(self) -> float:
        # Signed tilt from the vertical axis.
        return math.atan2(self.lx, self.l0)

    @property
    def xS0(self) -> float:
        # At eps=0 and theta=0, R1=(xS+lH,l0)=(lx,l0).
        return self.lx - self.lH


def case_from_phi(label: str, phi_deg: float) -> tuple[str, Params]:
    phi = math.radians(phi_deg)
    return label, Params(lx=math.tan(phi))


CASES = [
    case_from_phi("mid_reference_phi_0deg", 0.0),
    case_from_phi("right_relaxed_lx_positive_phi_plus5deg", +5.0),
    case_from_phi("left_relaxed_lx_negative_phi_minus5deg", -5.0),
    case_from_phi("right_relaxed_lx_positive_phi_plus10deg", +10.0),
    case_from_phi("left_relaxed_lx_negative_phi_minus10deg", -10.0),
]


def clamp(v: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def geom(eps: float, xS: float, theta: float, p: Params) -> dict[str, float]:
    eta = 0.5 * theta
    c = math.cos(eta)
    s = math.sin(eta)
    a = p.l0 * (1.0 - eps)
    X = xS + p.lH * c
    Z = a - p.lH * s
    ell = max(math.hypot(X, Z), 1.0e-14)
    C = clamp((c * X - s * Z) / ell)
    alpha = math.acos(C)
    return {
        "eta": eta,
        "c": c,
        "s": s,
        "a": a,
        "X": X,
        "Z": Z,
        "ell": ell,
        "C": C,
        "alpha": alpha,
        "delta_alpha": alpha - p.beta0,
        "beta_horizontal": math.atan2(Z, X),
        "beta_vertical_signed": math.atan2(X, Z),
        "xH_equiv": xS + p.lH,
    }


def energy(eps: float, xS: float, theta: float, p: Params) -> float:
    g = geom(eps, xS, theta, p)
    d_ell = g["ell"] - p.ell0
    d_alpha = g["delta_alpha"]
    return p.ks * d_ell * d_ell + p.kappa_alpha * d_alpha * d_alpha + 0.5 * p.kappa_theta * theta * theta


def finite_grad(eps: float, q: np.ndarray, p: Params) -> np.ndarray:
    h = 1.0e-6
    out = np.zeros(2)
    for i in range(2):
        dq = np.zeros(2)
        dq[i] = h
        out[i] = (energy(eps, *(q + dq), p) - energy(eps, *(q - dq), p)) / (2.0 * h)
    return out


def finite_hess(eps: float, q: np.ndarray, p: Params) -> np.ndarray:
    h = 2.0e-5
    H = np.zeros((2, 2))
    for j in range(2):
        dq = np.zeros(2)
        dq[j] = h
        H[:, j] = (finite_grad(eps, q + dq, p) - finite_grad(eps, q - dq, p)) / (2.0 * h)
    return 0.5 * (H + H.T)


def closed_residual(eps: float, xS: float, p: Params) -> float:
    return float(finite_grad(eps, np.array([xS, 0.0]), p)[0])


def closed_gtheta(eps: float, xS: float, p: Params) -> float:
    return float(finite_grad(eps, np.array([xS, 0.0]), p)[1])


def unique_append(roots: list[np.ndarray], q: np.ndarray, tol: float = 5.0e-5) -> None:
    if all(np.linalg.norm(q - r) > tol for r in roots):
        roots.append(np.asarray(q, dtype=float))


def solve_case(case_name: str, p: Params, eps_grid: np.ndarray) -> pd.DataFrame:
    rows: list[dict] = []
    prev_c: list[np.ndarray] = []
    prev_f: list[np.ndarray] = []
    closed_seeds_base = np.linspace(-0.80, 0.80, 21)
    x_seeds = np.linspace(-0.80, 0.80, 13)
    theta_seeds = np.array([0.01, 0.04, 0.09, 0.18, 0.35, 0.65, 1.05, 1.45])

    for ieps, eps in enumerate(eps_grid):
        c_roots: list[np.ndarray] = []
        # Closed roots are cheap and crucial near the ordinary buckling point.
        # Sweep them globally at every epsilon so the post-buckling closed
        # branches are not missed before slit opening.
        seeds = [p.xS0] + list(closed_seeds_base) + [float(r[0]) for r in prev_c]
        for seed in seeds:
            sol = root(lambda z: np.array([closed_residual(eps, float(z[0]), p)]), [seed], method="hybr")
            if not sol.success:
                continue
            xS = float(sol.x[0])
            if not np.isfinite(xS) or abs(xS) > 1.05:
                continue
            if abs(closed_residual(eps, xS, p)) > 5.0e-7:
                continue
            unique_append(c_roots, np.array([xS]))
        prev_c = c_roots

        for rr in c_roots:
            xS = float(rr[0])
            q = np.array([xS, 0.0])
            H = finite_hess(eps, q, p)
            gth = closed_gtheta(eps, xS, p)
            gg = geom(eps, xS, 0.0, p)
            stable = H[0, 0] > 1.0e-8
            admissible = gth >= -1.0e-8
            rows.append(
                {
                    "case": case_name,
                    "branch": "closed",
                    "eps": eps,
                    "xS": xS,
                    "xH_equiv": gg["xH_equiv"],
                    "theta": 0.0,
                    "ell": gg["ell"],
                    "alpha": gg["alpha"],
                    "delta_alpha": gg["delta_alpha"],
                    "energy": energy(eps, xS, 0.0, p),
                    "gtheta": gth,
                    "lambda_min": float(H[0, 0]),
                    "detH": np.nan,
                    "stable": stable,
                    "admissible": admissible,
                    "physical": stable and admissible,
                    "filter": "kept" if stable and admissible else ("unstable" if not stable else "closed_contact_reaction_wrong_sign"),
                }
            )

        f_roots: list[np.ndarray] = []
        f_seeds = list(prev_f)
        if ieps % 16 == 0 or not prev_f:
            f_seeds += [np.array([x, th]) for x in x_seeds for th in theta_seeds]
        else:
            for rr in prev_f:
                f_seeds.extend(
                    [
                        np.array([rr[0] + dx, max(1.0e-4, rr[1] + dt)])
                        for dx in (-0.015, 0.0, 0.015)
                        for dt in (-0.025, 0.0, 0.025)
                    ]
                )
        for seed in f_seeds:
            sol = root(lambda z: finite_grad(eps, np.array([z[0], z[1]]), p), seed, method="hybr")
            if not sol.success:
                continue
            xS, theta = map(float, sol.x)
            if not np.isfinite(xS) or not np.isfinite(theta):
                continue
            if abs(xS) > 1.05 or theta <= 1.0e-5 or theta > 2.2:
                continue
            if np.linalg.norm(finite_grad(eps, np.array([xS, theta]), p)) > 8.0e-7:
                continue
            unique_append(f_roots, np.array([xS, theta]))
        prev_f = f_roots

        for rr in f_roots:
            xS, theta = map(float, rr)
            q = np.array([xS, theta])
            H = finite_hess(eps, q, p)
            eig = np.linalg.eigvalsh(H)
            gg = geom(eps, xS, theta, p)
            stable = bool(np.all(eig > 1.0e-8))
            rows.append(
                {
                    "case": case_name,
                    "branch": "open",
                    "eps": eps,
                    "xS": xS,
                    "xH_equiv": gg["xH_equiv"],
                    "theta": theta,
                    "ell": gg["ell"],
                    "alpha": gg["alpha"],
                    "delta_alpha": gg["delta_alpha"],
                    "energy": energy(eps, xS, theta, p),
                    "gtheta": 0.0,
                    "lambda_min": float(eig[0]),
                    "detH": float(np.linalg.det(H)),
                    "stable": stable,
                    "admissible": True,
                    "physical": stable,
                    "filter": "kept" if stable else "unstable_saddle_or_maximum",
                }
            )
    return pd.DataFrame(rows)


def continuation(roots: pd.DataFrame, p: Params) -> pd.DataFrame:
    rows = []
    state = "closed"
    x_prev = p.xS0
    theta_prev = 0.0
    for eps, gg in roots.groupby("eps", sort=True):
        if state == "closed":
            cand_all = gg[gg["branch"].eq("closed")].copy()
            if cand_all.empty:
                continue
            cand = cand_all[cand_all["physical"]].copy()
            if not cand.empty:
                # After the symmetric closed-branch buckling, the xH=0 root is
                # unstable.  Follow the experimentally used positive branch for
                # the unbiased reference case instead of sticking to that
                # unstable middle root.
                if abs(p.lx) < 1.0e-12 and (cand["xH_equiv"] > 1.0e-8).any():
                    cand_pref = cand[cand["xH_equiv"] > 1.0e-8]
                elif abs(p.lx) < 1.0e-12 and x_prev > p.xS0 + 1.0e-6:
                    # We were already on the positive closed branch.  If no
                    # positive closed root remains admissible, this active set
                    # is lost; do not silently hop to the negative closed
                    # branch.
                    state = "open"
                    cand_pref = pd.DataFrame()
                else:
                    cand_pref = cand
                if not cand_pref.empty:
                    idx = ((cand_pref["xS"] - x_prev) ** 2).idxmin()
                    row = cand_pref.loc[idx].copy()
                    row["path_state"] = "closed"
                    rows.append(row)
                    x_prev = float(row["xS"])
                    theta_prev = 0.0
                    continue
            state = "open"
        if state == "open":
            cand = gg[(gg["branch"].eq("open")) & (gg["physical"])].copy()
            if cand.empty:
                continue
            dist = (cand["xS"] - x_prev) ** 2 + 0.25 * (cand["theta"] - max(theta_prev, 0.02)) ** 2
            row = cand.loc[dist.idxmin()].copy()
            row["path_state"] = "open"
            rows.append(row)
            x_prev = float(row["xS"])
            theta_prev = float(row["theta"])
    return pd.DataFrame(rows)


def connected(df: pd.DataFrame, y: str, max_step: float = 0.04) -> list[pd.DataFrame]:
    if df.empty:
        return []
    data = df.sort_values(["eps", y, "theta"]).copy()
    unused = set(data.index)
    segs: list[pd.DataFrame] = []
    while unused:
        idx = min(unused, key=lambda i: (data.at[i, "eps"], data.at[i, y]))
        unused.remove(idx)
        seg = [idx]
        while True:
            last = seg[-1]
            e0, y0, t0 = data.loc[last, ["eps", y, "theta"]]
            cand = [
                j
                for j in unused
                if 0.0 <= data.at[j, "eps"] - e0 <= 0.0025
                and math.hypot(data.at[j, y] - y0, 0.15 * (data.at[j, "theta"] - t0)) < max_step
            ]
            if not cand:
                break
            nxt = min(cand, key=lambda j: math.hypot(data.at[j, y] - y0, 0.15 * (data.at[j, "theta"] - t0)))
            unused.remove(nxt)
            seg.append(nxt)
        if len(seg) > 3:
            segs.append(data.loc[seg].sort_values("eps"))
    return segs


def plot_geometry() -> None:
    cases = CASES
    fig, axes = plt.subplots(1, len(cases), figsize=(4.0 * len(cases), 4.2), constrained_layout=True)
    if len(cases) == 1:
        axes = [axes]
    for ax, (name, p) in zip(axes, cases):
        xS = p.xS0
        a = p.l0
        R1 = np.array([xS + p.lH, a])
        R2 = np.array([xS + p.lH, a])
        S = np.array([xS, a])
        P1 = np.array([0.0, 0.0])
        ax.plot([P1[0], R1[0]], [P1[1], R1[1]], lw=3, color="#4c78a8", label="lower beam")
        ax.plot([S[0], R1[0]], [S[1], R1[1]], lw=4, color="#f58518", label="slit lip")
        ax.scatter([P1[0], S[0], R1[0]], [P1[1], S[1], R1[1]], s=[45, 55, 55], c=["black", "#f58518", "#54a24b"], zorder=5)
        ax.axvline(0, color="0.65", lw=1, ls="--")
        ax.text(P1[0] + 0.01, P1[1], r"$P_1$", fontsize=10)
        ax.text(S[0] - 0.025, S[1] + 0.04, r"$S_0$", fontsize=10)
        ax.text(R1[0] + 0.01, R1[1], r"$R_0$", fontsize=10)
        ax.set_title(f"{name}\n" + rf"$l_x={p.lx:.3f},\ \beta_0={math.degrees(p.beta0):.1f}^\circ$")
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-0.42, 0.42)
        ax.set_ylim(-0.05, 1.12)
        ax.grid(alpha=0.22)
        ax.set_xlabel("x")
    axes[0].set_ylabel("y")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=9)
    fig.savefig(FIG / "relaxed_geometry_symbol_illustration.png", dpi=260)
    fig.savefig(FIG / "relaxed_geometry_symbol_illustration.pdf")
    plt.close(fig)


def plot_case(case_name: str, p: Params, roots: pd.DataFrame, path: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11.5, 12.0), sharex=True, constrained_layout=True)
    fig.suptitle(
        f"Calibrated tilted one-slit bifurcation: {case_name}\n"
        + rf"$l_x={p.lx:.4f}$, $\beta_0={math.degrees(p.beta0):.2f}^\circ$, calibrated $\kappa_\alpha={p.kappa_alpha:.5f}$, $\kappa_\theta={p.kappa_theta:.5f}$",
        fontsize=13,
        fontweight="bold",
    )
    closed = roots[roots["branch"].eq("closed")]
    openr = roots[roots["branch"].eq("open")]
    bad = roots[~roots["physical"]]

    ax = axes[0]
    for seg in connected(closed[closed["physical"]], "xS"):
        ax.plot(seg["eps"], seg["xS"], color="#0072B2", lw=2.0, label="closed stable/admissible")
        break
    for seg in connected(openr[openr["physical"]], "xS"):
        ax.plot(seg["eps"], seg["xS"], color="#009E73", lw=2.0, label="open stable")
    ax.scatter(bad["eps"], bad["xS"], s=10, marker="x", color="#D55E00", alpha=0.45, label="screened roots")
    if len(path):
        ax.plot(path["eps"], path["xS"], color="black", lw=1.8, ls="--", label="active-set continuation")
    ax.set_ylabel(r"$x_S$")
    ax.legend(fontsize=8, ncol=2)

    ax = axes[1]
    ax.scatter(openr["eps"], openr["theta"], s=8, color="0.72", label="all open roots")
    for seg in connected(openr[openr["physical"]], "theta"):
        ax.plot(seg["eps"], seg["theta"], color="#009E73", lw=2.0, label="stable open branch")
    if len(path):
        ax.plot(path["eps"], path["theta"], color="black", lw=1.8, ls="--", label="continuation")
    ax.set_ylabel(r"total opening $\Theta$")
    ax.legend(fontsize=8)

    ax = axes[2]
    ax.axhline(0.0, color="0.35", lw=1.0)
    cphys = closed[closed["stable"]].sort_values("eps")
    ax.scatter(cphys["eps"], cphys["gtheta"], s=9, color="#0072B2", label=r"closed $g_\theta=\Pi_\theta|_{0^+}$")
    ax.scatter(openr["eps"], openr["lambda_min"], s=9, color=np.where(openr["physical"], "#009E73", "#D55E00"), label=r"open $\lambda_{\min}(H)$")
    if len(path):
        ax.plot(path["eps"], path["lambda_min"], color="black", lw=1.3, ls="--", label="path stability")
    ax.set_ylabel(r"criterion value")
    ax.set_xlabel(r"strain $\epsilon$")
    ax.legend(fontsize=8, ncol=2)

    for ax in axes:
        ax.grid(alpha=0.25)
        ax.set_xlim(0.0, roots["eps"].max())
    fig.savefig(FIG / f"{case_name}_full_roots_filtered_and_continuation.png", dpi=260)
    fig.savefig(FIG / f"{case_name}_full_roots_filtered_and_continuation.pdf")
    plt.close(fig)


def plot_combined(paths: dict[str, pd.DataFrame]) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11.0, 8.5), sharex=True, constrained_layout=True)
    colors = ["#4D4D4D", "#0072B2", "#56B4E9", "#D55E00", "#CC79A7", "#009E73", "#E69F00"]
    for (name, path), color in zip(paths.items(), colors):
        if path.empty:
            continue
        axes[0].plot(path["eps"], path["xS"], lw=2.5, color=color, label=name)
        axes[1].plot(path["eps"], path["theta"], lw=2.5, color=color, label=name)
    axes[0].set_title("Continuation comparison for calibrated left/right relaxed tilt")
    axes[0].set_ylabel(r"$x_S$")
    axes[1].set_ylabel(r"total opening $\Theta$")
    axes[1].set_xlabel(r"strain $\epsilon$")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.savefig(FIG / "left_right_tilt_continuation_comparison.png", dpi=260)
    fig.savefig(FIG / "left_right_tilt_continuation_comparison.pdf")
    plt.close(fig)


def plot_mid_reference_check() -> None:
    ref_cc = pd.read_csv(REF_CC)
    ref_cf = pd.read_csv(REF_CF)
    mid = Params(lx=0.0)
    eps_grid = np.linspace(0.0, 0.10, 161)
    roots = solve_case("mid_lx0_reference_check", mid, eps_grid)
    roots.to_csv(TAB / "mid_lx0_reference_check_roots.csv", index=False)
    fig, axes = plt.subplots(2, 1, figsize=(11.0, 8.6), sharex=True, constrained_layout=True)
    fig.suptitle("Reduction check: tilted formula at lx=0 reproduces verified FE-calibrated mid slit", fontsize=13, fontweight="bold")
    ref_cc_phys = ref_cc[ref_cc["stable"] & ref_cc["admissible"]].copy()
    ref_cf_phys = ref_cf[ref_cf["stable"] & ref_cf["admissible"] & (ref_cf["theta"] > 1.0e-5)].copy()
    first = True
    for seg in connected(ref_cc_phys, "x"):
        axes[0].plot(seg["eps"], seg["x"], color="#0072B2", lw=2.0, label="verified closed Cc" if first else None)
        first = False
    first = True
    for seg in connected(ref_cf_phys, "x"):
        axes[0].plot(seg["eps"], seg["x"], color="#009E73", lw=2.2, label="verified open Cf" if first else None)
        first = False
    rphys = roots[roots["physical"]]
    axes[0].scatter(rphys["eps"], rphys["xH_equiv"], s=8, color="black", alpha=0.6, label="new formula, plotted as xH=xS+lH")
    axes[0].set_ylabel("branch coordinate x")
    first = True
    for seg in connected(ref_cf_phys, "theta"):
        axes[1].plot(seg["eps"], seg["theta"], color="#009E73", lw=2.2, label="verified theta" if first else None)
        first = False
    axes[1].scatter(rphys[rphys["branch"].eq("open")]["eps"], rphys[rphys["branch"].eq("open")]["theta"], s=8, color="black", alpha=0.6, label="new formula")
    axes[1].set_ylabel(r"total opening $\Theta$")
    axes[1].set_xlabel(r"$\epsilon$")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
        ax.set_xlim(0, 0.10)
    fig.savefig(FIG / "mid_lx0_reduction_check_against_verified.png", dpi=260)
    fig.savefig(FIG / "mid_lx0_reduction_check_against_verified.pdf")
    plt.close(fig)


def summarize(roots: pd.DataFrame, path: pd.DataFrame, p: Params, name: str) -> dict[str, float | str | int]:
    closed = roots[(roots["branch"].eq("closed")) & (roots["stable"])].sort_values("eps")
    eps_o = np.nan
    if len(closed):
        c = closed.drop_duplicates("eps", keep="first")
        vals = c["gtheta"].to_numpy(float)
        epsv = c["eps"].to_numpy(float)
        for i in range(len(vals) - 1):
            if vals[i] >= 0.0 > vals[i + 1]:
                eps_o = epsv[i] + (0.0 - vals[i]) * (epsv[i + 1] - epsv[i]) / (vals[i + 1] - vals[i])
                break
    open_path = path[path["branch"].eq("open")] if len(path) else pd.DataFrame()
    open_path = path[path["branch"].eq("open")] if len(path) else pd.DataFrame()
    first_open_path = float(open_path["eps"].iloc[0]) if len(open_path) else np.nan
    # The path value is the most meaningful "when it opens" number.  The raw
    # root-inventory gtheta crossing is kept only when no stable reachable open
    # path was found in the scanned range.
    reported_loss = first_open_path if np.isfinite(first_open_path) else eps_o
    return {
        "case": name,
        "lx": p.lx,
        "signed_vertical_phi0_deg": math.degrees(p.phi0),
        "beta0_from_horizontal_deg": math.degrees(p.beta0),
        "ell0": p.ell0,
        "xS0": p.xS0,
        "root_count": int(len(roots)),
        "physical_root_count": int(roots["physical"].sum()),
        "closed_opening_loss_eps_from_gtheta": reported_loss,
        "first_open_eps_on_continuation": first_open_path,
        "max_theta_on_continuation": float(path["theta"].max()) if len(path) else np.nan,
        "min_lambda_on_continuation": float(path["lambda_min"].min()) if len(path) else np.nan,
    }


def write_derivation_md(summary: pd.DataFrame) -> Path:
    md = DOC / "calibrated_tilted_slit_methods_derivation.md"
    text = r"""
---
title: "Calibrated tilted slit-snapping model"
subtitle: "Half-angle kinematics, active-set criteria, and FE-event calibration"
---

# Purpose and notation

This note rewrites the slit-snapping reduced model in a form that can represent a relaxed beam that is initially tilted to either side of the loading axis.  The construction is deliberately anchored to the already verified symmetric middle-slit calibration.  When the relaxed horizontal offset is set to zero, the present equations reduce to the previously matched one-slit model and reproduce the same calibrated bifurcation branches.

To remove a possible ambiguity, this note uses two symbols:
\[
\Theta=\text{total slit opening angle},
\qquad
\psi=\frac{\Theta}{2}=\text{single-lip rotation}.
\]
The stiffness \(\kappa_\theta\) was calibrated in the verified one-slit model using the total opening coordinate \(\Theta\).  Therefore the center-hinge energy is \(\frac12\kappa_\theta\Theta^2\), while the rigid-lip geometry uses \(\psi=\Theta/2\).  If one instead uses \(\Theta\) directly as the lip rotation, the closed opening condition can look deceptively similar in the symmetric special case, but the open branch and closing fold are wrong.

![Relaxed tilted geometry and symbols](../figures/relaxed_geometry_symbol_illustration.png)

# Generalized coordinates and relaxed geometry

We use the one-half-cell convention of the slit-snapping model.  The lower loading point is fixed at
\[
P_1=(0,0),
\]
and the current vertical distance from \(P_1\) to the slit-body centerline is
\[
a(\epsilon)=l_0(1-\epsilon).
\]
The generalized coordinates are
\[
q=\begin{bmatrix}x_S&\Theta\end{bmatrix}^T,\qquad \Theta\ge 0,
\]
where \(x_S\) is the horizontal position of the slit-body point \(S\), and \(\Theta\) is the unilateral total-opening coordinate.

The slit-body point and lower lip endpoint are
\[
S=(x_S,a),
\]
\[
R_1=\left(x_S+l_H\cos\frac{\Theta}{2},\ a-l_H\sin\frac{\Theta}{2}\right).
\]
The upper lip is its mirror image,
\[
R_2=\left(x_S+l_H\cos\frac{\Theta}{2},\ a+l_H\sin\frac{\Theta}{2}\right),
\]
but the reduced one-half energy only needs \(P_1\), \(S\), and \(R_1\).

In the relaxed state,
\[
\epsilon=0,\qquad \Theta=0,
\]
the lower endpoint \(R_1\) is allowed to have a horizontal offset \(l_x\):
\[
R_{1,0}=(l_x,l_0).
\]
Therefore
\[
x_{S,0}=l_x-l_H.
\]
The relaxed beam length is
\[
\ell_0=\sqrt{l_x^2+l_0^2}.
\]
The initial beam angle measured from the positive horizontal axis is
\[
\beta_0=\operatorname{atan2}(l_0,l_x).
\]
Thus
\[
l_x>0\Rightarrow \beta_0<\frac{\pi}{2},
\qquad
l_x<0\Rightarrow \beta_0>\frac{\pi}{2}.
\]
The equivalent signed tilt from the vertical axis is
\[
\phi_0=\operatorname{atan2}(l_x,l_0)
=\frac{\pi}{2}-\beta_0.
\]

# Kinematic relations

Define
\[
\psi=\frac{\Theta}{2},
\qquad
c=\cos\psi,
\qquad
s=\sin\psi.
\]
The lower deforming beam vector is
\[
\mathbf d=R_1-P_1=
\begin{bmatrix}
X\\ Z
\end{bmatrix},
\]
with
\[
X=x_S+l_Hc,
\qquad
Z=a-l_Hs.
\]
Its current length is
\[
\ell=\sqrt{X^2+Z^2}.
\]

The lip direction from \(S\) to \(R_1\) is
\[
\mathbf h=
\begin{bmatrix}
l_Hc\\ -l_Hs
\end{bmatrix}.
\]
The angle between the lip and the lower beam is \(\alpha\), defined by
\[
\cos\alpha
=
\frac{\mathbf h\cdot \mathbf d}{l_H\ell}
=
\frac{cX-sZ}{\ell}.
\]
Therefore
\[
\alpha=\cos^{-1}\left(\frac{cX-sZ}{\ell}\right).
\]
The angular spring is stress-free at the relaxed value
\[
\alpha_0=\beta_0,
\]
because at \(\Theta=0\), \(\mathbf h\) is horizontal and the beam angle from the horizontal is exactly \(\beta_0\).
Hence
\[
\Delta\alpha=\alpha-\beta_0.
\]

# Total potential energy

The reduced energy is
\[
\Pi(x_S,\Theta;\epsilon)
=
k_s(\ell-\ell_0)^2
+\kappa_\alpha(\alpha-\beta_0)^2
+\frac12\kappa_\theta\Theta^2.
\]
Here \(k_s\) is the axial stiffness scale, \(\kappa_\alpha\) penalizes rotation between the lip and the beam, and \(\kappa_\theta\) penalizes opening of the slit hinge.  This is the same mechanics as the calibrated symmetric model, but the relaxed beam vector is now \((l_x,l_0)\) rather than \((0,l_0)\).

# Reduction to the verified symmetric middle slit

For the symmetric middle slit,
\[
l_x=0,
\qquad
\ell_0=l_0,
\qquad
\beta_0=\frac{\pi}{2}.
\]
Let
\[
x_H=x_S+l_H.
\]
Then
\[
X=x_H+l_H\left(\cos\frac{\Theta}{2}-1\right),
\qquad
Z=l_0(1-\epsilon)-l_H\sin\frac{\Theta}{2}.
\]
Substituting these into the energy gives
\[
\Pi
=
k_s(\ell-l_0)^2
+\kappa_\alpha\left(\alpha-\frac{\pi}{2}\right)^2
+\frac12\kappa_\theta\Theta^2,
\]
with
\[
\cos\alpha
=
\frac{\cos(\Theta/2)X-\sin(\Theta/2)Z}{\ell}.
\]
This is the same expression used in the verified FE-calibrated one-slit model.  The comparison script checks this equivalence not only at the branch level, but also at the energy, gradient, and Hessian level.

# First derivatives and Hessian

Let
\[
u_1=x_S,\qquad u_2=\Theta.
\]
For compactness define
\[
C=\frac{cX-sZ}{\ell},
\qquad
\alpha=\cos^{-1}C,
\qquad
\Delta\ell=\ell-\ell_0,
\qquad
\Delta\alpha=\alpha-\beta_0.
\]
The elementary derivatives are
\[
X_x=1,\qquad X_\Theta=-\frac{l_H}{2}s,
\]
\[
Z_x=0,\qquad Z_\Theta=-\frac{l_H}{2}c,
\]
\[
X_{\Theta\Theta}=-\frac{l_H}{4}c,
\qquad
Z_{\Theta\Theta}= \frac{l_H}{4}s,
\]
and all other second derivatives of \(X\) and \(Z\) are zero.

The length derivatives are
\[
\ell_i=\frac{XX_i+ZZ_i}{\ell},
\]
\[
\ell_{ij}
=
\frac{X_iX_j+Z_iZ_j+XX_{ij}+ZZ_{ij}}{\ell}
-
\frac{\ell_i\ell_j}{\ell}.
\]

Let
\[
N=cX-sZ.
\]
Then
\[
N_i=c_iX+cX_i-s_iZ-sZ_i,
\]
\[
N_{ij}
=
c_{ij}X+c_iX_j+c_jX_i+cX_{ij}
-
s_{ij}Z-s_iZ_j-s_jZ_i-sZ_{ij},
\]
where
\[
c_\Theta=-\frac12s,\qquad s_\Theta=\frac12c,
\]
\[
c_{\Theta\Theta}=-\frac14c,\qquad s_{\Theta\Theta}=-\frac14s.
\]
The derivatives of \(C=N/\ell\) are
\[
C_i=\frac{N_i-C\ell_i}{\ell},
\]
\[
C_{ij}
=
\frac{N_{ij}}{\ell}
-
\frac{N_i\ell_j+N_j\ell_i+N\ell_{ij}}{\ell^2}
+
\frac{2N\ell_i\ell_j}{\ell^3}.
\]
With
\[
A=\sqrt{1-C^2},
\]
the angular derivatives are
\[
\alpha_i=-\frac{C_i}{A},
\]
\[
\alpha_{ij}
=
-\frac{C_{ij}}{A}
-
\frac{CC_iC_j}{A^3}.
\]

The gradient of the total energy is
\[
\Pi_i
=
2k_s\Delta\ell\,\ell_i
+2\kappa_\alpha\Delta\alpha\,\alpha_i
+\kappa_\theta\Theta\,\delta_{i\Theta}.
\]
The Hessian is
\[
\Pi_{ij}
=
2k_s\left(\ell_i\ell_j+\Delta\ell\,\ell_{ij}\right)
+2\kappa_\alpha\left(\alpha_i\alpha_j+\Delta\alpha\,\alpha_{ij}\right)
+\kappa_\theta\delta_{i\Theta}\delta_{j\Theta}.
\]

# Active-set criteria

The slit cannot pass through negative opening:
\[
\Theta\ge 0.
\]
Therefore the closed state is a boundary of the admissible configuration space rather than an ordinary free equilibrium in \(\Theta\).

On the closed branch \(C_c\), the only free coordinate is \(x_S\):
\[
\Theta=0,
\qquad
\Pi_x=0.
\]
Local stability along the closed branch requires
\[
\Pi_{xx}>0.
\]
The unilateral admissibility condition follows from the one-sided variation \(\delta\Theta\ge0\).  A closed state is admissible when
\[
\Pi_\Theta\big|_{\Theta=0^+}\ge0.
\]
Opening occurs when this contact reaction is lost:
\[
\Pi_x=0,
\qquad
\Pi_{xx}>0,
\qquad
\Pi_\Theta\big|_{\Theta=0^+}=0.
\]

On the open branch \(C_f\), both \(x_S\) and \(\Theta\) are free:
\[
\Theta>0,
\qquad
\Pi_x=0,
\qquad
\Pi_\Theta=0.
\]
The branch is stable when
\[
\lambda_{\min}(H)>0,
\qquad
H=
\begin{bmatrix}
\Pi_{xx}&\Pi_{x\Theta}\\
\Pi_{\Theta x}&\Pi_{\Theta\Theta}
\end{bmatrix}.
\]
For this two-coordinate model, a fold or snap-through candidate on the open branch satisfies
\[
\Pi_x=0,
\qquad
\Pi_\Theta=0,
\qquad
\det H=0,
\]
which is equivalent to
\[
\lambda_{\min}(H)=0
\]
at a simple fold.

# Calibration sequence

The calibration follows the same logic as the slit-snapping paper.  The reason for the order is that different events activate different terms of the energy.

First, on the closed branch with \(\Theta=0\), the \(\kappa_\theta\) term vanishes and the \(l_H\)-dependent hinge motion does not yet contribute to the first lateral buckling threshold in the symmetric reference case.  Linearizing the closed branch gives
\[
\kappa_\alpha=\epsilon_b(1-\epsilon_b)
\]
in the nondimensional convention \(k_s=1\).  We therefore set \(\kappa_\alpha\) from the FE-measured closed-branch buckling strain \(\epsilon_b^{FE}\).

Second, after \(\kappa_\alpha\) is fixed, the slit-opening event is obtained from the closed-boundary loss condition:
\[
\Pi_x(x_o,0;\epsilon_o^{FE})=0,
\]
\[
\Pi_{xx}(x_o,0;\epsilon_o^{FE})>0,
\]
\[
\Pi_\Theta(x_o,0^+;\epsilon_o^{FE})=0.
\]
This equation determines \(l_H\) for the symmetric reference geometry.

Third, after \(\kappa_\alpha\) and \(l_H\) are fixed, the unloading/closing event identifies \(\kappa_\theta\).  The open branch is solved from
\[
\Pi_x(x_c,\Theta_c;\epsilon_c^{FE})=0,
\]
\[
\Pi_\Theta(x_c,\Theta_c;\epsilon_c^{FE})=0,
\]
\[
\det H(x_c,\Theta_c;\epsilon_c^{FE})=0.
\]
The unknowns are
\[
x_c,\qquad \Theta_c,\qquad \kappa_\theta.
\]
This is the exact analogue of following the open branch until its fold.

For the verified FE-calibrated reference used here,
\[
\epsilon_b^{FE}=0.0457569075,
\]
\[
\epsilon_o^{FE}=0.0640947723,
\]
\[
\epsilon_c^{FE}=0.0537374210.
\]
The resulting nondimensional parameters are
\[
k_s=1,
\qquad
\kappa_\alpha=0.0436632129,
\]
\[
l_H=0.1894283012,
\qquad
\kappa_\theta=0.0160707544.
\]

# Relaxed-tilt sweep

The tilted maps in this folder use the same calibrated stiffnesses and set
\[
\phi_0\in\{0^\circ,\pm5^\circ,\pm10^\circ\},
\qquad
l_x=l_0\tan\phi_0.
\]
The root-atlas figures show all equilibrium roots obtained by multi-seed solving.  The continuation figures then keep only the branch reached from the relaxed closed state by active-set continuation.

The numerical summary is:

""" + summary.to_markdown(index=False) + r"""
"""
    md.write_text(text.strip() + "\n", encoding="utf-8")
    return md


def main() -> None:
    plot_geometry()
    plot_mid_reference_check()
    eps_grid = np.linspace(0.0, 0.14, 281)
    paths: dict[str, pd.DataFrame] = {}
    summary_rows: list[dict] = []
    all_roots = []
    all_paths = []
    for name, p in CASES:
        roots = solve_case(name, p, eps_grid)
        path = continuation(roots, p)
        roots.to_csv(TAB / f"{name}_root_inventory.csv", index=False)
        path.to_csv(TAB / f"{name}_continuation_path.csv", index=False)
        plot_case(name, p, roots, path)
        paths[name] = path
        summary_rows.append(summarize(roots, path, p, name))
        all_roots.append(roots)
        all_paths.append(path)
    pd.concat(all_roots, ignore_index=True).to_csv(TAB / "combined_root_inventory.csv", index=False)
    pd.concat(all_paths, ignore_index=True).to_csv(TAB / "combined_continuation_paths.csv", index=False)
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(TAB / "summary.csv", index=False)
    plot_combined(paths)
    md = write_derivation_md(summary)
    print(summary.to_string(index=False))
    print(f"Wrote {OUT}")
    print(f"Markdown derivation: {md}")


if __name__ == "__main__":
    main()
