#!/usr/bin/env python3
"""Build the theta1/theta2 coarse map and objective Abaqus verification.

The colored map cells are analytical active-set predictions.  Only the six
overlaid markers and the four detailed paths come from Abaqus ODB extraction.
The FE opening observable is the corotating current-normal aperture of 15
paired straight-lip nodes, not a global-y gap.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

import asymmetric_reduced_model as theta3
from theta12_model import (
    Params,
    closed_theta12_path,
    crossing_location,
    fd_gradient,
    fd_hessian,
    reachable_theta12_path,
    theta12_energy,
    theta12_root_inventory,
)


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
FE_DIR = ROOT / "fe_evidence"
TABLES.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

EPS_FE = 0.08
EPS_EXTRAP = 0.40
HALF_HEIGHT_MM = 50.0
TOTAL_HEIGHT_MM = 100.0
X_VALUES_MM = np.arange(-10.0, 10.0001, 2.5)
Y_VALUES_MM = np.array([-20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0, 24.5])

# Close to the reference blue/amber system, but deliberately shifted toward
# teal, warm gray, straw, plum, and dark amber.
COLORS = {
    "early": "#2F6F8F",
    "late": "#DDAA4B",
    "closed": "#EEE9E1",
    "neutral": "#F7F1DF",
    "singular": "#D7CCD5",
    "boundary": "#181818",
    "theta3": "#0B6E75",
    "theta12": "#7A4E87",
    "fe": "#C47A18",
    "fe_open": "#286A9B",
    "fe_partial": "#D98D3D",
    "fe_closed": "#A94B4B",
    "screened": "#BDB9B2",
}

SWITCH_CMAP = LinearSegmentedColormap.from_list(
    "theta12_switch",
    ["#132A4F", "#28547A", "#4A7C98", "#80A8A1", "#C6C79B", "#DDAA4B"],
)
SWITCH_CMAP.set_bad(COLORS["closed"])


@dataclass(frozen=True)
class Case:
    name: str
    physical_x_mm: float
    physical_y_mm: float
    eps_max: float = EPS_EXTRAP

    @property
    def params(self) -> Params:
        return Params(
            lx=-self.physical_x_mm / HALF_HEIGHT_MM,
            kink_y_ratio=self.physical_y_mm / TOTAL_HEIGHT_MM,
        )


FE_CASES = [
    {
        "id": "F1",
        "name": "yplus05_kink_left",
        "x": -4.374433,
        "y": 5.0,
        "outcome": "tip reopens",
        "marker": "*",
        "color": COLORS["fe_open"],
        "file": "yplus05_kink_left_objective_gap_timeseries.csv",
    },
    {
        "id": "F2",
        "name": "yplus10_kink_left",
        "x": -4.374433,
        "y": 10.0,
        "outcome": "tip reopens",
        "marker": "*",
        "color": COLORS["fe_open"],
        "file": "yplus10_kink_left_objective_gap_timeseries.csv",
    },
    {
        "id": "F3",
        "name": "yplus2250_kink_left",
        "x": -4.374433,
        "y": 22.5,
        "outcome": "mouth flare; tip closed",
        "marker": "^",
        "color": COLORS["fe_partial"],
        "file": None,
    },
    {
        "id": "F4",
        "name": "yplus2450_kink_left",
        "x": -4.374433,
        "y": 24.5,
        "outcome": "all paired lips closed",
        "marker": "X",
        "color": COLORS["fe_closed"],
        "file": None,
    },
    {
        "id": "F5",
        "name": "yplus05_kink_right",
        "x": 4.374433,
        "y": 5.0,
        "outcome": "tip closed",
        "marker": "X",
        "color": COLORS["fe_closed"],
        "file": "yplus05_kink_right_objective_gap_timeseries.csv",
    },
    {
        "id": "F6",
        "name": "yplus10_kink_right",
        "x": 4.374433,
        "y": 10.0,
        "outcome": "tip closed",
        "marker": "X",
        "color": COLORS["fe_closed"],
        "file": "yplus10_kink_right_objective_gap_timeseries.csv",
    },
]


def configure_plotting() -> None:
    plt.rcParams.update(
        {
            "font.family": "Arial",
            "font.size": 10.5,
            "axes.titlesize": 15,
            "axes.labelsize": 13,
            "axes.titleweight": "bold",
            "axes.labelweight": "bold",
            "xtick.labelsize": 11,
            "ytick.labelsize": 11,
            "legend.fontsize": 9,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.linewidth": 1.0,
        }
    )


def centers_to_edges(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    mids = 0.5 * (values[:-1] + values[1:])
    return np.r_[values[0] - (mids[0] - values[0]), mids, values[-1] + (values[-1] - mids[-1])]


def release_event(closed: pd.DataFrame) -> float:
    """Return the first loss of closed-contact admissibility.

    The relaxed state has an analytically zero reaction.  If the first finite
    loading increment is already negative, the correct limiting event is
    epsilon=0, which the older crossing helper intentionally skipped.
    """
    if "opening_drive" not in closed.columns:
        return math.nan
    event = crossing_location(closed, "opening_drive")
    if math.isfinite(event):
        return event
    good = closed.loc[closed["ok"].fillna(False)].sort_values("eps").reset_index(drop=True)
    if len(good) < 2:
        return math.nan
    values = good["opening_drive"].to_numpy(float)
    negative = np.flatnonzero(values < -1.0e-8)
    if len(negative) and abs(values[0]) <= 1.0e-8 and np.max(values[: negative[0] + 1]) <= 1.0e-8:
        return 0.0
    return math.nan


def solve_switch(case: Case, n: int = 401) -> tuple[pd.DataFrame, float, float]:
    closed = closed_theta12_path(case, n=n)
    switch = release_event(closed)
    valid = closed.loc[closed["ok"].fillna(False)]
    last_ok = float(valid["eps"].max()) if not valid.empty else math.nan
    return closed, switch, last_ok


def classify_switch(x_mm: float, switch: float, last_ok: float) -> tuple[int, str]:
    if abs(x_mm) < 1.0e-12:
        return 3, "centered reference; branch selection unclassified"
    if math.isfinite(switch) and switch <= EPS_FE + 1.0e-10:
        return 1, "contact release within FE loading window"
    if math.isfinite(switch) and switch <= EPS_EXTRAP + 1.0e-10:
        return 2, "contact release only in analytical extrapolation"
    if not math.isfinite(last_ok) or last_ok < EPS_EXTRAP - 1.5e-3:
        return 4, "single-mouth constraint chart becomes singular before 40%"
    return 0, "no analytical contact release found"


def build_map(reuse: bool = False) -> pd.DataFrame:
    output = TABLES / "theta12_coarse_kink_xy_switch_map.csv"
    if reuse and output.exists():
        return pd.read_csv(output)
    rows: list[dict] = []
    for y_mm in Y_VALUES_MM:
        for x_mm in X_VALUES_MM:
            case = Case(f"x{x_mm:+06.2f}_y{y_mm:+06.2f}", x_mm, y_mm)
            _, switch, last_ok = solve_switch(case)
            code, label = classify_switch(x_mm, switch, last_ok)
            rows.append(
                {
                    "physical_kink_x_mm": x_mm,
                    "physical_kink_y_mm": y_mm,
                    "reduced_lx": -x_mm / HALF_HEIGHT_MM,
                    "kink_y_ratio": y_mm / TOTAL_HEIGHT_MM,
                    "upper_span_mm": HALF_HEIGHT_MM - y_mm,
                    "lower_span_mm": HALF_HEIGHT_MM + y_mm,
                    "theta12_contact_release_epsilon": switch,
                    "closed_continuation_last_ok_epsilon": last_ok,
                    "class_code": code,
                    "horizon_class": label,
                    "FE_validated_horizon": EPS_FE,
                    "analytical_extrapolation_horizon": EPS_EXTRAP,
                }
            )
    frame = pd.DataFrame(rows)
    frame.to_csv(output, index=False)
    return frame


def draw_fe_anchors(ax: plt.Axes, labels: bool = True) -> None:
    for meta in FE_CASES:
        ax.scatter(
            meta["x"],
            meta["y"],
            marker=meta["marker"],
            s=130,
            color=meta["color"],
            edgecolor="white",
            linewidth=1.0,
            zorder=8,
        )
        if labels:
            dx = 0.42 if meta["x"] < 0 else 0.38
            dy = 0.8 if meta["id"] not in {"F3", "F4"} else -2.2
            ax.text(meta["x"] + dx, meta["y"] + dy, meta["id"], fontsize=9.5, weight="bold")


def plot_map(frame: pd.DataFrame) -> None:
    configure_plotting()
    codes = frame.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="class_code").loc[Y_VALUES_MM, X_VALUES_MM]
    switch = frame.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="theta12_contact_release_epsilon").loc[Y_VALUES_MM, X_VALUES_MM]
    x_edges = centers_to_edges(X_VALUES_MM)
    y_edges = centers_to_edges(Y_VALUES_MM)
    X, Y = np.meshgrid(X_VALUES_MM, Y_VALUES_MM)

    fig, axes = plt.subplots(1, 2, figsize=(16.0, 7.2))
    fig.subplots_adjust(left=0.07, right=0.93, bottom=0.24, top=0.82, wspace=0.26)
    cmap_class = ListedColormap([COLORS["closed"], COLORS["early"], COLORS["late"], COLORS["neutral"], COLORS["singular"]])
    axes[0].pcolormesh(
        x_edges,
        y_edges,
        codes.to_numpy(float),
        cmap=cmap_class,
        norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5, 4.5], cmap_class.N),
        shading="flat",
    )
    early = (codes.to_numpy(int) == 1).astype(float)
    axes[0].contour(X, Y, early, levels=[0.5], colors=COLORS["boundary"], linewidths=1.8)
    axes[0].set_title(r"$\theta_1,\theta_2$ contact-release accessibility")
    axes[0].text(-7.0, -16.3, "release accessible\nwithin 8% strain", color="white", fontsize=14, weight="bold", ha="center")
    axes[0].text(6.0, -16.3, "no release found\nthrough 40% strain", color="#2B2B2B", fontsize=14, weight="bold", ha="center")
    axes[0].text(0.28, 22.5, r"$x_k=0$: unclassified", fontsize=10.5, weight="bold", rotation=90, va="top")

    values = switch.to_numpy(float).copy()
    values[codes.to_numpy(int) == 3] = np.nan
    mesh = axes[1].pcolormesh(
        x_edges,
        y_edges,
        np.ma.masked_invalid(values),
        cmap=SWITCH_CMAP,
        vmin=0.0,
        vmax=0.12,
        shading="flat",
    )
    axes[1].contour(X, Y, early, levels=[0.5], colors=COLORS["boundary"], linewidths=1.8)
    finite = np.isfinite(values)
    if np.any(finite):
        cs = axes[1].contour(X, Y, np.ma.masked_invalid(values), levels=[0.02, 0.04, 0.06, 0.08], colors="#202020", linewidths=1.1)
        axes[1].clabel(cs, inline=True, fontsize=8, fmt="%.02f")
    cb = fig.colorbar(mesh, ax=axes[1], shrink=0.84, pad=0.025)
    cb.set_label(r"analytical release strain $\varepsilon_{\mathrm{sw}}$", weight="bold")
    axes[1].set_title(r"$\theta_1,\theta_2$ analytical release strain $\varepsilon_{\mathrm{sw}}$")
    axes[1].text(5.3, -16.3, "no release found\nthrough 40% strain", fontsize=13, weight="bold", ha="center")

    for index, ax in enumerate(axes):
        draw_fe_anchors(ax)
        ax.axhline(0.0, color="#777777", lw=0.6)
        ax.axvline(0.0, color="#777777", lw=0.8, ls="--")
        ax.set_xlim(x_edges[0], x_edges[-1])
        ax.set_ylim(y_edges[0], 25.0)
        ax.set_xlabel(r"physical kink coordinate $x_k$ (mm)")
        ax.set_ylabel(r"physical kink/slit coordinate $y_k$ (mm)")
        ax.set_xticks([-10, -5, 0, 5, 10])
        ax.set_yticks([-20, -10, 0, 10, 20, 24.5])
        ax.text(-0.12, 1.02, "ab"[index], transform=ax.transAxes, fontsize=22, weight="bold")

    legend = [
        plt.Rectangle((0, 0), 1, 1, color=COLORS["early"], label=r"release by $\varepsilon=0.08$"),
        plt.Rectangle((0, 0), 1, 1, color=COLORS["late"], label=r"release only for $0.08<\varepsilon\leq0.40$"),
        plt.Rectangle((0, 0), 1, 1, color=COLORS["closed"], ec="#999999", label=r"no release found to $\varepsilon=0.40$"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=COLORS["fe_open"], markeredgecolor="white", markersize=13, label="FE tip reopens"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor=COLORS["fe_partial"], markeredgecolor="white", markersize=10, label="FE mouth flare; tip closed"),
        Line2D([0], [0], marker="X", color="none", markerfacecolor=COLORS["fe_closed"], markeredgecolor="white", markersize=10, label="FE closed through 8%"),
    ]
    if (codes.to_numpy(int) == 4).any():
        legend.insert(3, plt.Rectangle((0, 0), 1, 1, color=COLORS["singular"], ec="#999999", label="single-mouth chart singular before 40%"))
    fig.legend(handles=legend, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.075))
    fig.suptitle(r"Independent-lip $\theta_1,\theta_2$ model: analytical position map with objective Abaqus anchors", fontsize=19, weight="bold", y=0.95)
    fig.text(0.5, 0.025, "Colored cells and contours are reduced-model results; only F1-F6 are Abaqus simulations.", ha="center", fontsize=10.5)
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"00_theta12_coarse_kink_xy_map_with_objective_Abaqus.{ext}", dpi=400, bbox_inches="tight")
    plt.close(fig)


def load_theta3_reference() -> pd.DataFrame:
    ref = pd.read_csv(TABLES / "theta3_reference_switch_map_to_40pct.csv")
    return ref.rename(columns={"analytical_switch_epsilon": "theta3_release_epsilon"})


def plot_model_difference(theta12_map: pd.DataFrame) -> pd.DataFrame:
    configure_plotting()
    theta3_map = load_theta3_reference()
    merged = theta12_map.merge(theta3_map[["physical_kink_x_mm", "physical_kink_y_mm", "theta3_release_epsilon"]], on=["physical_kink_x_mm", "physical_kink_y_mm"], how="left")
    merged["theta12_minus_theta3_release_epsilon"] = merged["theta12_contact_release_epsilon"] - merged["theta3_release_epsilon"]
    merged["same_release_class_by_8pct"] = (
        (merged["theta12_contact_release_epsilon"].fillna(np.inf) <= EPS_FE)
        == (merged["theta3_release_epsilon"].fillna(np.inf) <= EPS_FE)
    )
    merged.to_csv(TABLES / "theta12_vs_theta3_coarse_map_difference.csv", index=False)

    x_edges = centers_to_edges(X_VALUES_MM)
    y_edges = centers_to_edges(Y_VALUES_MM)
    pivots = [
        merged.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="theta3_release_epsilon").loc[Y_VALUES_MM, X_VALUES_MM],
        merged.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="theta12_contact_release_epsilon").loc[Y_VALUES_MM, X_VALUES_MM],
        merged.pivot(index="physical_kink_y_mm", columns="physical_kink_x_mm", values="theta12_minus_theta3_release_epsilon").loc[Y_VALUES_MM, X_VALUES_MM],
    ]
    fig, axes = plt.subplots(1, 3, figsize=(16.4, 5.4), constrained_layout=True)
    titles = [r"3-variable $(x,y,\Theta)$", r"independent $(\theta_1,\theta_2)+g=0$", r"event shift: $\varepsilon_{12}-\varepsilon_3$"]
    for i, (ax, data, title) in enumerate(zip(axes, pivots, titles)):
        vals = data.to_numpy(float)
        if i < 2:
            mesh = ax.pcolormesh(x_edges, y_edges, np.ma.masked_invalid(vals), cmap=SWITCH_CMAP, vmin=0.0, vmax=0.12, shading="flat")
        else:
            cmap_diff = LinearSegmentedColormap.from_list("difference", ["#2C6B78", "#F4F0E8", "#805080"])
            mesh = ax.pcolormesh(x_edges, y_edges, np.ma.masked_invalid(vals), cmap=cmap_diff, norm=TwoSlopeNorm(vmin=-0.03, vcenter=0.0, vmax=0.03), shading="flat")
        draw_fe_anchors(ax, labels=False)
        ax.axvline(0.0, color="#666666", ls="--", lw=0.8)
        ax.axhline(0.0, color="#777777", lw=0.6)
        ax.set_xlim(x_edges[0], x_edges[-1])
        ax.set_ylim(y_edges[0], 25.0)
        ax.set_xticks([-10, -5, 0, 5, 10])
        ax.set_yticks([-20, -10, 0, 10, 20, 24.5])
        ax.set_xlabel(r"physical kink $x_k$ (mm)")
        if i == 0:
            ax.set_ylabel(r"physical kink/slit $y_k$ (mm)")
        ax.set_title(title)
        ax.text(-0.13, 1.03, "abc"[i], transform=ax.transAxes, fontsize=20, weight="bold")
        cb = fig.colorbar(mesh, ax=ax, shrink=0.82, pad=0.02)
        cb.set_label(r"$\varepsilon_{\mathrm{sw}}$" if i < 2 else r"$\Delta\varepsilon_{\mathrm{sw}}$", weight="bold")
    fig.suptitle(r"Changing from $\Theta$ to independent $\theta_1,\theta_2$ alters the release timing, not the FE data", fontsize=17, weight="bold")
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"01_theta12_vs_theta3_position_map_difference.{ext}", dpi=400, bbox_inches="tight")
    plt.close(fig)
    return merged


def read_fe(meta: dict) -> pd.DataFrame | None:
    if meta["file"] is None:
        return None
    frame = pd.read_csv(FE_DIR / str(meta["file"]))
    for column in frame.columns:
        if column != "phase":
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    fraction = (float(meta["y"]) + 50.0) / 100.0
    frame["u_physical_FE"] = frame["mid_u1"] / HALF_HEIGHT_MM
    frame["v_FE"] = (frame["mid_u2"] + fraction * 100.0 * frame["epsilon"]) / HALF_HEIGHT_MM
    frame["opening_FE"] = frame["tip_normal_opening_over_depth"]
    return frame


def upcrossing(frame: pd.DataFrame | None, column: str, threshold: float) -> float:
    if frame is None:
        return math.nan
    loading = frame.loc[frame["phase"] == "loading"].sort_values("epsilon").reset_index(drop=True)
    values = loading[column].to_numpy(float)
    eps = loading["epsilon"].to_numpy(float)
    if not len(values) or not np.any(np.isfinite(values)):
        return math.nan
    start = int(np.nanargmin(values))
    for i in range(start, len(values) - 1):
        if values[i] < threshold <= values[i + 1]:
            if values[i + 1] == values[i]:
                return float(eps[i + 1])
            return float(eps[i] + (threshold - values[i]) * (eps[i + 1] - eps[i]) / (values[i + 1] - values[i]))
    return math.nan


def solve_detailed_case(meta: dict, reuse: bool = False) -> dict:
    stem = str(meta["name"])
    case = Case(stem, float(meta["x"]), float(meta["y"]), eps_max=0.10)
    files = {
        "theta12_closed": TABLES / f"{stem}_theta12_closed.csv",
        "theta12_path": TABLES / f"{stem}_theta12_reachable.csv",
        "theta12_roots": TABLES / f"{stem}_theta12_roots.csv",
        "theta3_path": TABLES / f"{stem}_theta3_reachable.csv",
        "theta3_roots": TABLES / f"{stem}_theta3_roots.csv",
    }
    if reuse and all(path.exists() for path in files.values()):
        closed12 = pd.read_csv(files["theta12_closed"])
        path12 = pd.read_csv(files["theta12_path"])
        roots12 = pd.read_csv(files["theta12_roots"])
        path3 = pd.read_csv(files["theta3_path"])
        roots3 = pd.read_csv(files["theta3_roots"])
        event12 = release_event(closed12)
        _, summary3 = theta3.closed_continuation_free_vertical(stem, case.params, eps_max=0.10, n=501)
    else:
        closed12 = closed_theta12_path(case, n=501)
        event12 = release_event(closed12)
        path12 = reachable_theta12_path(case, closed12, event12, n=501)
        roots12 = theta12_root_inventory(case, closed12, np.linspace(0.0, 0.10, 61))
        path3, summary3 = theta3.continuation_free_vertical(stem, case.params, eps_max=0.10, n=501)
        roots3 = theta3.root_inventory_free_vertical(stem, case.params, np.linspace(0.0, 0.10, 61))
        for key, value in zip(files, [closed12, path12, roots12, path3, roots3]):
            value.to_csv(files[key], index=False)
    return {
        "meta": meta,
        "case": case,
        "fe": read_fe(meta),
        "closed12": closed12,
        "path12": path12,
        "roots12": roots12,
        "event12": event12,
        "path3": path3,
        "roots3": roots3,
        "event3": float(summary3["switch_eps_closed_gtheta"]),
    }


def plot_detailed_height(results: list[dict], y_mm: float) -> None:
    configure_plotting()
    selected = [item for item in results if abs(float(item["meta"]["y"]) - y_mm) < 1.0e-9]
    selected.sort(key=lambda item: float(item["meta"]["x"]))
    fig, axes = plt.subplots(3, 2, figsize=(13.6, 10.0), sharex="col", constrained_layout=True)
    for col, result in enumerate(selected):
        meta = result["meta"]
        fe = result["fe"]
        roots3 = result["roots3"]
        roots12 = result["roots12"]
        path3 = result["path3"].loc[result["path3"]["ok"].fillna(False)].copy()
        path12 = result["path12"].loc[result["path12"]["ok"].fillna(False)].copy()
        path3["u_plot"] = -path3["u"]
        path12["u_plot"] = -path12["u_equiv"]
        roots3 = roots3.copy()
        roots12 = roots12.copy()
        roots3["u_plot"] = -roots3["u"]
        roots12["u_plot"] = -roots12["u_equiv"]
        variables = [
            ("theta", "Theta", "opening_FE", r"opening coordinate $\Theta$ / FE $a_{\rm tip}/D$"),
            ("u_plot", "u_plot", "u_physical_FE", r"physical horizontal increment $u_p/H$"),
            ("v", "v_equiv", "v_FE", r"vertical redistribution $v/H$"),
        ]
        for row, (var3, var12, varfe, ylabel) in enumerate(variables):
            ax = axes[row, col]
            screened3 = roots3.loc[~roots3["physical"].fillna(False)]
            physical3 = roots3.loc[roots3["physical"].fillna(False)]
            screened12 = roots12.loc[~roots12["physical"].fillna(False)]
            physical12 = roots12.loc[roots12["physical"].fillna(False)]
            ax.scatter(screened3["eps"], screened3[var3], s=7, marker="x", color=COLORS["screened"], alpha=0.13, zorder=1)
            ax.scatter(screened12["eps"], screened12[var12], s=9, facecolors="none", edgecolors=COLORS["screened"], alpha=0.13, zorder=1)
            ax.scatter(physical3["eps"], physical3[var3], s=9, marker="x", color=COLORS["theta3"], alpha=0.30, zorder=2)
            ax.scatter(physical12["eps"], physical12[var12], s=12, facecolors="none", edgecolors=COLORS["theta12"], alpha=0.34, zorder=2)
            ax.plot(path3["eps"], path3[var3], color=COLORS["theta3"], lw=2.3, label=r"3-variable $\Theta$ path" if row == 0 else None, zorder=4)
            ax.plot(path12["eps"], path12[var12], color=COLORS["theta12"], lw=2.2, ls="--", label=r"$\theta_1,\theta_2+g=0$ path" if row == 0 else None, zorder=4)
            if fe is not None:
                loading = fe.loc[fe["phase"] == "loading"]
                unloading = fe.loc[fe["phase"] == "unloading"]
                ax.plot(loading["epsilon"], loading[varfe], color=COLORS["fe"], lw=2.0, label="objective Abaqus loading" if row == 0 else None, zorder=5)
                ax.plot(unloading["epsilon"], unloading[varfe], color=COLORS["fe"], lw=1.4, ls=":", label="objective Abaqus unloading" if row == 0 else None, zorder=5)
            if math.isfinite(result["event3"]):
                ax.axvline(result["event3"], color=COLORS["theta3"], ls=":", lw=1.1)
            if math.isfinite(result["event12"]):
                ax.axvline(result["event12"], color=COLORS["theta12"], ls=":", lw=1.1)
            fe_first = upcrossing(fe, "opening_FE", 0.0)
            fe_developed = upcrossing(fe, "opening_FE", 0.05)
            if math.isfinite(fe_first):
                ax.axvline(fe_first, color="#2B2B2B", ls="-.", lw=1.0)
            if math.isfinite(fe_developed):
                ax.axvline(fe_developed, color=COLORS["fe"], ls="--", lw=1.1)
            ax.axhline(0.0, color="#777777", lw=0.55)
            ax.set_ylabel(ylabel)
            ax.set_xlim(-0.001, 0.101)
            ax.grid(color="#D9D5CE", alpha=0.45, lw=0.55)
        direction = "kink-left (opens)" if float(meta["x"]) < 0 else "kink-right control"
        axes[0, col].set_title(direction)
        axes[0, col].legend(loc="best", fontsize=8.2)
        axes[-1, col].set_xlabel(r"compressive strain $\varepsilon$")
    fig.suptitle(fr"$y_k={y_mm:g}$ mm: both analytical bifurcation atlases overlaid with objective Abaqus paths", fontsize=17, weight="bold")
    fig.text(0.5, -0.02, r"FE opening is the corotating tip aperture $a_{\rm tip}/D$; it is an event proxy, not an angle identity.", ha="center", fontsize=10)
    stem = f"02_yplus{int(round(y_mm)):02d}_two_model_bifurcation_with_objective_Abaqus"
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"{stem}.{ext}", dpi=400, bbox_inches="tight")
    plt.close(fig)


def rmse_interpolated(fe: pd.DataFrame, path: pd.DataFrame, fe_col: str, path_col: str, eps_max: float = EPS_FE) -> tuple[float, float]:
    loading = fe.loc[(fe["phase"] == "loading") & (fe["epsilon"] <= eps_max)].copy()
    path = path.loc[path["ok"].fillna(False)].sort_values("eps")
    valid = loading.loc[(loading["epsilon"] >= path["eps"].min()) & (loading["epsilon"] <= path["eps"].max())]
    predicted = np.interp(valid["epsilon"], path["eps"], path[path_col])
    error = predicted - valid[fe_col].to_numpy(float)
    return float(np.sqrt(np.mean(error**2))), float(np.max(np.abs(error)))


def build_verification_tables(results: list[dict], coarse_map: pd.DataFrame) -> None:
    rows: list[dict] = []
    for result in results:
        meta = result["meta"]
        fe = result["fe"]
        path3 = result["path3"].copy()
        path12 = result["path12"].copy()
        path3["u_physical"] = -path3["u"]
        path12["u_physical"] = -path12["u_equiv"]
        fe_first = upcrossing(fe, "opening_FE", 0.0)
        fe_developed = upcrossing(fe, "opening_FE", 0.05)
        base = {
            "FE_ID": meta["id"],
            "case": meta["name"],
            "physical_kink_x_mm": meta["x"],
            "physical_kink_y_mm": meta["y"],
            "objective_FE_first_tip_reopening_epsilon": fe_first,
            "objective_FE_developed_0p05D_epsilon": fe_developed,
            "theta3_release_epsilon": result["event3"],
            "theta12_release_epsilon": result["event12"],
            "theta3_event_relative_error_percent": 100.0 * abs(result["event3"] - fe_developed) / fe_developed if math.isfinite(fe_developed) and math.isfinite(result["event3"]) else math.nan,
            "theta12_event_relative_error_percent": 100.0 * abs(result["event12"] - fe_developed) / fe_developed if math.isfinite(fe_developed) and math.isfinite(result["event12"]) else math.nan,
        }
        for model_name, path, u_col, v_col, open_col in [
            ("theta3", path3, "u_physical", "v", "theta"),
            ("theta12", path12, "u_physical", "v_equiv", "Theta"),
        ]:
            for quantity, fe_col, model_col in [("u", "u_physical_FE", u_col), ("v", "v_FE", v_col), ("opening_proxy", "opening_FE", open_col)]:
                value, maximum = rmse_interpolated(fe, path, fe_col, model_col)
                base[f"{model_name}_{quantity}_RMSE"] = value
                base[f"{model_name}_{quantity}_max_abs_error"] = maximum
        rows.append(base)
    pd.DataFrame(rows).to_csv(TABLES / "two_model_objective_FE_path_and_event_metrics.csv", index=False)

    anchor_rows: list[dict] = []
    for meta in FE_CASES:
        case = Case(str(meta["name"]), float(meta["x"]), float(meta["y"]))
        _, event, last_ok = solve_switch(case)
        predicted_open = bool(math.isfinite(event) and event <= EPS_FE)
        observed_tip_reopen = meta["outcome"] == "tip reopens"
        anchor_rows.append(
            {
                "FE_ID": meta["id"],
                "physical_kink_x_mm": meta["x"],
                "physical_kink_y_mm": meta["y"],
                "theta12_release_epsilon": event,
                "theta12_predicts_release_by_0p08": predicted_open,
                "objective_FE_tip_reopens": observed_tip_reopen,
                "objective_FE_outcome": meta["outcome"],
                "binary_agreement": predicted_open == observed_tip_reopen,
                "closed_continuation_last_ok_epsilon": last_ok,
                "interpretation": "analytical color-cell prediction checked only at this FE anchor",
            }
        )
    anchors = pd.DataFrame(anchor_rows)
    anchors.to_csv(TABLES / "theta12_objective_Abaqus_anchor_verification.csv", index=False)


def symmetric_limit_calibration_audit() -> dict:
    p = Params(lx=math.tan(math.radians(5.0)), kink_y_ratio=0.0)
    x0 = p.lx - p.lH
    rows: list[dict] = []
    for eps in (0.0, 0.02, 0.05, 0.08):
        for u in (0.0, 0.04, 0.12):
            for opening in (0.0, 0.04, 0.18):
                q = np.array([u, opening], dtype=float)
                e3 = lambda z: theta3.energy_free_vertical(eps, float(z[0]), 0.0, float(z[1]), p)
                e12 = lambda z: theta12_energy(eps, np.array([x0 + float(z[0]), 0.5 * float(z[1]), 0.5 * float(z[1])]), p)
                grad3 = fd_gradient(e3, q)
                grad12 = fd_gradient(e12, q)
                hess3 = fd_hessian(e3, q)
                hess12 = fd_hessian(e12, q)
                rows.append(
                    {
                        "epsilon": eps,
                        "u": u,
                        "Theta": opening,
                        "energy_theta3": e3(q),
                        "energy_theta12_symmetric": e12(q),
                        "abs_energy_difference": abs(e3(q) - e12(q)),
                        "max_abs_gradient_difference": float(np.max(np.abs(grad3 - grad12))),
                        "max_abs_hessian_difference": float(np.max(np.abs(hess3 - hess12))),
                    }
                )
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "symmetric_limit_calibration_equivalence_audit.csv", index=False)
    summary = {
        "audit_states": len(frame),
        "max_abs_energy_difference": float(frame["abs_energy_difference"].max()),
        "max_abs_gradient_difference": float(frame["max_abs_gradient_difference"].max()),
        "max_abs_hessian_difference": float(frame["max_abs_hessian_difference"].max()),
        "conclusion": "The independent-angle formulation inherits the verified symmetric calibration exactly on theta1=theta2=Theta/2 and rho=0; no new symmetric refit is required.",
    }
    (TABLES / "symmetric_limit_calibration_equivalence_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def write_configuration() -> None:
    config = {
        "map_type": "theta1-theta2 single-mouth constrained analytical contact-release map",
        "physical_coordinate_mapping": "reduced_lx = -physical_kink_x_mm / 50",
        "FE_validated_horizon": EPS_FE,
        "analytical_extrapolation_horizon": EPS_EXTRAP,
        "x_values_mm": X_VALUES_MM.tolist(),
        "y_values_mm": Y_VALUES_MM.tolist(),
        "symmetric_calibration": {"ks": 1.0, "ka": 0.04366321288248944, "kt": 0.016070754369099924, "lH": 0.1894283011561008},
        "objective_FE_observable": "corotating current-normal aperture of 15 paired straight-lip nodes",
        "warning": "colored cells are analytical; only F1-F6 and the detailed path curves labeled Abaqus are FE results",
        "palette": COLORS,
    }
    (TABLES / "map_and_verification_configuration.json").write_text(json.dumps(config, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reuse", action="store_true", help="reuse cached analytical CSV files")
    args = parser.parse_args()
    coarse = build_map(reuse=args.reuse)
    plot_map(coarse)
    merged = plot_model_difference(coarse)
    detailed = [solve_detailed_case(meta, reuse=args.reuse) for meta in FE_CASES if meta["file"] is not None]
    plot_detailed_height(detailed, 5.0)
    plot_detailed_height(detailed, 10.0)
    build_verification_tables(detailed, coarse)
    audit = symmetric_limit_calibration_audit()
    write_configuration()
    print(coarse.groupby("horizon_class").size().to_string())
    print(f"theta12/theta3 8%-class disagreements: {(~merged['same_release_class_by_8pct']).sum()}")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
