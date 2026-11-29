from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
TAB = ROOT / "tables"
RUNS = ROOT / "runs"

FE_FILES = {
    "opening_favored_yplus05pctL": RUNS / "opening_favored" / "SA_asym_pretilt_cw_cyclic_opening_yplus05_timeseries.csv",
    "reverse_control_yplus05pctL": RUNS / "reverse_control" / "SA_asym_pretilt_cw_cyclic_reverse_yplus05_timeseries.csv",
}
AN_PATH = TAB / "active_set_continuation_paths_free_vertical.csv"
AN_SUMMARY = TAB / "active_set_continuation_summary_free_vertical.csv"


def numeric(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    for column in out.columns:
        if column != "phase":
            out[column] = pd.to_numeric(out[column], errors="coerce")
    return out


def first_threshold(frame: pd.DataFrame, column: str, threshold: float, above: bool = True) -> tuple[float, int]:
    values = frame[column].to_numpy(float)
    mask = values > threshold if above else values < threshold
    ids = np.flatnonzero(mask)
    if len(ids) == 0:
        return math.nan, -1
    index = int(ids[0])
    return float(frame.iloc[index]["epsilon"]), int(frame.iloc[index]["frame"])


def fe_events(case: str, frame: pd.DataFrame) -> list[dict]:
    loading = frame[frame["phase"] == "loading"].copy()
    unloading = frame[frame["phase"] == "unloading"].copy()
    peak_index = loading["reaction_compressive"].idxmax()
    peak = loading.loc[peak_index]
    rows = [
        {"case": case, "quantity": "epsilon_peak_force", "value": float(peak["epsilon"]), "frame": int(peak["frame"])},
        {"case": case, "quantity": "peak_force", "value": float(peak["reaction_compressive"]), "frame": int(peak["frame"])},
    ]
    for threshold in (0.005, 0.05):
        eps, frame_id = first_threshold(loading, "tip_opening_y_norm_depth", threshold, above=True)
        rows.append({"case": case, "quantity": f"epsilon_opening_gt_{threshold:g}", "value": eps, "frame": frame_id})
    max_id = loading["tip_opening_y_norm_depth"].idxmax()
    maximum = loading.loc[max_id]
    slit_y0 = float(frame["slit_y0"].iloc[0]) if "slit_y0" in frame.columns else 0.0
    material_fraction = (slit_y0 + 50.0) / 100.0
    affine_error = frame["mid_U2_mean"] - material_fraction * frame["top_U2_mean"]
    rows += [
        {"case": case, "quantity": "max_loading_opening_norm_depth", "value": float(maximum["tip_opening_y_norm_depth"]), "frame": int(maximum["frame"])},
        {"case": case, "quantity": "epsilon_at_max_loading_opening", "value": float(maximum["epsilon"]), "frame": int(maximum["frame"])},
        {"case": case, "quantity": "max_KE_IE_after_frame10", "value": float(frame.loc[frame["frame"] >= 10, "KE_IE_ratio"].max()), "frame": -1},
        {"case": case, "quantity": "max_abs_mid_vertical_affine_error_mm", "value": float(affine_error.abs().max()), "frame": int(frame.loc[affine_error.abs().idxmax(), "frame"])},
    ]
    if float(maximum["tip_opening_y_norm_depth"]) > 0.05:
        eps, frame_id = first_threshold(unloading, "tip_opening_y_norm_depth", 0.05, above=False)
    else:
        eps, frame_id = math.nan, -1
    rows.append({"case": case, "quantity": "epsilon_unloading_close_below_0.05", "value": eps, "frame": frame_id})
    return rows


def event_value(events: pd.DataFrame, case: str, quantity: str) -> float:
    hit = events[(events["case"] == case) & (events["quantity"] == quantity)]
    return float(hit["value"].iloc[0]) if not hit.empty else math.nan


def make_events(fe: dict[str, pd.DataFrame], analytical_summary: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    for case, frame in fe.items():
        rows.extend(fe_events(case, frame))
        summary = analytical_summary[analytical_summary["case"] == case].iloc[0]
        rows += [
            {"case": case, "quantity": "analytical_closed_gtheta_zero_eps", "value": float(summary["switch_eps_closed_gtheta"]), "frame": -1},
            {"case": case, "quantity": "analytical_first_open_eps", "value": float(summary["first_open_eps"]), "frame": -1},
            {"case": case, "quantity": "analytical_max_theta", "value": float(summary["max_open_theta"]), "frame": -1},
        ]
    events = pd.DataFrame(rows)
    events.to_csv(TAB / "asymmetric_FE_and_analytical_event_summary.csv", index=False)

    comparison_rows = []
    for case in fe:
        fe_eps = event_value(events, case, "epsilon_opening_gt_0.05")
        analytical_eps = event_value(events, case, "analytical_closed_gtheta_zero_eps")
        if np.isfinite(fe_eps) and np.isfinite(analytical_eps):
            abs_error = abs(fe_eps - analytical_eps)
            relative = 100.0 * abs_error / fe_eps
            outcome = "opening in both"
        elif not np.isfinite(fe_eps) and not np.isfinite(analytical_eps):
            abs_error = math.nan
            relative = math.nan
            outcome = "no opening in either"
        else:
            abs_error = math.nan
            relative = math.nan
            outcome = "qualitative mismatch"
        comparison_rows.append({
            "case": case,
            "FE_epsilon_opening_over_0p05": fe_eps,
            "analytical_epsilon_opening": analytical_eps,
            "absolute_error": abs_error,
            "relative_error_percent": relative,
            "qualitative_outcome": outcome,
        })
    comparison = pd.DataFrame(comparison_rows)
    comparison.to_csv(TAB / "analytical_FE_matching_summary.csv", index=False)
    return events, comparison


def x_proxy(frame: pd.DataFrame) -> pd.Series:
    x0 = float(frame["mouth_mid_x"].iloc[0])
    return -(frame["mouth_mid_x"] - x0) / 50.0


def plot_matching(fe: dict[str, pd.DataFrame], paths: pd.DataFrame, events: pd.DataFrame) -> None:
    cases = [
        ("opening_favored_yplus05pctL", "A. Opening-favoured asymmetric pretilt", "#d95f02"),
        ("reverse_control_yplus05pctL", "B. Reverse-control asymmetric pretilt", "#1b9e77"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 7.2), sharex="col", constrained_layout=True)
    for col, (case, title, color) in enumerate(cases):
        frame = fe[case].copy()
        frame["x_proxy"] = x_proxy(frame)
        loading = frame[frame["phase"] == "loading"]
        unloading = frame[frame["phase"] == "unloading"]
        path = paths[(paths["case"] == case) & (paths["ok"] == True)]
        closed = path[path["branch"] == "closed"]
        opened = path[path["branch"] == "open"]

        axes[0, col].plot(closed["eps"], closed["u"], color="#5e3c99", lw=2.1, label="analytical closed")
        if not opened.empty:
            axes[0, col].plot(opened["eps"], opened["u"], color="#1b9e77", lw=2.1, label="analytical open")
        axes[0, col].plot(loading["epsilon"], loading["x_proxy"], color="black", lw=2.2, label="FE loading")
        axes[0, col].plot(unloading["epsilon"], unloading["x_proxy"], color="black", lw=1.7, ls="--", label="FE unloading")
        axes[0, col].set_ylabel("reduced coordinate")
        axes[0, col].set_title(title, color=color, fontweight="bold")

        axes[1, col].plot(loading["epsilon"], loading["tip_opening_y_norm_depth"], color="black", lw=2.2, label="FE loading opening/s")
        axes[1, col].plot(unloading["epsilon"], unloading["tip_opening_y_norm_depth"], color="black", lw=1.7, ls="--", label="FE unloading opening/s")
        if not opened.empty:
            axes[1, col].plot(opened["eps"], opened["theta"], color="#1b9e77", lw=2.0, label=r"analytical $\theta$")
        axes[1, col].axhline(0.05, color="0.55", lw=0.9, ls=":")
        fe_event = event_value(events, case, "epsilon_opening_gt_0.05")
        analytical_event = event_value(events, case, "analytical_closed_gtheta_zero_eps")
        if np.isfinite(fe_event):
            for ax in axes[:, col]:
                ax.axvline(fe_event, color=color, lw=1.2, ls="--", label="FE developed opening" if ax is axes[1, col] else None)
        if np.isfinite(analytical_event):
            for ax in axes[:, col]:
                ax.axvline(analytical_event, color="#5e3c99", lw=1.1, ls=":", label=r"analytical $g_\theta=0$" if ax is axes[1, col] else None)
        axes[1, col].set_ylabel(r"opening/s or $\theta$")
        axes[1, col].set_xlabel(r"strain $\epsilon$")
        for ax in axes[:, col]:
            ax.grid(alpha=0.20)
            ax.set_xlim(-0.002, 0.082)
            ax.legend(fontsize=7, loc="upper left")
    fig.suptitle("Asymmetric pretilted one slit: analytical active-set paths matched to Abaqus", fontweight="bold")
    fig.savefig(FIG / "05_asymmetric_analytical_vs_FE_matching.png", dpi=330)
    fig.savefig(FIG / "05_asymmetric_analytical_vs_FE_matching.pdf")
    plt.close(fig)


def path_shape_metrics(fe: dict[str, pd.DataFrame], paths: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for case, frame in fe.items():
        loading = frame[frame["phase"] == "loading"].copy()
        loading["x_proxy"] = x_proxy(frame).loc[loading.index]
        path = paths[(paths["case"] == case) & (paths["ok"] == True)].sort_values("eps")
        valid = loading[(loading["epsilon"] >= path["eps"].min()) & (loading["epsilon"] <= min(0.08, path["eps"].max()))]
        analytical_x = np.interp(valid["epsilon"], path["eps"], path["u"])
        x_error = analytical_x - valid["x_proxy"].to_numpy(float)
        rows.append({
            "case": case,
            "quantity": "reduced_coordinate_loading",
            "epsilon_min": float(valid["epsilon"].min()),
            "epsilon_max": float(valid["epsilon"].max()),
            "rmse": float(np.sqrt(np.mean(x_error**2))),
            "max_abs_error": float(np.max(np.abs(x_error))),
        })
        event = event_value(events, case, "epsilon_opening_gt_0.05")
        opened = path[path["branch"] == "open"]
        if np.isfinite(event) and not opened.empty:
            valid_open = loading[(loading["epsilon"] >= event) & (loading["epsilon"] <= min(0.08, opened["eps"].max()))]
            analytical_theta = np.interp(valid_open["epsilon"], opened["eps"], opened["theta"])
            theta_error = analytical_theta - valid_open["tip_opening_y_norm_depth"].to_numpy(float)
            rows.append({
                "case": case,
                "quantity": "opening_theta_vs_FE_opening_over_depth",
                "epsilon_min": float(valid_open["epsilon"].min()),
                "epsilon_max": float(valid_open["epsilon"].max()),
                "rmse": float(np.sqrt(np.mean(theta_error**2))),
                "max_abs_error": float(np.max(np.abs(theta_error))),
            })
    result = pd.DataFrame(rows)
    result.to_csv(TAB / "analytical_FE_path_shape_metrics.csv", index=False)
    return result


def plot_fe_diagnostics(fe: dict[str, pd.DataFrame]) -> None:
    cases = [
        ("opening_favored_yplus05pctL", "A. Opening-favoured asymmetric pretilt", "#d95f02"),
        ("reverse_control_yplus05pctL", "B. Reverse-control asymmetric pretilt", "#1b9e77"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 6.8), sharex="col", constrained_layout=True)
    for col, (case, title, color) in enumerate(cases):
        frame = fe[case]
        loading = frame[frame["phase"] == "loading"]
        unloading = frame[frame["phase"] == "unloading"]
        axes[0, col].plot(loading["epsilon"], loading["reaction_compressive"], color=color, lw=2.2, label="loading")
        axes[0, col].plot(unloading["epsilon"], unloading["reaction_compressive"], color=color, lw=1.7, ls="--", label="unloading")
        axes[1, col].semilogy(frame["epsilon"], frame["KE_IE_ratio"].clip(lower=1.0e-9), color="black", lw=1.4)
        axes[1, col].axhline(0.05, color="#d7301f", ls=":", lw=1.0, label="5%")
        axes[0, col].set_title(title, color=color, fontweight="bold")
        axes[0, col].set_ylabel("compressive reaction")
        axes[1, col].set_ylabel("KE / IE")
        axes[1, col].set_xlabel(r"strain $\epsilon$")
        for ax in axes[:, col]:
            ax.grid(alpha=0.20)
            ax.legend(fontsize=8)
    fig.suptitle("FE force cycle and quasi-static energy audit", fontweight="bold")
    fig.savefig(FIG / "06_FE_force_and_quasistatic_audit.png", dpi=300)
    fig.savefig(FIG / "06_FE_force_and_quasistatic_audit.pdf")
    plt.close(fig)


def plot_stress_snapshots() -> bool:
    configs = [
        ("opening_favored", "opening_mesh", "Opening-favoured at maximum compression"),
        ("reverse_control", "reverse_mesh", "Reverse-control at maximum compression"),
    ]
    if any(not (RUNS / run / f"{prefix}_nodes.csv").exists() for run, prefix, _ in configs):
        return False
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 6.4), constrained_layout=True)
    for ax, (run, prefix, title) in zip(axes, configs):
        folder = RUNS / run
        nodes = pd.read_csv(folder / f"{prefix}_nodes.csv")
        elements = pd.read_csv(folder / f"{prefix}_elements.csv")
        stress = pd.read_csv(folder / f"{prefix}_stress.csv")
        frame_id = int(nodes["frame"].max())
        nframe = nodes[nodes["frame"] == frame_id].set_index("node")
        sframe = stress[stress["frame"] == frame_id].set_index("element")
        polygons = []
        values = []
        for _, element in elements.iterrows():
            labels = [int(element[column]) for column in ("n1", "n2", "n3", "n4") if pd.notna(element[column]) and int(element[column]) in nframe.index]
            if len(labels) < 3 or int(element["element"]) not in sframe.index:
                continue
            polygons.append(nframe.loc[labels, ["x", "y"]].to_numpy())
            values.append(float(sframe.loc[int(element["element"]), "mises"]))
        collection = PolyCollection(polygons, array=np.asarray(values), cmap="turbo", edgecolor="k", linewidth=0.12)
        ax.add_collection(collection)
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_xlabel("x (mm)")
        ax.grid(alpha=0.12)
        fig.colorbar(collection, ax=ax, shrink=0.75, label="S, Mises")
    axes[0].set_ylabel("y (mm)")
    fig.suptitle("Abaqus deformed meshes and Mises stress at peak compression", fontweight="bold")
    fig.savefig(FIG / "07_FE_deformed_stress_snapshots.png", dpi=330)
    fig.savefig(FIG / "07_FE_deformed_stress_snapshots.pdf")
    plt.close(fig)
    return True


def write_report(events: pd.DataFrame, comparison: pd.DataFrame, fe: dict[str, pd.DataFrame], stress_available: bool) -> None:
    opening_case = "opening_favored_yplus05pctL"
    reverse_case = "reverse_control_yplus05pctL"
    fe_open = event_value(events, opening_case, "epsilon_opening_gt_0.05")
    ana_open = event_value(events, opening_case, "analytical_closed_gtheta_zero_eps")
    abs_error = float(comparison.loc[comparison["case"] == opening_case, "absolute_error"].iloc[0])
    rel_error = float(comparison.loc[comparison["case"] == opening_case, "relative_error_percent"].iloc[0])
    reverse_max = event_value(events, reverse_case, "max_loading_opening_norm_depth")
    open_ke = event_value(events, opening_case, "max_KE_IE_after_frame10")
    reverse_ke = event_value(events, reverse_case, "max_KE_IE_after_frame10")
    open_affine_error = event_value(events, opening_case, "max_abs_mid_vertical_affine_error_mm")
    reverse_affine_error = event_value(events, reverse_case, "max_abs_mid_vertical_affine_error_mm")
    refined_path = pd.read_csv(AN_PATH)
    refined_open = refined_path[(refined_path["case"] == opening_case) & (refined_path["ok"] == True)]
    max_compression_eps = float(fe[opening_case].loc[fe[opening_case]["epsilon"].idxmax(), "epsilon"])
    nearest = refined_open.iloc[(refined_open["eps"] - max_compression_eps).abs().argmin()]
    predicted_vertical_redistribution_mm = 50.0 * float(nearest["v"])
    old = numeric(pd.read_csv(TAB / "symmetric_baseline_opening_favored_timeseries.csv"))
    old_loading = old[old["phase"] == "loading"]
    old_eps, _ = first_threshold(old_loading, "tip_opening_y_norm_depth", 0.05, above=True)
    shift = fe_open - old_eps if np.isfinite(fe_open) and np.isfinite(old_eps) else math.nan
    shape = pd.read_csv(TAB / "analytical_FE_path_shape_metrics.csv")
    open_x_rmse = float(shape[(shape["case"] == opening_case) & (shape["quantity"] == "reduced_coordinate_loading")]["rmse"].iloc[0])
    open_theta_rmse = float(shape[(shape["case"] == opening_case) & (shape["quantity"] == "opening_theta_vs_FE_opening_over_depth")]["rmse"].iloc[0])
    reverse_x_rmse = float(shape[(shape["case"] == reverse_case) & (shape["quantity"] == "reduced_coordinate_loading")]["rmse"].iloc[0])

    text = f"""# Asymmetric pretilted one-slit calibration, bifurcation map, and FE verification

## Outcome

The symmetric constant-width pretilt workflow has been reproduced with the kink and slit moved from `y=0` to `y=+5 mm` in the `L=100 mm` frame.  The new frame has lower/upper spans `55/45 mm`; the normal width remains `12.5 mm` on both segments.  All old material, slit, mesh, loading, and calibrated reduced-model stiffness parameters were retained.

The two-half reduced model predicts an opening-favoured unilateral event at

`epsilon_o = {ana_open:.8f}`.

The Abaqus developed-opening threshold `opening/slit_depth > 0.05` is

`epsilon_o_FE = {fe_open:.8f}`.

The absolute difference is `{abs_error:.8f}` and the relative difference is `{rel_error:.2f}%`.

For the reverse-control sign, the analytical reachable path remains closed and the maximum FE loading opening ratio is `{reverse_max:.6g}`.  This is a qualitative match if the value remains below `0.05`.

Across the loading path to `epsilon=0.08`, the reduced-coordinate RMSE is `{open_x_rmse:.6g}` for opening-favoured and `{reverse_x_rmse:.6g}` for reverse-control.  After developed opening, the RMSE between analytical `theta` and the FE opening/depth proxy is `{open_theta_rmse:.6g}`.  These amplitude errors are reported separately from the event match because the FE opening/depth proxy is not exactly the same generalized angle.

## What changed geometrically

- Total height: `L = 100 mm`.
- Constant normal width: `W = 12.5 mm`.
- Old kink/slit ordinate: `0 mm`.
- New kink/slit ordinate: `+5 mm = 0.05L`.
- Horizontal kink amplitude retained: `|x_k| = 50 tan(5 deg) = 4.37443 mm`.
- Local lower/upper centerline tilts are `4.54746 deg` and `5.55226 deg` because the spans are unequal.
- Slit depth, gap, rounded-tip radius: `0.60W`, `0.05 mm`, `1.25 mm`.

## Analytical extension

The old one-half energy cannot strictly distinguish a slit located above or below mid-height.  The present model reflects the upper half about the slit plane and averages the lower and upper elastic energies:

`Pi = 0.5(Pi_lower + Pi_upper) + 0.5*kappa_theta*theta^2`.

The normalized spans are `1.1` and `0.9`, and the axial terms use the physical `1/span` stiffness scaling.  At `kink_y=0`, the two terms become identical; a 480-point numerical reduction audit gives exactly zero maximum energy difference from the old verified one-half model.

The first diagnostic version prescribed affine vertical motion of the shifted kink.  FE showed that this assumption is too restrictive.  The strict asymmetric model therefore uses three active coordinates:

`q = [u, v, theta]`,

where `v` is the kink vertical redistribution relative to its affine material position.  Positive `v` lengthens the current lower span and shortens the current upper span while total end shortening stays prescribed.  Both `u` and `v` satisfy equilibrium on the closed branch; `theta` is released only after the unilateral reaction reaches zero.  This geometry-only refinement changes the predicted event without fitting any stiffness.

The retained calibrated coefficients are:

- `ks = 1`
- `lH = 0.1894283011561008`
- `kappa_alpha = 0.04366321288248944`
- `kappa_theta = 0.016070754369099924`

No stiffness was refitted before comparison with the new asymmetric FE geometry.

Unlike the perfectly symmetric calibration specimen, the pretilted asymmetric frame is an imperfect system: the pitchfork is unfolded, so a separate unbiased symmetric buckling event is no longer available to identify `kappa_alpha` independently.  Re-fitting all three stiffness parameters to this same pretilted run would therefore be under-identified and would turn the comparison into a self-fit.  The scientifically stricter calibration procedure is the one used here: inherit the independently identified symmetric coefficients, change only the relaxed asymmetric geometry, and use the two pretilt signs as transfer verification.

## Bifurcation and active-set result

The complete numerical root inventory contains closed and open equilibria before filtering.  Roots are marked afterward by:

- closed admissibility: `g_theta >= 0`;
- unilateral opening: `theta >= 0`;
- local stability: `lambda_min(H_active) > 0`.

The opening-favoured reachable path changes from closed to open near the event above.  The reverse-control atlas contains disconnected stable open roots at higher strain, but active-set continuation from the relaxed state never reaches them; its physical loading path stays closed.

## Abaqus verification

Both cases use dynamic-explicit cyclic compression to `U2=-8 mm` and back, frictionless hard self-contact, the same near-incompressible neo-Hookean material, and the same mesh sizes as the symmetric pretilt study.

- Opening-favoured max `KE/IE` after frame 10: `{open_ke:.6g}`.
- Reverse-control max `KE/IE` after frame 10: `{reverse_ke:.6g}`.
- Maximum absolute deviation of the kink vertical motion from the affine 55/45-span assumption: `{open_affine_error:.6g} mm` (opening-favoured), `{reverse_affine_error:.6g} mm` (reverse-control).
- Three-coordinate model prediction for the opening-favoured kink vertical redistribution near maximum compression: `{predicted_vertical_redistribution_mm:.6g} mm`.
- Old symmetric-pretilt FE developed-opening threshold: `{old_eps:.8f}`.
- New asymmetric-pretilt FE threshold shift: `{shift:+.8f}` strain.
- Deformed stress snapshots exported: `{stress_available}`.

## Deliverables

- `figures/01_asymmetric_geometry_and_width_audit.png`
- `figures/02_kink_position_sensitivity_free_vertical.png`
- `figures/03_asymmetric_bifurcation_root_atlas_free_vertical.png`
- `figures/04_active_set_criteria_free_vertical.png`
- `figures/05_asymmetric_analytical_vs_FE_matching.png`
- `figures/06_FE_force_and_quasistatic_audit.png`
- `figures/07_FE_deformed_stress_snapshots.png` when mesh/stress export is present
- `tables/all_equilibrium_roots_free_vertical.csv`
- `tables/active_set_continuation_paths_free_vertical.csv`
- `tables/asymmetric_FE_and_analytical_event_summary.csv`
- `tables/analytical_FE_matching_summary.csv`
- Abaqus builders, input files, ODBs, extractors, and timeseries under `runs/`
"""
    (ROOT / "RESULTS_SUMMARY.md").write_text(text, encoding="utf-8")


def main() -> None:
    missing = [str(path) for path in FE_FILES.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("missing FE timeseries: " + ", ".join(missing))
    fe = {case: numeric(pd.read_csv(path)) for case, path in FE_FILES.items()}
    paths = pd.read_csv(AN_PATH)
    summary = pd.read_csv(AN_SUMMARY)
    events, comparison = make_events(fe, summary)
    plot_matching(fe, paths, events)
    path_shape_metrics(fe, paths, events)
    plot_fe_diagnostics(fe)
    stress_available = plot_stress_snapshots()
    write_report(events, comparison, fe, stress_available)
    print(events.to_string(index=False))
    print(comparison.to_string(index=False))
    print("wrote", ROOT / "RESULTS_SUMMARY.md")


if __name__ == "__main__":
    main()
