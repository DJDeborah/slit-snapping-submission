from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
import pandas as pd

import asymmetric_reduced_model as model


ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
TAB = ROOT / "tables"
RUNS = ROOT / "runs"
TAN5 = math.tan(math.radians(5.0))

CASES = [
    {
        "case": "opening_favored_yplus05pctL",
        "height": "yplus05",
        "ratio": 0.05,
        "sign": "opening_favored",
        "lx": TAN5,
        "color": "#d95f02",
        "job": "SA_asym_pretilt_cw_cyclic_opening_yplus05",
    },
    {
        "case": "reverse_control_yplus05pctL",
        "height": "yplus05",
        "ratio": 0.05,
        "sign": "reverse_control",
        "lx": -TAN5,
        "color": "#1b9e77",
        "job": "SA_asym_pretilt_cw_cyclic_reverse_yplus05",
    },
    {
        "case": "opening_favored_yplus10pctL",
        "height": "yplus10",
        "ratio": 0.10,
        "sign": "opening_favored",
        "lx": TAN5,
        "color": "#e6550d",
        "job": "SA_asym_pretilt_cw_cyclic_opening_yplus10",
    },
    {
        "case": "reverse_control_yplus10pctL",
        "height": "yplus10",
        "ratio": 0.10,
        "sign": "reverse_control",
        "lx": -TAN5,
        "color": "#238b45",
        "job": "SA_asym_pretilt_cw_cyclic_reverse_yplus10",
    },
]


def params(meta: dict) -> model.Params:
    return model.Params(lx=float(meta["lx"]), kink_y_ratio=float(meta["ratio"]))


def analytical_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    path_frames: list[pd.DataFrame] = []
    root_frames: list[pd.DataFrame] = []
    summaries: list[dict] = []
    for meta in CASES:
        case = str(meta["case"])
        path_file = TAB / f"{case}_path.csv"
        root_file = TAB / f"{case}_roots.csv"
        summary_file = TAB / f"{case}_summary.csv"
        if path_file.exists() and summary_file.exists():
            path = pd.read_csv(path_file)
            summary = pd.read_csv(summary_file).iloc[0].to_dict()
        else:
            path, summary = model.continuation_free_vertical(case, params(meta), n=501)
            path.to_csv(path_file, index=False)
            pd.DataFrame([summary]).to_csv(summary_file, index=False)
        if root_file.exists():
            roots = pd.read_csv(root_file)
        else:
            roots = model.root_inventory_free_vertical(case, params(meta), np.linspace(0.0, 0.10, 101))
            roots.to_csv(root_file, index=False)
        path_frames.append(path)
        root_frames.append(roots)
        summaries.append(summary)
    paths = pd.concat(path_frames, ignore_index=True)
    roots = pd.concat(root_frames, ignore_index=True)
    summary = pd.DataFrame(summaries)
    paths.to_csv(TAB / "two_height_active_set_paths.csv", index=False)
    roots.to_csv(TAB / "two_height_all_equilibrium_roots.csv", index=False)
    summary.to_csv(TAB / "two_height_analytical_summary.csv", index=False)
    return paths, roots, summary


def read_fe() -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for meta in CASES:
        file = RUNS / str(meta["height"]) / str(meta["sign"]) / f"{meta['job']}_timeseries.csv"
        if not file.exists():
            continue
        frame = pd.read_csv(file)
        for column in frame.columns:
            if column != "phase":
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame["u_FE"] = -(frame["mouth_mid_x"] - float(frame["mouth_mid_x"].iloc[0])) / 50.0
        material_fraction = (float(frame["slit_y0"].iloc[0]) + 50.0) / 100.0
        frame["v_FE"] = (frame["mid_U2_mean"] - material_fraction * frame["top_U2_mean"]) / 50.0
        frame["theta_FE"] = frame["tip_opening_y_norm_depth"]
        frames[str(meta["case"])] = frame
    return frames


def first_opening(frame: pd.DataFrame, threshold: float = 0.05) -> float:
    loading = frame[frame["phase"] == "loading"]
    hit = loading[loading["theta_FE"] > threshold]
    return float(hit["epsilon"].iloc[0]) if not hit.empty else math.nan


def event_and_path_metrics(
    paths: pd.DataFrame, summary: pd.DataFrame, fe: dict[str, pd.DataFrame]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    event_rows = []
    metric_rows = []
    for meta in CASES:
        case = str(meta["case"])
        analytic = summary[summary["case"] == case].iloc[0]
        analytical_event = float(analytic["switch_eps_closed_gtheta"])
        frame = fe.get(case)
        fe_event = first_opening(frame) if frame is not None else math.nan
        if np.isfinite(fe_event) and np.isfinite(analytical_event):
            absolute = abs(fe_event - analytical_event)
            relative = 100.0 * absolute / fe_event
            outcome = "opening in both"
        elif not np.isfinite(fe_event) and not np.isfinite(analytical_event):
            absolute = math.nan
            relative = math.nan
            outcome = "no opening in either"
        else:
            absolute = math.nan
            relative = math.nan
            outcome = "qualitative mismatch"
        max_open = math.nan
        ke_ie = math.nan
        vertical_error = math.nan
        if frame is not None:
            loading = frame[frame["phase"] == "loading"]
            max_open = float(loading["theta_FE"].max())
            ke_ie = float(frame.loc[frame["frame"] >= 10, "KE_IE_ratio"].max())
            vertical_error = float((50.0 * frame["v_FE"]).abs().max())
        event_rows.append(
            {
                "case": case,
                "kink_y_mm": 100.0 * float(meta["ratio"]),
                "analytical_opening_eps": analytical_event,
                "FE_opening_over_0p05_eps": fe_event,
                "absolute_error": absolute,
                "relative_error_percent": relative,
                "qualitative_outcome": outcome,
                "FE_max_loading_opening_over_depth": max_open,
                "FE_max_KE_IE_after_frame10": ke_ie,
                "FE_max_abs_vertical_redistribution_mm": vertical_error,
            }
        )
        if frame is None:
            continue
        loading = frame[frame["phase"] == "loading"].copy()
        path = paths[(paths["case"] == case) & (paths["ok"] == True)].sort_values("eps")
        valid = loading[(loading["epsilon"] >= path["eps"].min()) & (loading["epsilon"] <= min(0.08, path["eps"].max()))]
        for analytical_column, fe_column, quantity in (
            ("u", "u_FE", "horizontal_coordinate"),
            ("v", "v_FE", "vertical_redistribution"),
        ):
            prediction = np.interp(valid["epsilon"], path["eps"], path[analytical_column])
            error = prediction - valid[fe_column].to_numpy(float)
            metric_rows.append(
                {
                    "case": case,
                    "quantity": quantity,
                    "rmse": float(np.sqrt(np.mean(error**2))),
                    "max_abs_error": float(np.max(np.abs(error))),
                }
            )
        opened = path[path["branch"] == "open"]
        if np.isfinite(fe_event) and not opened.empty:
            valid = loading[(loading["epsilon"] >= fe_event) & (loading["epsilon"] <= min(0.08, opened["eps"].max()))]
            prediction = np.interp(valid["epsilon"], opened["eps"], opened["theta"])
            error = prediction - valid["theta_FE"].to_numpy(float)
            metric_rows.append(
                {
                    "case": case,
                    "quantity": "theta_vs_FE_opening_over_depth",
                    "rmse": float(np.sqrt(np.mean(error**2))),
                    "max_abs_error": float(np.max(np.abs(error))),
                }
            )
    events = pd.DataFrame(event_rows)
    metrics = pd.DataFrame(metric_rows)
    events.to_csv(TAB / "two_height_analytical_FE_event_matching.csv", index=False)
    metrics.to_csv(TAB / "two_height_path_shape_metrics.csv", index=False)
    opening = events[events["case"].str.startswith("opening")].sort_values("kink_y_mm")
    if len(opening) == 2:
        shifts = []
        for column in ("analytical_opening_eps", "FE_opening_over_0p05_eps"):
            low = float(opening[column].iloc[0])
            high = float(opening[column].iloc[1])
            shifts.append({"quantity": column, "yplus05": low, "yplus10": high, "yplus10_minus_yplus05": high - low})
        pd.DataFrame(shifts).to_csv(TAB / "two_height_opening_event_shift.csv", index=False)
    return events, metrics


def plot_root_atlas_with_fe(
    height: str,
    paths: pd.DataFrame,
    roots: pd.DataFrame,
    summary: pd.DataFrame,
    fe: dict[str, pd.DataFrame],
) -> None:
    height_cases = [meta for meta in CASES if meta["height"] == height]
    ratio = float(height_cases[0]["ratio"])
    fig, axes = plt.subplots(3, 2, figsize=(11.4, 9.7), sharex="col", constrained_layout=True)
    for col, meta in enumerate(height_cases):
        case = str(meta["case"])
        inv = roots[roots["case"] == case]
        path = paths[(paths["case"] == case) & (paths["ok"] == True)]
        screened = inv[~inv["physical"]]
        closed = inv[(inv["branch"] == "closed") & inv["physical"]]
        opened = inv[(inv["branch"] == "open") & inv["physical"]]
        frame = fe.get(case)
        analytical_event = float(summary[summary["case"] == case]["switch_eps_closed_gtheta"].iloc[0])
        fe_event = first_opening(frame) if frame is not None else math.nan
        variables = (
            ("u", "u_FE", "horizontal coordinate $u$"),
            ("v", "v_FE", "vertical redistribution $v$"),
            ("theta", "theta_FE", r"opening $\theta$ / FE opening-depth proxy"),
        )
        for row, (analytical_column, fe_column, ylabel) in enumerate(variables):
            ax = axes[row, col]
            ax.scatter(screened["eps"], screened[analytical_column], s=5, color="0.83", alpha=0.28, label="screened roots" if row == 0 else None)
            ax.scatter(closed["eps"], closed[analytical_column], s=8, color="#5e3c99", alpha=0.85, label="closed stable/admissible" if row == 0 else None)
            ax.scatter(opened["eps"], opened[analytical_column], s=8, color="#1b9e77", alpha=0.85, label="open stable/admissible" if row == 0 else None)
            ax.plot(path["eps"], path[analytical_column], color="black", lw=1.9, label="analytical reachable path" if row == 0 else None)
            if frame is not None:
                loading = frame[frame["phase"] == "loading"]
                unloading = frame[frame["phase"] == "unloading"]
                ax.plot(loading["epsilon"], loading[fe_column], color=str(meta["color"]), lw=2.1, label="Abaqus loading" if row == 0 else None)
                ax.plot(unloading["epsilon"], unloading[fe_column], color=str(meta["color"]), lw=1.5, ls="--", label="Abaqus unloading" if row == 0 else None)
            if np.isfinite(analytical_event):
                ax.axvline(
                    analytical_event,
                    color="#5e3c99",
                    lw=1.0,
                    ls=":",
                    label=r"analytical $g_\theta=0$" if row == 0 else None,
                )
            if np.isfinite(fe_event):
                ax.axvline(
                    fe_event,
                    color=str(meta["color"]),
                    lw=1.0,
                    ls="--",
                    label="FE opening/depth > 0.05" if row == 0 else None,
                )
            ax.set_ylabel(ylabel)
            ax.grid(alpha=0.20)
            ax.set_xlim(-0.002, 0.102)
        title = "Opening-favoured" if meta["sign"] == "opening_favored" else "Reverse-control"
        axes[0, col].set_title(title, color=str(meta["color"]), fontweight="bold")
        axes[2, col].set_xlabel(r"compressive strain $\epsilon$")
    axes[0, 0].legend(fontsize=6.7, loc="upper left")
    fig.suptitle(
        f"Kink/slit at y=+{100.0 * ratio:.0f} mm: complete bifurcation map with Abaqus paths",
        fontweight="bold",
    )
    stem = f"{'01' if height == 'yplus05' else '02'}_{height}_bifurcation_map_with_Abaqus"
    fig.savefig(FIG / f"{stem}.png", dpi=330)
    fig.savefig(FIG / f"{stem}.pdf")
    plt.close(fig)


def plot_height_comparison(events: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.3), constrained_layout=True)
    opening = events[events["case"].str.startswith("opening")].sort_values("kink_y_mm")
    x = opening["kink_y_mm"].to_numpy(float)
    axes[0].plot(x, opening["analytical_opening_eps"], "o-", color="#5e3c99", lw=2.0, label="analytical")
    axes[0].plot(x, opening["FE_opening_over_0p05_eps"], "s--", color="#d95f02", lw=2.0, label="Abaqus")
    axes[0].set_xlabel("upward kink/slit position (mm)")
    axes[0].set_ylabel(r"developed-opening strain $\epsilon_o$")
    axes[0].legend()
    axes[0].grid(alpha=0.22)
    reverse = events[events["case"].str.startswith("reverse")].sort_values("kink_y_mm")
    axes[1].semilogy(reverse["kink_y_mm"], reverse["FE_max_loading_opening_over_depth"].clip(lower=1.0e-9), "s-", color="#1b9e77", lw=2.0)
    axes[1].axhline(0.05, color="0.45", ls=":", lw=1.0, label="developed-opening threshold")
    axes[1].set_xlabel("upward kink/slit position (mm)")
    axes[1].set_ylabel("reverse-control FE max opening/depth")
    axes[1].legend()
    axes[1].grid(alpha=0.22)
    fig.suptitle("Transfer verification at two asymmetric slit heights", fontweight="bold")
    fig.savefig(FIG / "03_two_height_opening_event_comparison.png", dpi=320)
    fig.savefig(FIG / "03_two_height_opening_event_comparison.pdf")
    plt.close(fig)


def plot_yplus10_stress() -> bool:
    configs = [
        ("opening_favored", "opening_yplus10_mesh", "Opening-favoured at maximum compression"),
        ("reverse_control", "reverse_yplus10_mesh", "Reverse-control at maximum compression"),
    ]
    for sign, prefix, _ in configs:
        folder = RUNS / "yplus10" / sign
        if not (folder / f"{prefix}_nodes.csv").exists():
            return False
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 6.4), constrained_layout=True)
    collections = []
    for ax, (sign, prefix, title) in zip(axes, configs):
        folder = RUNS / "yplus10" / sign
        nodes = pd.read_csv(folder / f"{prefix}_nodes.csv")
        elements = pd.read_csv(folder / f"{prefix}_elements.csv")
        stress = pd.read_csv(folder / f"{prefix}_stress.csv")
        frame_id = int(nodes["frame"].max())
        nframe = nodes[nodes["frame"] == frame_id].set_index("node")
        sframe = stress[stress["frame"] == frame_id].set_index("element")
        polygons = []
        values = []
        for _, element in elements.iterrows():
            labels = [int(element[c]) for c in ("n1", "n2", "n3", "n4") if pd.notna(element[c]) and int(element[c]) in nframe.index]
            if len(labels) < 3 or int(element["element"]) not in sframe.index:
                continue
            polygons.append([(float(nframe.loc[label, "x"]), float(nframe.loc[label, "y"])) for label in labels])
            values.append(float(sframe.loc[int(element["element"]), "mises"]))
        collection = PolyCollection(polygons, array=np.asarray(values), cmap="turbo", edgecolors="k", linewidths=0.12)
        ax.add_collection(collection)
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        collections.append(collection)
    vmax = max(float(collection.get_array().max()) for collection in collections)
    for collection in collections:
        collection.set_clim(0.0, vmax)
    fig.colorbar(collections[0], ax=axes, shrink=0.76, label="Mises stress")
    fig.suptitle("Abaqus y=+10 mm slit: deformed mesh and stress", fontweight="bold")
    fig.savefig(FIG / "04_yplus10_FE_deformed_stress_snapshots.png", dpi=320)
    fig.savefig(FIG / "04_yplus10_FE_deformed_stress_snapshots.pdf")
    plt.close(fig)
    return True


def geometry_table() -> None:
    rows = []
    for ratio in (0.05, 0.10):
        rows.append(
            {
                "kink_y_ratio": ratio,
                "kink_y_mm": 100.0 * ratio,
                "lower_span_mm": 50.0 + 100.0 * ratio,
                "upper_span_mm": 50.0 - 100.0 * ratio,
                "horizontal_kink_amplitude_mm": 50.0 * TAN5,
                "normal_width_mm": 12.5,
                "slit_depth_mm": 7.5,
            }
        )
    pd.DataFrame(rows).to_csv(TAB / "two_height_geometry.csv", index=False)


def parse_inp_nodes(path: Path) -> np.ndarray:
    nodes = []
    active = False
    with path.open("r", encoding="latin1") as handle:
        for line in handle:
            text = line.strip()
            if text.startswith("*"):
                active = text.lower().startswith("*node")
                continue
            if not active or not text:
                continue
            parts = [item.strip() for item in text.split(",")]
            if len(parts) >= 3:
                try:
                    nodes.append((float(parts[1]), float(parts[2])))
                except ValueError:
                    pass
    return np.asarray(nodes, dtype=float)


def plot_mesh_geometry_audit() -> bool:
    configs = [
        ("yplus05", "SA_asym_pretilt_cw_cyclic_opening_yplus05.inp", 5.0),
        ("yplus10", "SA_asym_pretilt_cw_cyclic_opening_yplus10.inp", 10.0),
    ]
    files = [RUNS / height / "opening_favored" / name for height, name, _ in configs]
    if any(not file.exists() for file in files):
        return False
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 8.0), sharey=True, constrained_layout=True)
    for ax, file, (_, _, kink_y) in zip(axes, files, configs):
        nodes = parse_inp_nodes(file)
        ax.scatter(nodes[:, 0], nodes[:, 1], s=2.0, color="#2b8cbe", alpha=0.75)
        ax.axhline(kink_y, color="#d7301f", ls=":", lw=1.2, label=f"slit/kink y=+{kink_y:.0f} mm")
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"Abaqus mesh: y=+{kink_y:.0f} mm", fontweight="bold")
        ax.set_xlabel("x (mm)")
        ax.grid(alpha=0.15)
        ax.legend(fontsize=8, loc="upper right")
    axes[0].set_ylabel("y (mm)")
    fig.suptitle("Two asymmetric pretilted slit positions from generated INP files", fontweight="bold")
    fig.savefig(FIG / "00_two_height_Abaqus_mesh_geometry.png", dpi=320)
    fig.savefig(FIG / "00_two_height_Abaqus_mesh_geometry.pdf")
    plt.close(fig)
    return True


def main() -> None:
    FIG.mkdir(exist_ok=True)
    TAB.mkdir(exist_ok=True)
    geometry_table()
    mesh_audit = plot_mesh_geometry_audit()
    paths, roots, summary = analytical_data()
    fe = read_fe()
    events, metrics = event_and_path_metrics(paths, summary, fe)
    for height in ("yplus05", "yplus10"):
        plot_root_atlas_with_fe(height, paths, roots, summary, fe)
    if len(fe) == len(CASES):
        plot_height_comparison(events)
    stress = plot_yplus10_stress()
    print(summary.to_string(index=False))
    print(events.to_string(index=False))
    print(metrics.to_string(index=False))
    print("root rows", len(roots), "FE cases", len(fe), "stress", stress, "mesh audit", mesh_audit)


if __name__ == "__main__":
    main()
