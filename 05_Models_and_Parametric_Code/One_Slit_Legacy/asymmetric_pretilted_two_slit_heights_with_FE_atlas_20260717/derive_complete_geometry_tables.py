from __future__ import annotations

import math
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
TAB = ROOT / "tables"
L = 100.0
H = 0.5 * L
W = 12.5
PHI = math.radians(5.0)
GAP = 0.05
DEPTH = 0.60 * W
RADIUS = 1.25
LH = 0.1894283011561008


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(a, s):
    return (a[0] * s, a[1] * s)


def unit(a):
    length = math.hypot(*a)
    return (a[0] / length, a[1] / length)


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def intersection(p, d, q, e):
    lam = cross(sub(q, p), e) / cross(d, e)
    return add(p, mul(d, lam))


def at_y(p, d, y):
    return add(p, mul(d, (y - p[1]) / d[1]))


def segment_x_at_y(p, q, y):
    lam = (y - p[1]) / (q[1] - p[1])
    return p[0] + lam * (q[0] - p[0])


def case_geometry(rho: float, sign: float, label: str):
    yk = rho * L
    cb = (0.0, -H)
    cm = (sign * H * math.tan(PHI), yk)
    ct = (0.0, H)
    dl = sub(cm, cb)
    du = sub(ct, cm)
    tl = unit(dl)
    tu = unit(du)
    nl = (-tl[1], tl[0])
    nu = (-tu[1], tu[0])
    h = 0.5 * W

    lb0, lb1 = add(cb, mul(nl, h)), add(cm, mul(nl, h))
    lu0, lu1 = add(cm, mul(nu, h)), add(ct, mul(nu, h))
    rb0, rb1 = add(cb, mul(nl, -h)), add(cm, mul(nl, -h))
    ru0, ru1 = add(cm, mul(nu, -h)), add(ct, mul(nu, -h))
    ml = intersection(lb0, tl, lu0, tu)
    mr = intersection(rb0, tl, ru0, tu)
    bl, br = at_y(lb0, tl, -H), at_y(rb0, tl, -H)
    tlp, tr = at_y(lu1, tu, H), at_y(ru1, tu, H)

    delta = 0.5 * GAP
    mt = (segment_x_at_y(ml, tlp, yk + delta), yk + delta)
    mb = (segment_x_at_y(bl, ml, yk - delta), yk - delta)
    mouth_center = (0.5 * (mt[0] + mb[0]), yk)
    oc = (mouth_center[0] + DEPTH - RADIUS, yk)
    dx_circle = math.sqrt(RADIUS**2 - delta**2)
    pt = (oc[0] - dx_circle, yk + delta)
    pb = (oc[0] - dx_circle, yk - delta)
    cap = (oc[0] + RADIUS, yk)

    points = {
        "C_b": cb,
        "C_m": cm,
        "C_t": ct,
        "L_b0": lb0,
        "L_b1": lb1,
        "L_u0": lu0,
        "L_u1": lu1,
        "R_b0": rb0,
        "R_b1": rb1,
        "R_u0": ru0,
        "R_u1": ru1,
        "M_L": ml,
        "M_R": mr,
        "B_L": bl,
        "B_R": br,
        "T_L": tlp,
        "T_R": tr,
        "Mouth_top": mt,
        "Mouth_bottom": mb,
        "Mouth_center": mouth_center,
        "Hole_center": oc,
        "P_top": pt,
        "P_bottom": pb,
        "Cap_mid": cap,
    }
    point_rows = [
        {
            "case": label,
            "kink_y_ratio": rho,
            "geometry_sign": sign,
            "point": name,
            "x_mm": value[0],
            "y_mm": value[1],
        }
        for name, value in points.items()
    ]

    reduced_lx = -sign * math.tan(PHI)
    segment_rows = []
    for name, vector, tangent, normal, span in (
        ("lower", dl, tl, nl, 1.0 + 2.0 * rho),
        ("upper", du, tu, nu, 1.0 - 2.0 * rho),
    ):
        segment_rows.append(
            {
                "case": label,
                "kink_y_ratio": rho,
                "geometry_sign": sign,
                "segment": name,
                "dx_mm": vector[0],
                "dy_mm": vector[1],
                "length_mm": math.hypot(*vector),
                "tangent_x": tangent[0],
                "tangent_y": tangent[1],
                "left_normal_x": normal[0],
                "left_normal_y": normal[1],
                "unsigned_tilt_from_vertical_deg": math.degrees(math.atan2(abs(vector[0]), vector[1])),
                "normalized_span_s": span,
                "reduced_lx": reduced_lx,
                "reduced_reference_length": math.hypot(reduced_lx, span),
                "reduced_beta0_deg": math.degrees(math.atan2(span, reduced_lx)),
                "material_fraction_from_bottom": 0.5 + rho,
                "effective_lH_normalized": LH,
                "effective_lH_mm": H * LH,
            }
        )
    return point_rows, segment_rows


def main():
    TAB.mkdir(exist_ok=True)
    point_rows = []
    segment_rows = []
    for rho, height in ((0.05, "yplus05"), (0.10, "yplus10")):
        for sign, direction in ((-1.0, "opening_favored"), (1.0, "reverse_control")):
            points, segments = case_geometry(rho, sign, f"{direction}_{height}")
            point_rows.extend(points)
            segment_rows.extend(segments)
    pd.DataFrame(point_rows).to_csv(TAB / "complete_geometry_points_all_cases.csv", index=False)
    pd.DataFrame(segment_rows).to_csv(TAB / "complete_segment_angle_variables_all_cases.csv", index=False)
    print("points", len(point_rows), "segments", len(segment_rows))


if __name__ == "__main__":
    main()
