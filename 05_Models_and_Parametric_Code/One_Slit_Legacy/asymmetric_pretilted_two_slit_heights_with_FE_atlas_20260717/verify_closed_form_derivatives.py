from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

import asymmetric_reduced_model as model


ROOT = Path(__file__).resolve().parent
TAB = ROOT / "tables"


def half_closed_form(eps: float, u: float, v: float, theta: float, span: float, sigma: float, p: model.Params):
    eta = 0.5 * theta
    c, s = math.cos(eta), math.sin(eta)
    X = p.lx + u + p.lH * (c - 1.0)
    Z = span * (1.0 - eps) + sigma * v - p.lH * s

    dX = np.array([1.0, 0.0, -0.5 * p.lH * s])
    dZ = np.array([0.0, sigma, -0.5 * p.lH * c])
    ddX = np.zeros((3, 3))
    ddZ = np.zeros((3, 3))
    ddX[2, 2] = -0.25 * p.lH * c
    ddZ[2, 2] = 0.25 * p.lH * s

    dc = np.array([0.0, 0.0, -0.5 * s])
    ds = np.array([0.0, 0.0, 0.5 * c])
    ddc = np.zeros((3, 3))
    dds = np.zeros((3, 3))
    ddc[2, 2] = -0.25 * c
    dds[2, 2] = -0.25 * s

    R = math.hypot(X, Z)
    dR = (X * dX + Z * dZ) / R
    ddR = (
        np.outer(dX, dX)
        + np.outer(dZ, dZ)
        + X * ddX
        + Z * ddZ
        - np.outer(dR, dR)
    ) / R

    N = c * X - s * Z
    dN = dc * X + c * dX - ds * Z - s * dZ
    ddN = (
        ddc * X
        + np.outer(dc, dX)
        + np.outer(dX, dc)
        + c * ddX
        - dds * Z
        - np.outer(ds, dZ)
        - np.outer(dZ, ds)
        - s * ddZ
    )
    C = N / R
    dC = dN / R - N * dR / R**2
    ddC = (
        ddN / R
        - (np.outer(dN, dR) + np.outer(dR, dN) + N * ddR) / R**2
        + 2.0 * N * np.outer(dR, dR) / R**3
    )
    sin_alpha = math.sqrt(max(1.0 - C**2, 1.0e-16))
    alpha = math.acos(max(-1.0, min(1.0, C)))
    d_alpha = -dC / sin_alpha
    dd_alpha = -ddC / sin_alpha - C * np.outer(dC, dC) / sin_alpha**3

    R0 = math.hypot(p.lx, span)
    beta0 = math.atan2(span, p.lx)
    dR0 = R - R0
    da0 = alpha - beta0
    A = p.ks / span
    gradient = 2.0 * A * dR0 * dR + 2.0 * p.ka * da0 * d_alpha
    hessian = (
        2.0 * A * (np.outer(dR, dR) + dR0 * ddR)
        + 2.0 * p.ka * (np.outer(d_alpha, d_alpha) + da0 * dd_alpha)
    )
    return gradient, hessian


def total_closed_form(eps: float, u: float, v: float, theta: float, p: model.Params):
    gl, hl = half_closed_form(eps, u, v, theta, p.lower_span, 1.0, p)
    gu, hu = half_closed_form(eps, u, v, theta, p.upper_span, -1.0, p)
    gradient = 0.5 * (gl + gu)
    gradient[2] += p.kt * theta
    hessian = 0.5 * (hl + hu)
    hessian[2, 2] += p.kt
    return gradient, hessian


def main():
    tan5 = math.tan(math.radians(5.0))
    samples = [
        ("open_y05_closed", 0.035, 0.075, 0.002, 0.0, model.Params(lx=tan5, kink_y_ratio=0.05)),
        ("open_y05_open", 0.065, 0.225, 0.010, 0.18, model.Params(lx=tan5, kink_y_ratio=0.05)),
        ("reverse_y05", 0.060, -0.150, 0.004, 0.05, model.Params(lx=-tan5, kink_y_ratio=0.05)),
        ("open_y10_closed", 0.042, 0.090, 0.006, 0.0, model.Params(lx=tan5, kink_y_ratio=0.10)),
        ("open_y10_open", 0.070, 0.245, 0.018, 0.20, model.Params(lx=tan5, kink_y_ratio=0.10)),
        ("reverse_y10", 0.075, -0.190, 0.010, 0.08, model.Params(lx=-tan5, kink_y_ratio=0.10)),
    ]
    rows = []
    for name, eps, u, v, theta, params in samples:
        ga, ha = total_closed_form(eps, u, v, theta, params)
        gn = model.grad_free_vertical(eps, u, v, theta, params, mode="free")
        hn = model.hessian_free_vertical(eps, u, v, theta, params, mode="free")
        rows.append(
            {
                "sample": name,
                "max_abs_gradient_difference": float(np.max(np.abs(ga - gn))),
                "max_abs_hessian_difference": float(np.max(np.abs(ha - hn))),
                "gradient_norm": float(np.linalg.norm(ga)),
                "hessian_norm": float(np.linalg.norm(ha)),
            }
        )
    result = pd.DataFrame(rows)
    result.to_csv(TAB / "closed_form_derivative_audit.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
