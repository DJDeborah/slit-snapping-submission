from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "work" / "calibrated_tilted_half_angle_bifurcation_source.py"
OUTPUT = ROOT / "work" / "tilt_sweep_continuation_paths_20260723.csv"


def load_source():
    spec = importlib.util.spec_from_file_location("tilt_source", SOURCE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {SOURCE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> None:
    source = load_source()
    epsilon = np.linspace(0.0, 0.14, 281)
    paths = []
    for case, parameters in source.CASES:
        roots = source.solve_case(case, parameters, epsilon)
        path = source.continuation(roots, parameters).copy()
        path["case"] = case
        paths.append(path)

    combined = pd.concat(paths, ignore_index=True)
    combined.to_csv(OUTPUT, index=False)
    print(combined.groupby("case").size().to_string())
    print(OUTPUT)


if __name__ == "__main__":
    main()
