# -*- coding: utf-8 -*-
"""Extract asymmetric pretilted one-slit Abaqus observables.

Run with:
    abaqus python extract_pretilt_step45_odb.py job.odb out.csv
"""
from __future__ import print_function

import csv
import math
import os
import sys

from odbAccess import openOdb


L0 = 100.0
HALF_HEIGHT = 50.0
W = 12.5
SLIT_DEPTH = 0.60 * W


def find_set(odb, key):
    key_u = key.upper()
    sets = odb.rootAssembly.nodeSets
    if key_u in sets:
        return sets[key_u]
    matches = [name for name in sets.keys() if key_u in name.upper()]
    if not matches:
        raise RuntimeError("Cannot find node set containing %s. Available: %s" % (key, ", ".join(sorted(sets.keys())[:60])))
    matches.sort(key=len)
    return sets[matches[0]]


def iter_nodes(region):
    for group in region.nodes:
        for node in group:
            yield node


def node_records(region):
    out = []
    for node in iter_nodes(region):
        out.append((int(node.label), float(node.coordinates[0]), float(node.coordinates[1])))
    return out


def mean_initial(records):
    if not records:
        return (float("nan"), float("nan"))
    return (sum(r[1] for r in records) / len(records), sum(r[2] for r in records) / len(records))


def field_map(frame, region, field_name, comp):
    vals = frame.fieldOutputs[field_name].getSubset(region=region).values
    return dict((int(v.nodeLabel), float(v.data[comp])) for v in vals)


def current_mean(frame, region, records, field_name):
    ux = field_map(frame, region, field_name, 0)
    uy = field_map(frame, region, field_name, 1)
    xs, ys = [], []
    for lab, x0, y0 in records:
        xs.append(x0 + ux.get(lab, 0.0))
        ys.append(y0 + uy.get(lab, 0.0))
    if not xs:
        return (float("nan"), float("nan"))
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def current_node(frame, region, rec, field_name):
    ux = field_map(frame, region, field_name, 0)
    uy = field_map(frame, region, field_name, 1)
    lab, x0, y0 = rec
    return (x0 + ux.get(lab, 0.0), y0 + uy.get(lab, 0.0))


def mean_rf(frame, region):
    vals = frame.fieldOutputs["RF"].getSubset(region=region).values
    rf1 = 0.0
    rf2 = 0.0
    count = 0
    for v in vals:
        rf1 += float(v.data[0])
        rf2 += float(v.data[1])
        count += 1
    return rf1, rf2, count


def mean_u(frame, region, records):
    ux = field_map(frame, region, "U", 0)
    uy = field_map(frame, region, "U", 1)
    if not records:
        return (float("nan"), float("nan"))
    return (
        sum(ux.get(lab, 0.0) for lab, _, _ in records) / len(records),
        sum(uy.get(lab, 0.0) for lab, _, _ in records) / len(records),
    )


def history_value(step, key, time_value):
    best = None
    best_dt = None
    for hr in step.historyRegions.values():
        if key not in hr.historyOutputs:
            continue
        for t, val in hr.historyOutputs[key].data:
            dt = abs(float(t) - time_value)
            if best_dt is None or dt < best_dt:
                best_dt = dt
                best = float(val)
    return float("nan") if best is None else best


def nearest_record(records, x_target, y_target):
    return min(records, key=lambda r: (r[1] - x_target) ** 2 + (r[2] - y_target) ** 2)


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: abaqus python extract_pretilt_step45_odb.py job.odb out.csv")
    odb_path = sys.argv[-2]
    out_path = sys.argv[-1]
    odb = openOdb(odb_path, readOnly=True)
    step_name = "STEP_CYCLIC_COMPRESSION" if "STEP_CYCLIC_COMPRESSION" in odb.steps else list(odb.steps.keys())[-1]
    step = odb.steps[step_name]

    top = find_set(odb, "SET_TOP")
    bottom = find_set(odb, "SET_BOTTOM")
    upper = find_set(odb, "SLIT_1_UPPER_LIP")
    lower = find_set(odb, "SLIT_1_LOWER_LIP")
    tip = find_set(odb, "SLIT_1_TIP_WALL")
    mouth = find_set(odb, "SLIT_1_MOUTH_EDGE")
    mid = find_set(odb, "SET_MIDPOINT_MARKER")

    rec_top = node_records(top)
    rec_bottom = node_records(bottom)
    rec_upper = node_records(upper)
    rec_lower = node_records(lower)
    rec_tip = node_records(tip)
    rec_mouth = node_records(mouth)
    rec_mid = node_records(mid)

    # The slit gap is intentionally tiny (0.05 mm), so broad Abaqus node-set
    # tolerances may catch nodes from both lips in both sets.  For the shifted
    # slit, infer its initial ordinate from the midpoint-marker set and split
    # the lip records about that ordinate instead of assuming y=0.
    slit_y0 = sum(r[2] for r in rec_mid) / len(rec_mid)
    rec_upper = [r for r in rec_upper if r[2] > slit_y0]
    rec_lower = [r for r in rec_lower if r[2] < slit_y0]
    if not rec_upper or not rec_lower:
        raise RuntimeError("Failed to split upper/lower lip records by initial y sign.")

    upper_tip0 = max(rec_upper, key=lambda r: r[1])
    lower_tip0 = max(rec_lower, key=lambda r: r[1])
    tip_right0 = max(rec_tip, key=lambda r: r[1])
    mouth_mid0 = nearest_record(rec_mouth, sum(r[1] for r in rec_mouth) / len(rec_mouth), slit_y0)

    upper_tip0_xy = (upper_tip0[1], upper_tip0[2])
    lower_tip0_xy = (lower_tip0[1], lower_tip0[2])
    initial_tip_gap_y = upper_tip0_xy[1] - lower_tip0_xy[1]
    initial_tip_gap_x = upper_tip0_xy[0] - lower_tip0_xy[0]
    tip_right0_xy = (tip_right0[1], tip_right0[2])
    mouth_mid0_xy = (mouth_mid0[1], mouth_mid0[2])

    rows = []
    for i, fr in enumerate(step.frames):
        t = float(fr.frameValue)
        top_u1, top_u2 = mean_u(fr, top, rec_top)
        mid_u1, mid_u2 = mean_u(fr, mid, rec_mid)
        bottom_u1, bottom_u2 = mean_u(fr, bottom, rec_bottom)
        rf1, rf2, top_count = mean_rf(fr, top)

        upper_tip = current_node(fr, upper, upper_tip0, "U")
        lower_tip = current_node(fr, lower, lower_tip0, "U")
        tip_right = current_node(fr, tip, tip_right0, "U")
        mouth_mid = current_node(fr, mouth, mouth_mid0, "U")
        upper_mean = current_mean(fr, upper, rec_upper, "U")
        lower_mean = current_mean(fr, lower, rec_lower, "U")
        tip_mean = current_mean(fr, tip, rec_tip, "U")
        mouth_mean = current_mean(fr, mouth, rec_mouth, "U")

        gap_y = upper_tip[1] - lower_tip[1]
        gap_x = upper_tip[0] - lower_tip[0]
        opening_y = gap_y - initial_tip_gap_y
        opening_x = gap_x - initial_tip_gap_x
        lip_angle = math.atan2(gap_y, max(abs(gap_x), 1.0e-12))

        eps = -top_u2 / L0
        rows.append(
            {
                "frame": i,
                "time": t,
                "epsilon": eps,
                "slit_y0": slit_y0,
                "phase": "loading" if t <= 0.5 * step.timePeriod + 1.0e-9 else "unloading",
                "top_U1_mean": top_u1,
                "top_U2_mean": top_u2,
                "top_RF1_sum": rf1,
                "top_RF2_sum": rf2,
                "reaction_compressive": -rf2,
                "mid_U1_mean": mid_u1,
                "mid_U2_mean": mid_u2,
                "bottom_U1_mean": bottom_u1,
                "bottom_U2_mean": bottom_u2,
                "upper_tip_x": upper_tip[0],
                "upper_tip_y": upper_tip[1],
                "lower_tip_x": lower_tip[0],
                "lower_tip_y": lower_tip[1],
                "tip_gap_y": gap_y,
                "tip_gap_y_initial": initial_tip_gap_y,
                "tip_opening_y": opening_y,
                "tip_opening_y_norm_depth": opening_y / SLIT_DEPTH,
                "tip_gap_x": gap_x,
                "tip_gap_x_initial": initial_tip_gap_x,
                "tip_opening_x": opening_x,
                "tip_lip_angle_proxy": lip_angle,
                "tip_right_x": tip_right[0],
                "tip_right_y": tip_right[1],
                "tip_right_x_norm_halfheight": tip_right[0] / HALF_HEIGHT,
                "mouth_mid_x": mouth_mid[0],
                "mouth_mid_y": mouth_mid[1],
                "tip_to_mouth_dx": tip_right[0] - mouth_mid[0],
                "tip_to_mouth_dy": tip_right[1] - mouth_mid[1],
                "upper_lip_mean_x": upper_mean[0],
                "upper_lip_mean_y": upper_mean[1],
                "lower_lip_mean_x": lower_mean[0],
                "lower_lip_mean_y": lower_mean[1],
                "tip_wall_mean_x": tip_mean[0],
                "tip_wall_mean_y": tip_mean[1],
                "mouth_mean_x": mouth_mean[0],
                "mouth_mean_y": mouth_mean[1],
                "ALLIE": history_value(step, "ALLIE", t),
                "ALLKE": history_value(step, "ALLKE", t),
                "ALLWK": history_value(step, "ALLWK", t),
                "ETOTAL": history_value(step, "ETOTAL", t),
            }
        )
    for r in rows:
        allie = abs(r["ALLIE"])
        r["KE_IE_ratio"] = abs(r["ALLKE"]) / allie if allie > 1.0e-14 else float("nan")

    with open(out_path, "wb") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    odb.close()
    print("wrote", os.path.abspath(out_path), "frames", len(rows), "step", step_name)


if __name__ == "__main__":
    main()
