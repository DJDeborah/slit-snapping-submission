#!/usr/bin/env python3
"""Numerically verify that the previous-notation rewrite is energy-identical."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

from asymmetric_reduced_model import (
    Params,
    energy_free_vertical,
    grad_free_vertical,
    hessian_free_vertical,
)


def previous_notation_energy(eps: float, u: float, v: float, theta: float, p: Params) -> tuple[float, dict[str, float]]:
    h1 = p.upper_span
    h2 = p.lower_span
    lam = 2.0 * eps
    support_height = h1 + h2 - lam
    link = p.lH
    x0 = p.lx - link
    x = x0 + u
    y = h2 * (1.0 - eps) + v
    half_theta = 0.5 * theta
    c = math.cos(half_theta)
    s = math.sin(half_theta)

    X1 = x + link * c
    Y1 = support_height - y - link * s
    X2 = x + link * c
    Y2 = y - link * s

    total = 0.5 * p.kt * theta * theta
    values: dict[str, float] = {
        "lambda": lam,
        "x": x,
        "y": y,
        "Theta": theta,
        "X1": X1,
        "Y1": Y1,
        "X2": X2,
        "Y2": Y2,
    }
    for index, (X, Y, height) in enumerate(((X1, Y1, h1), (X2, Y2, h2)), start=1):
        r = math.hypot(X, Y)
        r0 = math.hypot(p.lx, height)
        beta = math.atan2(Y, X)
        beta0 = math.atan2(height, p.lx)
        a = half_theta + beta - beta0
        ksi = p.ks / height if p.axial_length_scaling else p.ks
        total += 0.5 * ksi * (r - r0) ** 2 + 0.5 * p.ka * a * a
        values.update({f"r{index}": r, f"beta{index}": beta, f"a{index}": a})
    return total, values


def previous_notation_derivatives(
    eps: float,
    u: float,
    v: float,
    theta: float,
    p: Params,
) -> tuple[np.ndarray, np.ndarray]:
    h1 = p.upper_span
    h2 = p.lower_span
    support_height = h1 + h2 - 2.0 * eps
    link = p.lH
    x = p.lx - link + u
    y = h2 * (1.0 - eps) + v
    c = math.cos(0.5 * theta)
    s = math.sin(0.5 * theta)
    grad = np.zeros(3)
    hess = np.zeros((3, 3))

    for index, (height, chi) in enumerate(((h1, -1.0), (h2, +1.0)), start=1):
        X = x + link * c
        Y = support_height - y - link * s if index == 1 else y - link * s
        r = math.hypot(X, Y)
        r0 = math.hypot(p.lx, height)
        beta = math.atan2(Y, X)
        beta0 = math.atan2(height, p.lx)
        angle = 0.5 * theta + beta - beta0

        X1 = np.array([1.0, 0.0, -0.5 * link * s])
        Y1 = np.array([0.0, chi, -0.5 * link * c])
        X2 = np.zeros((3, 3))
        Y2 = np.zeros((3, 3))
        X2[2, 2] = -0.25 * link * c
        Y2[2, 2] = +0.25 * link * s

        r1 = (X * X1 + Y * Y1) / r
        r2 = np.empty((3, 3))
        beta1 = (X * Y1 - Y * X1) / (r * r)
        beta2 = np.empty((3, 3))
        for a in range(3):
            for b in range(3):
                r2[a, b] = (
                    X1[a] * X1[b]
                    + Y1[a] * Y1[b]
                    + X * X2[a, b]
                    + Y * Y2[a, b]
                    - r1[a] * r1[b]
                ) / r
                beta2[a, b] = (
                    X1[b] * Y1[a]
                    + X * Y2[a, b]
                    - Y1[b] * X1[a]
                    - Y * X2[a, b]
                ) / (r * r) - 2.0 * beta1[a] * r1[b] / r

        angle1 = beta1.copy()
        angle1[2] += 0.5
        angle2 = beta2
        ksi = p.ks / height if p.axial_length_scaling else p.ks
        extension = r - r0
        grad += ksi * extension * r1 + p.ka * angle * angle1
        hess += ksi * (np.outer(r1, r1) + extension * r2)
        hess += p.ka * (np.outer(angle1, angle1) + angle * angle2)

    grad[2] += p.kt * theta
    hess[2, 2] += p.kt
    return grad, 0.5 * (hess + hess.T)


def main() -> None:
    output = Path(__file__).with_name("tables") / "previous_notation_mapping_audit.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    states = [
        (0.05, -1.0, 0.000, 0.000, 0.000),
        (0.05, -1.0, 0.040, 0.085, 0.004),
        (0.05, -1.0, 0.070, 0.225, -0.006, 0.30),
        (0.05, +1.0, 0.080, -0.210, 0.003, 0.00),
        (0.10, -1.0, 0.046, 0.095, 0.006, 0.02),
        (0.10, -1.0, 0.075, 0.230, -0.008, 0.32),
        (0.10, +1.0, 0.080, -0.190, 0.004, 0.00),
    ]
    rows: list[dict[str, float | str]] = []
    for state in states:
        rho, mirror_sign, eps, u, v, *theta_values = state
        theta = theta_values[0] if theta_values else 0.0
        p = Params(lx=-mirror_sign * math.tan(math.radians(5.0)), kink_y_ratio=rho)
        code_energy = energy_free_vertical(eps, u, v, theta, p)
        notation_energy, values = previous_notation_energy(eps, u, v, theta, p)
        notation_grad, notation_hess = previous_notation_derivatives(eps, u, v, theta, p)
        code_grad = grad_free_vertical(eps, u, v, theta, p, mode="free")
        code_hess = hessian_free_vertical(eps, u, v, theta, p, mode="free")
        rows.append(
            {
                "rho": rho,
                "sigma_p": mirror_sign,
                "epsilon": eps,
                "u_code": u,
                "v_code": v,
                "theta_code": theta,
                "x_previous": values["x"],
                "y_previous": values["y"],
                "Theta_previous": values["Theta"],
                "energy_code": code_energy,
                "energy_previous_notation": notation_energy,
                "absolute_difference": abs(code_energy - notation_energy),
                "max_gradient_difference": float(np.max(np.abs(code_grad - notation_grad))),
                "max_hessian_difference": float(np.max(np.abs(code_hess - notation_hess))),
                "X1_minus_X2": values["X1"] - values["X2"],
            }
        )
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    maximum = max(float(row["absolute_difference"]) for row in rows)
    maximum_gradient = max(float(row["max_gradient_difference"]) for row in rows)
    maximum_hessian = max(float(row["max_hessian_difference"]) for row in rows)
    print(output)
    print(
        f"states={len(rows)} max_energy_difference={maximum:.16e} "
        f"max_gradient_difference={maximum_gradient:.16e} "
        f"max_hessian_difference={maximum_hessian:.16e}"
    )
    if maximum > 1.0e-13:
        raise SystemExit("previous-notation energy mapping failed")
    if maximum_gradient > 1.0e-8 or maximum_hessian > 1.0e-5:
        raise SystemExit("previous-notation derivative mapping failed")


if __name__ == "__main__":
    main()
