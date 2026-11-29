from __future__ import annotations

from pathlib import Path
import math

import numpy as np
import pandas as pd

from asymmetric_reduced_model import Params, closed_continuation_free_vertical


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "tables" / "coarse_kink_xy_snap_map.csv"
OUTPUT = ROOT / "tables" / "analytical_switch_horizon_audit_to_40pct.csv"

EPS_FE = 0.08
EPS_EXTRAPOLATION = 0.40
N_STEPS = 201


def main() -> None:
    frame = pd.read_csv(SOURCE)
    rows: list[dict] = []

    for _, source in frame.iterrows():
        x_mm = float(source["physical_kink_x_mm"])
        y_mm = float(source["physical_kink_y_mm"])
        centered_reference = abs(x_mm) < 1.0e-12
        prior_switch = float(source["analytical_active_set_switch_epsilon"])

        # Reuse already resolved switches. Only points without a switch in
        # the 8% study need the expensive extension to 40% compression.
        if centered_reference:
            switch = math.nan
            last_ok = math.nan
            audit_source = "excluded_centered_reference"
        elif np.isfinite(prior_switch):
            switch = prior_switch
            last_ok = EPS_FE
            audit_source = "reused_8pct_continuation"
        else:
            params = Params(lx=-x_mm / 50.0, kink_y_ratio=y_mm / 100.0)
            case = f"horizon40_x{x_mm:+06.2f}_y{y_mm:+06.2f}"
            extended, summary = closed_continuation_free_vertical(
                case,
                params,
                eps_max=EPS_EXTRAPOLATION,
                n=N_STEPS,
            )
            valid = extended[extended["ok"].fillna(False).astype(bool)]
            switch = float(summary["switch_eps_closed_gtheta"])
            last_ok = float(valid.iloc[-1]["eps"]) if not valid.empty else math.nan
            audit_source = "extended_reduced_model_to_40pct"

        if centered_reference:
            horizon_class = "centered_reference_unclassified"
        elif np.isfinite(switch) and switch <= EPS_FE:
            horizon_class = "release_within_FE_window_le_0p08"
        elif np.isfinite(switch) and switch <= EPS_EXTRAPOLATION:
            horizon_class = "release_only_in_analytical_extrapolation_0p08_to_0p40"
        else:
            horizon_class = "no_analytical_release_found_through_0p40"

        rows.append(
            {
                "physical_kink_x_mm": x_mm,
                "physical_kink_y_mm": y_mm,
                "equivalent_signed_pretilt_deg": math.degrees(math.atan2(x_mm, 50.0)),
                "analytical_switch_epsilon": switch,
                "FE_validated_horizon": EPS_FE,
                "analytical_extrapolation_horizon": EPS_EXTRAPOLATION,
                "extended_continuation_last_ok_epsilon": last_ok,
                "horizon_class": horizon_class,
                "audit_source": audit_source,
                "warning": "epsilon>0.08 is reduced-model extrapolation without Abaqus validation",
            }
        )

        print(
            f"x={x_mm:+5.1f} y={y_mm:+5.1f} "
            f"switch={switch if np.isfinite(switch) else float('nan'):.6f} "
            f"{horizon_class}",
            flush=True,
        )

    result = pd.DataFrame(rows)
    result.to_csv(OUTPUT, index=False)
    print("\nClass counts:")
    print(result.groupby("horizon_class").size().to_string())
    print(f"\nWrote {OUTPUT}")


if __name__ == "__main__":
    main()
