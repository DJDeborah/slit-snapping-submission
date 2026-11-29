from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

TILT_SWEEP = WORK / "tilt_sweep_continuation_paths_20260723.csv"

BASE_ROOT = Path(
    r"H:\OneDriveTemp\D2\Research\slides5\2026-6-23 rep-tilted calibration"
    r"\pretilt_step45_constant_width_abaqus"
)
BASE_CONT = Path(
    r"H:\OneDriveTemp\D2\Research\slides5\2026-6-23 rep-tilted calibration"
    r"\correct_constant_width_pretilt_v4_2026_06_23 !\data"
    r"\active_set_continuation_paths.csv"
)
BASE_SUMMARY = Path(
    r"H:\OneDriveTemp\D2\Research\slides5\2026-6-23 rep-tilted calibration"
    r"\correct_constant_width_pretilt_v4_2026_06_23 !\data"
    r"\active_set_continuation_summary.csv"
)
BASE_EVENTS = BASE_ROOT / "output" / "v4_left_right_active_continuation_event_summary.csv"
BASE_FE_OPEN = (
    BASE_ROOT
    / "runs"
    / "A_left5_cw_topU1fixed_eps07"
    / "SA_pretilt_left5_constant_width_no_indenter_cyclic_v4_constant_width_eps07_timeseries.csv"
)
BASE_FE_CONTROL = (
    BASE_ROOT
    / "runs"
    / "B_right5_cw_topU1fixed_eps07"
    / "SA_pretilt_right5_cw_cyclic_v4_right5_eps07_timeseries.csv"
)

SHIFT_ROOT = Path(
    r"C:\Users\Dell\Documents\Codex\2026-07-17\nature-level\outputs"
    r"\asymmetric_pretilted_one_slit_calibration_20260717"
)
SHIFT_CONT = SHIFT_ROOT / "tables" / "active_set_continuation_paths_free_vertical.csv"
SHIFT_EVENTS = SHIFT_ROOT / "tables" / "asymmetric_FE_and_analytical_event_summary.csv"
SHIFT_FE_OPEN = (
    SHIFT_ROOT
    / "runs"
    / "opening_favored"
    / "SA_asym_pretilt_cw_cyclic_opening_yplus05_timeseries.csv"
)

COLORS = {
    "closed": "#5E3C99",
    "open": "#16866F",
    "fe": "#111111",
    "event_fe": "#D55E00",
    "event_model": "#5E3C99",
    "neutral": "#555555",
    "plus5": "#0072B2",
    "plus10": "#D55E00",
    "reverse": "#6A9FCA",
    "grid": "#D8D8D8",
    "zero": "#8A8A8A",
}

CASE_LABELS = {
    "mid_reference_phi_0deg": r"$0^\circ$",
    "right_relaxed_lx_positive_phi_plus5deg": r"$+5^\circ$",
    "left_relaxed_lx_negative_phi_minus5deg": r"$-5^\circ$",
    "right_relaxed_lx_positive_phi_plus10deg": r"$+10^\circ$",
    "left_relaxed_lx_negative_phi_minus10deg": r"$-10^\circ$",
}


def read_numeric(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    text_columns = {"phase", "case", "branch", "quantity", "frame"}
    for column in frame.columns:
        if column not in text_columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def valid_path(frame: pd.DataFrame, case: str, branch: str | None = None) -> pd.DataFrame:
    selected = frame.loc[frame["case"].eq(case)].copy()
    if branch is not None:
        selected = selected.loc[selected["branch"].eq(branch)]
    if "ok" in selected.columns:
        selected = selected.loc[selected["ok"].astype(str).str.lower().eq("true")]
    return selected.sort_values("eps")


def loading_parts(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    loading = frame.loc[frame["phase"].eq("loading")].sort_values("epsilon").copy()
    unloading = frame.loc[frame["phase"].eq("unloading")].sort_values("epsilon").copy()
    return loading, unloading


def reduced_x(frame: pd.DataFrame) -> pd.Series:
    x0 = float(frame["mouth_mid_x"].iloc[0])
    return -(frame["mouth_mid_x"] - x0) / 50.0


def event_value(events: pd.DataFrame, case: str, quantity: str) -> float:
    match = events.loc[events["case"].eq(case) & events["quantity"].eq(quantity), "value"]
    if match.empty:
        return np.nan
    return float(pd.to_numeric(match, errors="coerce").iloc[0])


def summary_value(summary: pd.DataFrame, case: str, column: str) -> float:
    match = summary.loc[summary["case"].eq(case), column]
    if match.empty:
        return np.nan
    return float(pd.to_numeric(match, errors="coerce").iloc[0])


def style_axis(ax: plt.Axes, *, xlabel: bool = False) -> None:
    ax.set_xlim(-0.001, 0.081)
    ax.set_xticks([0.00, 0.02, 0.04, 0.06, 0.08])
    ax.grid(True, color=COLORS["grid"], linewidth=0.55, alpha=0.55)
    ax.axhline(0.0, color=COLORS["zero"], linewidth=0.55, zorder=0)
    ax.tick_params(direction="out", length=3.0, width=0.75)
    if xlabel:
        ax.set_xlabel(r"compressive strain $\varepsilon$")


def panel_title(ax: plt.Axes, letter: str, title: str) -> None:
    ax.text(
        0.0,
        1.025,
        f"({letter})  {title}",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=8.8,
        fontweight="bold",
    )


def event_line(ax: plt.Axes, x: float, color: str, linestyle: str) -> None:
    if np.isfinite(x):
        ax.axvline(x, color=color, linestyle=linestyle, linewidth=1.15, zorder=1)


def source_curve(
    panel: str,
    case: str,
    source: str,
    branch: str,
    epsilon: pd.Series,
    value: pd.Series,
    quantity: str,
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "panel": panel,
            "case": case,
            "source": source,
            "branch": branch,
            "epsilon": pd.to_numeric(epsilon, errors="coerce"),
            "value": pd.to_numeric(value, errors="coerce"),
            "quantity": quantity,
        }
    ).dropna(subset=["epsilon", "value"])


def build_figure() -> tuple[pd.DataFrame, pd.DataFrame]:
    tilt = read_numeric(TILT_SWEEP)
    base_paths = read_numeric(BASE_CONT)
    base_summary = read_numeric(BASE_SUMMARY)
    base_events = read_numeric(BASE_EVENTS)
    base_open = read_numeric(BASE_FE_OPEN)
    base_control = read_numeric(BASE_FE_CONTROL)
    base_open["x_FE"] = reduced_x(base_open)
    base_control["x_FE"] = reduced_x(base_control)

    shift_paths = read_numeric(SHIFT_CONT)
    shift_events = read_numeric(SHIFT_EVENTS)
    shift_open = read_numeric(SHIFT_FE_OPEN)
    shift_open["x_FE"] = reduced_x(shift_open)

    base_closed = valid_path(base_paths, "center_shift_positive_right5", "closed")
    base_open_path = valid_path(base_paths, "center_shift_positive_right5", "open")
    base_control_path = valid_path(base_paths, "center_shift_negative_left5", "closed")
    shift_closed = valid_path(shift_paths, "opening_favored_yplus05pctL", "closed")
    shift_open_path = valid_path(shift_paths, "opening_favored_yplus05pctL", "open")

    base_load, base_unload = loading_parts(base_open)
    control_load, control_unload = loading_parts(base_control)
    shift_load, shift_unload = loading_parts(shift_open)

    eps_base_fe = event_value(
        base_events,
        "A_left5_opening_favored",
        "epsilon_o_loading_opening_gt_0.05",
    )
    eps_base_model = event_value(
        base_events,
        "A_left5_opening_favored",
        "analytical_closed_gtheta_zero_eps",
    )
    eps_center_model = summary_value(base_summary, "mid_lx0", "switch_eps_closed_gtheta")
    eps_shift_fe = event_value(
        shift_events,
        "opening_favored_yplus05pctL",
        "epsilon_opening_gt_0.05",
    )
    eps_shift_model = event_value(
        shift_events,
        "opening_favored_yplus05pctL",
        "analytical_closed_gtheta_zero_eps",
    )

    err_base = 100.0 * abs(eps_base_model - eps_base_fe) / eps_base_fe
    err_shift = 100.0 * abs(eps_shift_model - eps_shift_fe) / eps_shift_fe
    max_control_gap = float(control_load["tip_opening_y_norm_depth"].max())
    control_exponent = int(np.floor(np.log10(max_control_gap)))
    control_mantissa = max_control_gap / (10.0**control_exponent)

    plt.rcParams.update(
        {
            "font.family": "Arial",
            "mathtext.fontset": "stixsans",
            "font.size": 8.2,
            "axes.labelsize": 8.4,
            "xtick.labelsize": 7.4,
            "ytick.labelsize": 7.4,
            "legend.fontsize": 7.0,
            "axes.linewidth": 0.8,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )

    fig, axes = plt.subplots(2, 2, figsize=(7.48, 5.65), constrained_layout=False)
    fig.subplots_adjust(left=0.09, right=0.985, bottom=0.095, top=0.965, wspace=0.30, hspace=0.34)

    curves: list[pd.DataFrame] = []

    # Panel a: the analytical transfer across signed pretilt.
    ax = axes[0, 0]
    sweep_styles = [
        ("right_relaxed_lx_positive_phi_plus10deg", COLORS["plus10"], "-", 1.8, r"$+10^\circ$"),
        ("right_relaxed_lx_positive_phi_plus5deg", COLORS["plus5"], "-", 1.9, r"$+5^\circ$"),
        ("mid_reference_phi_0deg", COLORS["neutral"], "-", 1.65, r"$0^\circ$"),
    ]
    for case, color, linestyle, linewidth, label in sweep_styles:
        data = tilt.loc[tilt["case"].eq(case) & tilt["eps"].le(0.08)].sort_values("eps")
        ax.plot(data["eps"], data["theta"], color=color, ls=linestyle, lw=linewidth, label=label)
        curves.append(
            source_curve(
                "a",
                CASE_LABELS[case],
                "analytical",
                "reachable path",
                data["eps"],
                data["theta"],
                "total opening angle Theta",
            )
        )

    reverse_case = "left_relaxed_lx_negative_phi_minus5deg"
    reverse_data = tilt.loc[
        tilt["case"].eq(reverse_case) & tilt["eps"].le(0.08)
    ].sort_values("eps")
    ax.plot(
        reverse_data["eps"],
        reverse_data["theta"],
        color=COLORS["reverse"],
        ls="--",
        lw=1.8,
        label=r"$-5^\circ,-10^\circ$",
    )
    for case in [
        "left_relaxed_lx_negative_phi_minus5deg",
        "left_relaxed_lx_negative_phi_minus10deg",
    ]:
        data = tilt.loc[tilt["case"].eq(case) & tilt["eps"].le(0.08)].sort_values("eps")
        curves.append(
            source_curve(
                "a",
                CASE_LABELS[case],
                "analytical",
                "reachable path",
                data["eps"],
                data["theta"],
                "total opening angle Theta",
            )
        )
    event_line(ax, eps_base_model, COLORS["plus5"], ":")
    event_line(ax, eps_center_model, COLORS["neutral"], ":")
    ax.set_ylim(-0.012, 0.405)
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax.set_ylabel(r"total opening angle $\Theta$")
    style_axis(ax)
    panel_title(ax, "a", "Signed pretilt selects the reachable path")
    ax.legend(
        loc="upper left",
        frameon=False,
        ncol=2,
        columnspacing=0.9,
        handlelength=2.2,
        borderaxespad=0.25,
    )
    ax.text(
        0.078,
        0.018,
        r"reverse pretilt: $\Theta=0$",
        ha="right",
        va="bottom",
        fontsize=7.1,
        color="#456F91",
    )

    # Panel b: baseline opening-favored validation.
    ax = axes[0, 1]
    ax.plot(base_closed["eps"], base_closed["x"], color=COLORS["closed"], lw=1.75, label="analytical closed")
    ax.plot(base_open_path["eps"], base_open_path["x"], color=COLORS["open"], lw=1.75, label="analytical open")
    ax.plot(base_load["epsilon"], base_load["x_FE"], color=COLORS["fe"], lw=1.9, label="Abaqus loading")
    ax.plot(base_unload["epsilon"], base_unload["x_FE"], color=COLORS["fe"], lw=1.4, ls="--", label="Abaqus unloading")
    event_line(ax, eps_base_fe, COLORS["event_fe"], "--")
    event_line(ax, eps_base_model, COLORS["event_model"], ":")
    ax.set_ylim(-0.012, 0.335)
    ax.set_ylabel(r"reduced coordinate $x$")
    style_axis(ax)
    panel_title(ax, "b", r"Opening-favored pretilt, $+5^\circ$")
    ax.legend(
        loc="upper left",
        frameon=False,
        ncol=2,
        columnspacing=0.8,
        handlelength=2.1,
        borderaxespad=0.25,
    )
    ax.text(
        0.98,
        0.04,
        rf"event-strain difference: {err_base:.2f}%",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.2,
    )
    curves.extend(
        [
            source_curve("b", "+5 deg baseline", "analytical", "closed", base_closed["eps"], base_closed["x"], "reduced coordinate x"),
            source_curve("b", "+5 deg baseline", "analytical", "open", base_open_path["eps"], base_open_path["x"], "reduced coordinate x"),
            source_curve("b", "+5 deg baseline", "Abaqus", "loading", base_load["epsilon"], base_load["x_FE"], "reduced coordinate x"),
            source_curve("b", "+5 deg baseline", "Abaqus", "unloading", base_unload["epsilon"], base_unload["x_FE"], "reduced coordinate x"),
        ]
    )

    # Panel c: reverse-pretilt control.
    ax = axes[1, 0]
    ax.plot(base_control_path["eps"], base_control_path["x"], color=COLORS["closed"], lw=1.75)
    ax.plot(control_load["epsilon"], control_load["x_FE"], color=COLORS["fe"], lw=1.9)
    ax.plot(control_unload["epsilon"], control_unload["x_FE"], color=COLORS["fe"], lw=1.4, ls="--")
    ax.set_ylim(-0.245, 0.012)
    ax.set_yticks([0.00, -0.05, -0.10, -0.15, -0.20])
    ax.set_ylabel(r"reduced coordinate $x$")
    style_axis(ax, xlabel=True)
    panel_title(ax, "c", r"Reverse-pretilt control, $-5^\circ$")
    ax.text(
        0.03,
        0.10,
        rf"max. $\Delta y_{{\mathrm{{tip}}}}/D={control_mantissa:.1f}\times10^{{{control_exponent}}}$",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=7.3,
    )
    curves.extend(
        [
            source_curve("c", "-5 deg control", "analytical", "closed", base_control_path["eps"], base_control_path["x"], "reduced coordinate x"),
            source_curve("c", "-5 deg control", "Abaqus", "loading", control_load["epsilon"], control_load["x_FE"], "reduced coordinate x"),
            source_curve("c", "-5 deg control", "Abaqus", "unloading", control_unload["epsilon"], control_unload["x_FE"], "reduced coordinate x"),
        ]
    )

    # Panel d: transfer after shifting the slit.
    ax = axes[1, 1]
    ax.plot(shift_closed["eps"], shift_closed["u"], color=COLORS["closed"], lw=1.75)
    ax.plot(shift_open_path["eps"], shift_open_path["u"], color=COLORS["open"], lw=1.75)
    ax.plot(shift_load["epsilon"], shift_load["x_FE"], color=COLORS["fe"], lw=1.9)
    ax.plot(shift_unload["epsilon"], shift_unload["x_FE"], color=COLORS["fe"], lw=1.4, ls="--")
    event_line(ax, eps_shift_fe, COLORS["event_fe"], "--")
    event_line(ax, eps_shift_model, COLORS["event_model"], ":")
    ax.set_ylim(-0.012, 0.31)
    ax.set_ylabel(r"reduced coordinate $x$")
    style_axis(ax, xlabel=True)
    panel_title(ax, "d", r"Shifted-slit transfer, $y_k=5$ mm")
    ax.text(
        0.98,
        0.04,
        rf"event-strain difference: {err_shift:.2f}%",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.2,
    )
    event_handles = [
        Line2D([0], [0], color=COLORS["event_fe"], lw=1.15, ls="--", label="Abaqus developed opening"),
        Line2D([0], [0], color=COLORS["event_model"], lw=1.15, ls=":", label="analytical contact release"),
    ]
    ax.legend(
        handles=event_handles,
        loc="upper left",
        frameon=False,
        handlelength=2.2,
        borderaxespad=0.25,
    )
    curves.extend(
        [
            source_curve("d", "shifted slit y=5 mm", "analytical", "closed", shift_closed["eps"], shift_closed["u"], "reduced coordinate x"),
            source_curve("d", "shifted slit y=5 mm", "analytical", "open", shift_open_path["eps"], shift_open_path["u"], "reduced coordinate x"),
            source_curve("d", "shifted slit y=5 mm", "Abaqus", "loading", shift_load["epsilon"], shift_load["x_FE"], "reduced coordinate x"),
            source_curve("d", "shifted slit y=5 mm", "Abaqus", "unloading", shift_unload["epsilon"], shift_unload["x_FE"], "reduced coordinate x"),
        ]
    )

    out_base = OUT / "jmps_calibration_pretilt_combined_20260723"
    fig.savefig(out_base.with_suffix(".png"), dpi=600, bbox_inches="tight", pad_inches=0.03)
    fig.savefig(out_base.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.03)
    fig.savefig(out_base.with_suffix(".svg"), bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)

    source_data = pd.concat(curves, ignore_index=True)
    event_data = pd.DataFrame(
        [
            {"panel": "a", "case": "+5 deg", "event": "analytical contact release", "epsilon": eps_base_model, "relative_difference_percent": np.nan},
            {"panel": "a", "case": "0 deg", "event": "analytical contact release", "epsilon": eps_center_model, "relative_difference_percent": np.nan},
            {"panel": "b", "case": "+5 deg baseline", "event": "Abaqus developed opening at 0.05D", "epsilon": eps_base_fe, "relative_difference_percent": err_base},
            {"panel": "b", "case": "+5 deg baseline", "event": "analytical contact release", "epsilon": eps_base_model, "relative_difference_percent": err_base},
            {"panel": "c", "case": "-5 deg control", "event": "maximum loading tip opening over depth", "epsilon": np.nan, "value": max_control_gap},
            {"panel": "d", "case": "shifted slit y=5 mm", "event": "Abaqus developed opening at 0.05D", "epsilon": eps_shift_fe, "relative_difference_percent": err_shift},
            {"panel": "d", "case": "shifted slit y=5 mm", "event": "analytical contact release", "epsilon": eps_shift_model, "relative_difference_percent": err_shift},
        ]
    )
    source_data.to_csv(OUT / "jmps_calibration_pretilt_combined_source_data_20260723.csv", index=False)
    event_data.to_csv(OUT / "jmps_calibration_pretilt_combined_events_20260723.csv", index=False)
    return source_data, event_data


def main() -> None:
    source_data, event_data = build_figure()
    print(f"wrote {len(source_data)} curve points and {len(event_data)} event records")
    print(OUT / "jmps_calibration_pretilt_combined_20260723.png")


if __name__ == "__main__":
    main()
