from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import root


@dataclass(frozen=True)
class Params:
    """Two-half extension of the verified one-slit reduced model.

    Lengths are normalized by the old half-height L/2=50 mm.  The slit is at
    y/L=kink_y_ratio, hence the lower and upper normalized spans are
    1+2*kink_y_ratio and 1-2*kink_y_ratio.  Reflecting the upper half about the
    slit plane gives the same local kinematics as the lower half.  Averaging
    both half energies makes kink_y_ratio=0 reduce exactly to the previously
    verified symmetric one-half model.
    """

    ks: float = 1.0
    ka: float = 0.04366321288248944
    kt: float = 0.016070754369099924
    lH: float = 0.1894283011561008
    lx: float = 0.0
    kink_y_ratio: float = 0.0
    axial_length_scaling: bool = True

    @property
    def lower_span(self) -> float:
        return 1.0 + 2.0 * self.kink_y_ratio

    @property
    def upper_span(self) -> float:
        return 1.0 - 2.0 * self.kink_y_ratio

    def validate(self) -> None:
        if self.lower_span <= 0.2 or self.upper_span <= 0.2:
            raise ValueError("kink is too close to a frame end")


def clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def half_geom(eps: float, u: float, theta: float, span: float, p: Params) -> dict[str, float]:
    eta = 0.5 * theta
    c = math.cos(eta)
    s = math.sin(eta)
    x = p.lx + u + p.lH * (c - 1.0)
    z = span * (1.0 - eps) - p.lH * s
    ell = max(math.hypot(x, z), 1.0e-14)
    ell0 = math.hypot(p.lx, span)
    beta0 = math.atan2(span, p.lx)
    alpha = math.acos(clamp((c * x - s * z) / ell))
    return {
        "eta": eta,
        "x": x,
        "z": z,
        "ell": ell,
        "ell0": ell0,
        "alpha": alpha,
        "beta0": beta0,
        "delta_alpha": alpha - beta0,
    }


def half_elastic_energy(eps: float, u: float, theta: float, span: float, p: Params) -> float:
    g = half_geom(eps, u, theta, span, p)
    axial_weight = 1.0 / span if p.axial_length_scaling else 1.0
    return axial_weight * p.ks * (g["ell"] - g["ell0"]) ** 2 + p.ka * g["delta_alpha"] ** 2


def energy(eps: float, u: float, theta: float, p: Params) -> float:
    p.validate()
    lower = half_elastic_energy(eps, u, theta, p.lower_span, p)
    upper = half_elastic_energy(eps, u, theta, p.upper_span, p)
    return 0.5 * (lower + upper) + 0.5 * p.kt * theta**2


def _half_energy_with_base_z(u: float, theta: float, base_z: float, span0: float, p: Params) -> float:
    eta = 0.5 * theta
    c = math.cos(eta)
    s = math.sin(eta)
    x = p.lx + u + p.lH * (c - 1.0)
    z = base_z - p.lH * s
    ell = max(math.hypot(x, z), 1.0e-14)
    ell0 = math.hypot(p.lx, span0)
    beta0 = math.atan2(span0, p.lx)
    alpha = math.acos(clamp((c * x - s * z) / ell))
    axial_weight = 1.0 / span0 if p.axial_length_scaling else 1.0
    return axial_weight * p.ks * (ell - ell0) ** 2 + p.ka * (alpha - beta0) ** 2


def energy_free_vertical(eps: float, u: float, v: float, theta: float, p: Params) -> float:
    """Full asymmetric energy with the kink vertical redistribution free.

    v is the kink vertical displacement relative to the affine material
    position.  Positive v lengthens the lower current span and shortens the
    upper current span while total end shortening remains prescribed.
    """
    p.validate()
    lower_z = p.lower_span * (1.0 - eps) + v
    upper_z = p.upper_span * (1.0 - eps) - v
    lower = _half_energy_with_base_z(u, theta, lower_z, p.lower_span, p)
    upper = _half_energy_with_base_z(u, theta, upper_z, p.upper_span, p)
    return 0.5 * (lower + upper) + 0.5 * p.kt * theta**2


def grad_free_vertical(eps: float, u: float, v: float, theta: float, p: Params, mode: str = "free") -> np.ndarray:
    q = np.array([u, v, theta], dtype=float)
    steps = np.array([1.0e-6, 1.0e-6, 1.0e-6])
    indices = (0, 1) if mode == "closed" else (0, 1, 2)
    out = []
    for index in indices:
        dq = np.zeros(3)
        dq[index] = steps[index]
        plus = energy_free_vertical(eps, *(q + dq), p)
        minus = energy_free_vertical(eps, *(q - dq), p)
        out.append((plus - minus) / (2.0 * steps[index]))
    return np.asarray(out)


def hessian_free_vertical(eps: float, u: float, v: float, theta: float, p: Params, mode: str = "free") -> np.ndarray:
    q = np.array([u, v, theta], dtype=float)
    active = (0, 1) if mode == "closed" else (0, 1, 2)
    h = 2.0e-5
    H = np.zeros((len(active), len(active)))
    for j_local, j in enumerate(active):
        dq = np.zeros(3)
        dq[j] = h
        gp = grad_free_vertical(eps, *(q + dq), p, mode=mode)
        gm = grad_free_vertical(eps, *(q - dq), p, mode=mode)
        H[:, j_local] = (gp - gm) / (2.0 * h)
    return 0.5 * (H + H.T)


def opening_drive_free_vertical(eps: float, u: float, v: float, p: Params) -> float:
    return float(grad_free_vertical(eps, u, v, 0.0, p, mode="free")[2])


def closed_continuation_free_vertical(case: str, p: Params, eps_max: float = 0.10, n: int = 501) -> tuple[pd.DataFrame, dict]:
    rows = []
    previous = np.array([0.0, 0.0])
    previous_g = None
    switch_eps = math.nan
    eps_values = np.linspace(0.0, eps_max, n)
    for index, eps in enumerate(eps_values):
        seeds = [previous, np.array([0.0, 0.0])]
        seeds += [previous + np.array([du, dv]) for du in (-0.02, 0.02) for dv in (-0.01, 0.01)]
        candidates = []
        for seed in seeds:
            sol = root(lambda z: grad_free_vertical(float(eps), float(z[0]), float(z[1]), 0.0, p, mode="closed"), seed, method="hybr")
            u, v = map(float, sol.x)
            if abs(u) > 0.75 or abs(v) > 0.30:
                continue
            residual = grad_free_vertical(float(eps), u, v, 0.0, p, mode="closed")
            # MINPACK may report "not making good progress" at the exact
            # relaxed state even though the finite-difference residual is at
            # machine precision.  Acceptance is therefore controlled by the
            # physical residual below, not by the optimizer status flag alone.
            if np.linalg.norm(residual) > 1.0e-7:
                continue
            H = hessian_free_vertical(float(eps), u, v, 0.0, p, mode="closed")
            eig = np.linalg.eigvalsh(H)
            row = {"u": u, "v": v, "min_eig": float(eig[0]), "stable": bool(np.all(eig > 0.0))}
            if all(np.linalg.norm(sol.x - np.array([old["u"], old["v"]])) > 2.0e-4 for old in candidates):
                candidates.append(row)
        stable = [row for row in candidates if row["stable"]]
        pool = stable if stable else candidates
        if not pool:
            rows.append({"case": case, "eps": float(eps), "branch": "closed", "ok": False})
            continue
        chosen = min(pool, key=lambda row: math.hypot(row["u"] - previous[0], row["v"] - previous[1]))
        g = opening_drive_free_vertical(float(eps), chosen["u"], chosen["v"], p)
        rows.append({"case": case, "eps": float(eps), "branch": "closed", "ok": True, **chosen, "theta": 0.0, "g_theta": g, "admissible": bool(g >= -1.0e-8)})
        if previous_g is not None and previous_g >= 0.0 > g and not np.isfinite(switch_eps):
            e0 = float(eps_values[index - 1])
            switch_eps = e0 - previous_g * (float(eps) - e0) / (g - previous_g)
        previous = np.array([chosen["u"], chosen["v"]])
        previous_g = g
    frame = pd.DataFrame(rows)
    summary = {
        "case": case,
        "kink_y_ratio": p.kink_y_ratio,
        "lx": p.lx,
        "switch_eps_closed_gtheta": switch_eps,
        "max_abs_v": float(frame.loc[frame["ok"] == True, "v"].abs().max()),
    }
    return frame, summary


def _open_from_seed_free_vertical(eps: float, p: Params, seed: np.ndarray) -> dict | None:
    sol = root(lambda z: grad_free_vertical(eps, float(z[0]), float(z[1]), float(z[2]), p, mode="free"), seed, method="hybr")
    if not sol.success:
        return None
    u, v, theta = map(float, sol.x)
    if abs(u) > 0.75 or abs(v) > 0.30 or theta < -1.0e-7 or theta > 2.4:
        return None
    if np.linalg.norm(grad_free_vertical(eps, u, v, theta, p, mode="free")) > 8.0e-7:
        return None
    H = hessian_free_vertical(eps, u, v, theta, p, mode="free")
    eig = np.linalg.eigvalsh(H)
    return {
        "u": u,
        "v": v,
        "theta": max(0.0, theta),
        "energy": energy_free_vertical(eps, u, v, max(0.0, theta), p),
        "g_theta": 0.0,
        "min_eig": float(eig[0]),
        "max_eig": float(eig[-1]),
        "stable": bool(np.all(eig > 0.0)),
        "admissible": True,
    }


def continuation_free_vertical(case: str, p: Params, eps_max: float = 0.10, n: int = 501) -> tuple[pd.DataFrame, dict]:
    closed, closed_summary = closed_continuation_free_vertical(case, p, eps_max=eps_max, n=n)
    switch_eps = float(closed_summary["switch_eps_closed_gtheta"])
    if not np.isfinite(switch_eps):
        summary = {
            **closed_summary,
            "first_open_eps": math.nan,
            "max_open_theta": math.nan,
            "min_open_lambda": math.nan,
            "open_count": 0,
        }
        return closed, summary

    kept_closed = closed[closed["eps"] <= switch_eps].copy()
    eps_values = closed.loc[closed["eps"] > switch_eps, "eps"].to_numpy(float)
    last = kept_closed[kept_closed["ok"] == True].iloc[-1]
    previous = np.array([float(last["u"]), float(last["v"]), 0.02])
    open_rows = []
    for eps in eps_values:
        seeds = [previous]
        seeds += [np.array([previous[0] + du, previous[1] + dv, theta]) for du in (0.0, -0.03, 0.03, -0.08, 0.08) for dv in (0.0, -0.015, 0.015) for theta in (max(previous[2], 0.02), 0.05, 0.12, 0.28, 0.55, 0.90)]
        candidates = []
        for seed in seeds:
            row = _open_from_seed_free_vertical(float(eps), p, seed)
            if row is None or row["theta"] <= 1.0e-6 or not row["stable"]:
                continue
            if all(np.linalg.norm(np.array([row["u"], row["v"], row["theta"]]) - np.array([old["u"], old["v"], old["theta"]])) > 3.0e-4 for old in candidates):
                candidates.append(row)
        if not candidates:
            open_rows.append({"case": case, "eps": float(eps), "branch": "open", "ok": False})
            continue
        chosen = min(candidates, key=lambda row: abs(row["u"] - previous[0]) + abs(row["v"] - previous[1]) + 0.25 * abs(row["theta"] - previous[2]))
        open_rows.append({"case": case, "eps": float(eps), "branch": "open", "ok": True, **chosen})
        previous = np.array([chosen["u"], chosen["v"], chosen["theta"]])
    opened = pd.DataFrame(open_rows)
    frame = pd.concat([kept_closed, opened], ignore_index=True)
    ok_open = opened[opened["ok"] == True]
    summary = {
        **closed_summary,
        "first_open_eps": float(ok_open["eps"].min()) if not ok_open.empty else math.nan,
        "max_open_theta": float(ok_open["theta"].max()) if not ok_open.empty else math.nan,
        "min_open_lambda": float(ok_open["min_eig"].min()) if not ok_open.empty else math.nan,
        "open_count": int(len(ok_open)),
    }
    return frame, summary


def root_inventory_free_vertical(case: str, p: Params, eps_values: np.ndarray) -> pd.DataFrame:
    rows = []
    previous_closed: list[np.ndarray] = []
    previous_open: list[np.ndarray] = []
    for index, eps in enumerate(eps_values):
        closed_roots = []
        cseeds = list(previous_closed)
        cseeds += [np.array([u, v]) for u in np.linspace(-0.55, 0.55, 17) for v in (-0.04, 0.0, 0.04)]
        for seed in cseeds:
            sol = root(lambda z: grad_free_vertical(float(eps), float(z[0]), float(z[1]), 0.0, p, mode="closed"), seed, method="hybr")
            u, v = map(float, sol.x)
            if abs(u) > 0.75 or abs(v) > 0.30 or np.linalg.norm(grad_free_vertical(float(eps), u, v, 0.0, p, mode="closed")) > 1.0e-7:
                continue
            vector = np.array([u, v])
            if any(np.linalg.norm(vector - old) < 2.0e-4 for old in closed_roots):
                continue
            closed_roots.append(vector)
            H = hessian_free_vertical(float(eps), u, v, 0.0, p, mode="closed")
            eig = np.linalg.eigvalsh(H)
            g = opening_drive_free_vertical(float(eps), u, v, p)
            rows.append({
                "case": case, "branch": "closed", "eps": float(eps), "u": u, "v": v, "theta": 0.0,
                "energy": energy_free_vertical(float(eps), u, v, 0.0, p), "g_theta": g,
                "min_eig": float(eig[0]), "max_eig": float(eig[-1]),
                "stable": bool(np.all(eig > 0.0)), "admissible": bool(g >= -1.0e-8),
            })
        previous_closed = closed_roots

        seeds = list(previous_open)
        for old in previous_open:
            seeds += [old + np.array([du, dv, dt]) for du in (-0.015, 0.0, 0.015) for dv in (-0.008, 0.0, 0.008) for dt in (-0.025, 0.0, 0.025)]
        if index % 8 == 0 or len(previous_open) < 2:
            seeds += [np.array([u, v, theta]) for u in np.linspace(-0.50, 0.50, 9) for v in (-0.04, 0.0, 0.04) for theta in np.linspace(-1.2, 1.2, 9)]
        open_roots = []
        for seed in seeds:
            sol = root(lambda z: grad_free_vertical(float(eps), float(z[0]), float(z[1]), float(z[2]), p, mode="free"), seed, method="hybr")
            if not sol.success:
                continue
            u, v, theta = map(float, sol.x)
            if abs(u) > 0.75 or abs(v) > 0.30 or abs(theta) > 2.4 or abs(theta) < 1.0e-5:
                continue
            if np.linalg.norm(grad_free_vertical(float(eps), u, v, theta, p, mode="free")) > 8.0e-7:
                continue
            vector = np.array([u, v, theta])
            if any(np.linalg.norm(vector - old) < 3.0e-4 for old in open_roots):
                continue
            open_roots.append(vector)
            H = hessian_free_vertical(float(eps), u, v, theta, p, mode="free")
            eig = np.linalg.eigvalsh(H)
            rows.append({
                "case": case, "branch": "open", "eps": float(eps), "u": u, "v": v, "theta": theta,
                "energy": energy_free_vertical(float(eps), u, v, theta, p), "g_theta": 0.0,
                "min_eig": float(eig[0]), "max_eig": float(eig[-1]),
                "stable": bool(np.all(eig > 0.0)), "admissible": bool(theta >= 0.0),
            })
        previous_open = open_roots
    frame = pd.DataFrame(rows)
    frame["physical"] = frame["stable"] & frame["admissible"]
    return frame


def old_symmetric_energy(eps: float, u: float, theta: float, p: Params) -> float:
    """Original one-half expression, used only for the reduction audit."""
    eta = 0.5 * theta
    c = math.cos(eta)
    s = math.sin(eta)
    x = p.lx + u + p.lH * (c - 1.0)
    z = 1.0 * (1.0 - eps) - p.lH * s
    ell = max(math.hypot(x, z), 1.0e-14)
    ell0 = math.hypot(p.lx, 1.0)
    beta0 = math.atan2(1.0, p.lx)
    alpha = math.acos(clamp((c * x - s * z) / ell))
    return p.ks * (ell - ell0) ** 2 + p.ka * (alpha - beta0) ** 2 + 0.5 * p.kt * theta**2


def grad(eps: float, u: float, theta: float, p: Params, mode: str = "free") -> np.ndarray:
    hu = 1.0e-6
    ht = 1.0e-6
    du = (energy(eps, u + hu, theta, p) - energy(eps, u - hu, theta, p)) / (2.0 * hu)
    if mode == "closed":
        return np.array([du])
    dt = (energy(eps, u, theta + ht, p) - energy(eps, u, theta - ht, p)) / (2.0 * ht)
    return np.array([du, dt])


def hessian(eps: float, u: float, theta: float, p: Params, mode: str = "free") -> np.ndarray:
    hu = 2.0e-5
    ht = 2.0e-5
    e00 = energy(eps, u, theta, p)
    huu = (energy(eps, u + hu, theta, p) - 2.0 * e00 + energy(eps, u - hu, theta, p)) / hu**2
    if mode == "closed":
        return np.array([[huu]])
    htt = (energy(eps, u, theta + ht, p) - 2.0 * e00 + energy(eps, u, theta - ht, p)) / ht**2
    epp = energy(eps, u + hu, theta + ht, p)
    epm = energy(eps, u + hu, theta - ht, p)
    emp = energy(eps, u - hu, theta + ht, p)
    emm = energy(eps, u - hu, theta - ht, p)
    hut = (epp - epm - emp + emm) / (4.0 * hu * ht)
    return np.array([[huu, hut], [hut, htt]])


def opening_drive(eps: float, u: float, p: Params) -> float:
    return float(grad(eps, u, 0.0, p, mode="free")[1])


def _unique(values: list[np.ndarray], value: np.ndarray, tol: float) -> bool:
    if all(np.linalg.norm(value - previous) > tol for previous in values):
        values.append(np.asarray(value, dtype=float))
        return True
    return False


def closed_candidates(eps: float, p: Params, seeds: list[float] | np.ndarray) -> list[dict]:
    roots: list[np.ndarray] = []
    rows: list[dict] = []
    for seed in seeds:
        sol = root(lambda z: grad(eps, float(z[0]), 0.0, p, mode="closed"), [float(seed)], method="hybr")
        if not sol.success:
            continue
        u = float(sol.x[0])
        if not np.isfinite(u) or abs(u) > 0.75:
            continue
        if abs(grad(eps, u, 0.0, p, mode="closed")[0]) > 1.0e-7:
            continue
        if not _unique(roots, np.array([u]), 2.0e-4):
            continue
        lam = float(hessian(eps, u, 0.0, p, mode="closed")[0, 0])
        g = opening_drive(eps, u, p)
        rows.append({
            "u": u,
            "theta": 0.0,
            "energy": energy(eps, u, 0.0, p),
            "g_theta": g,
            "min_eig": lam,
            "stable": bool(lam > 0.0),
            "admissible": bool(g >= -1.0e-8),
        })
    return sorted(rows, key=lambda row: row["u"])


def free_candidates(eps: float, p: Params, seeds: list[tuple[float, float]]) -> list[dict]:
    roots: list[np.ndarray] = []
    rows: list[dict] = []
    for seed in seeds:
        sol = root(lambda z: grad(eps, float(z[0]), float(z[1]), p, mode="free"), seed, method="hybr")
        if not sol.success:
            continue
        u, theta = map(float, sol.x)
        if not np.isfinite(u) or not np.isfinite(theta) or abs(u) > 0.75 or abs(theta) > 2.4:
            continue
        if abs(theta) < 1.0e-5:
            continue
        if np.linalg.norm(grad(eps, u, theta, p, mode="free")) > 7.0e-7:
            continue
        if not _unique(roots, np.array([u, theta]), 3.0e-4):
            continue
        H = hessian(eps, u, theta, p, mode="free")
        eig = np.linalg.eigvalsh(H)
        rows.append({
            "u": u,
            "theta": theta,
            "energy": energy(eps, u, theta, p),
            "g_theta": 0.0,
            "min_eig": float(eig[0]),
            "max_eig": float(eig[-1]),
            "stable": bool(np.all(eig > 0.0)),
            "admissible": bool(theta >= 0.0),
        })
    return sorted(rows, key=lambda row: (row["u"], row["theta"]))


def root_inventory(case: str, p: Params, eps_values: np.ndarray) -> pd.DataFrame:
    rows: list[dict] = []
    previous_closed: list[float] = []
    previous_free: list[tuple[float, float]] = []
    base_u = np.linspace(-0.60, 0.60, 25)
    base_theta = np.linspace(-1.40, 1.40, 15)
    for index, eps in enumerate(eps_values):
        cseeds = list(base_u) + previous_closed + [0.0]
        closed = closed_candidates(float(eps), p, cseeds)
        previous_closed = [row["u"] for row in closed]
        for row in closed:
            rows.append({"case": case, "branch": "closed", "eps": float(eps), **row})

        fseeds = list(previous_free)
        for u, theta in previous_free:
            fseeds.extend([(u + du, theta + dt) for du in (-0.015, 0.0, 0.015) for dt in (-0.025, 0.0, 0.025)])
        if index % 8 == 0 or len(previous_free) < 2:
            fseeds.extend((float(u), float(theta)) for u in np.linspace(-0.55, 0.55, 13) for theta in base_theta)
        free = free_candidates(float(eps), p, fseeds)
        previous_free = [(row["u"], row["theta"]) for row in free]
        for row in free:
            rows.append({"case": case, "branch": "open", "eps": float(eps), **row})
    out = pd.DataFrame(rows)
    if not out.empty:
        out["physical"] = out["stable"] & out["admissible"]
    return out


def _choose_closed(candidates: list[dict], previous_u: float, direction: float) -> dict | None:
    if not candidates:
        return None
    stable = [row for row in candidates if row["stable"]]
    pool = stable if stable else candidates
    directional = [row for row in pool if direction * (row["u"] - previous_u) >= -1.0e-3]
    if directional:
        pool = directional
    return min(pool, key=lambda row: abs(row["u"] - previous_u))


def _open_from_seed(eps: float, p: Params, seed: tuple[float, float]) -> dict | None:
    sol = root(lambda z: grad(eps, float(z[0]), float(z[1]), p, mode="free"), seed, method="hybr")
    if not sol.success:
        return None
    u, theta = map(float, sol.x)
    if theta < -1.0e-7 or abs(u) > 0.75 or theta > 2.4:
        return None
    if np.linalg.norm(grad(eps, u, theta, p, mode="free")) > 7.0e-7:
        return None
    H = hessian(eps, u, theta, p, mode="free")
    eig = np.linalg.eigvalsh(H)
    return {
        "u": u,
        "theta": max(0.0, theta),
        "energy": energy(eps, u, max(0.0, theta), p),
        "g_theta": 0.0,
        "min_eig": float(eig[0]),
        "max_eig": float(eig[-1]),
        "stable": bool(np.all(eig > 0.0)),
        "admissible": True,
    }


def continuation(case: str, p: Params, eps_max: float = 0.10, n: int = 501, direction: float = 1.0) -> tuple[pd.DataFrame, dict]:
    eps_values = np.linspace(0.0, eps_max, n)
    rows: list[dict] = []
    state = "closed"
    previous_u = 0.0
    previous_theta = 0.0
    previous_g: float | None = None
    switch_eps = math.nan
    for index, eps in enumerate(eps_values):
        if state == "closed":
            seeds = list(np.linspace(-0.55, 0.55, 19)) + [previous_u, previous_u + direction * 0.01, previous_u + direction * 0.05]
            chosen = _choose_closed(closed_candidates(float(eps), p, seeds), previous_u, direction)
            if chosen is None:
                rows.append({"case": case, "eps": float(eps), "branch": "closed", "ok": False})
                continue
            rows.append({"case": case, "eps": float(eps), "branch": "closed", "ok": True, **chosen})
            g = float(chosen["g_theta"])
            if previous_g is not None and previous_g >= 0.0 > g:
                e0 = float(eps_values[index - 1])
                switch_eps = e0 - previous_g * (float(eps) - e0) / (g - previous_g)
                state = "open"
                previous_u = float(chosen["u"])
                previous_theta = 0.02
            else:
                previous_u = float(chosen["u"])
                previous_g = g
            continue

        candidates: list[dict] = []
        trial_seeds = [(previous_u, max(previous_theta, 0.02))]
        trial_seeds += [(previous_u + du, theta) for du in (0.0, 0.03, -0.03, 0.08, -0.08) for theta in (0.04, 0.10, 0.22, 0.45, 0.80)]
        for seed in trial_seeds:
            row = _open_from_seed(float(eps), p, seed)
            if row is None or row["theta"] <= 1.0e-6 or not row["stable"]:
                continue
            if all(math.hypot(row["u"] - old["u"], row["theta"] - old["theta"]) > 3.0e-4 for old in candidates):
                candidates.append(row)
        if not candidates:
            rows.append({"case": case, "eps": float(eps), "branch": "open", "ok": False})
            continue
        chosen = min(candidates, key=lambda row: abs(row["u"] - previous_u) + 0.25 * abs(row["theta"] - previous_theta))
        rows.append({"case": case, "eps": float(eps), "branch": "open", "ok": True, **chosen})
        previous_u = float(chosen["u"])
        previous_theta = float(chosen["theta"])

    frame = pd.DataFrame(rows)
    opened = frame[(frame["branch"] == "open") & (frame["ok"] == True)]
    summary = {
        "case": case,
        "kink_y_ratio": p.kink_y_ratio,
        "kink_y_mm_for_L100": 100.0 * p.kink_y_ratio,
        "lower_span_mm": 50.0 * p.lower_span,
        "upper_span_mm": 50.0 * p.upper_span,
        "lx": p.lx,
        "switch_eps_closed_gtheta": switch_eps,
        "first_open_eps": float(opened["eps"].min()) if not opened.empty else math.nan,
        "max_open_theta": float(opened["theta"].max()) if not opened.empty else math.nan,
        "min_open_lambda": float(opened["min_eig"].min()) if not opened.empty else math.nan,
        "open_count": int(len(opened)),
    }
    return frame, summary
