"""Publication close-up centred on the deformed slit lips at max compression."""

from pathlib import Path
import math

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patheffects as path_effects
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
SOURCE = Path(r"C:\Users\Dell\Documents\Codex\2026-07-17\nature-level\outputs\slit_upward_nonopening_transition_20260717")

CASES = (
    ("yplus2250", "SA_asym_pretilt_cw_cyclic_kinkleft_yplus2250", 22.5,
     "mouth flares slightly; tip remains closed"),
    ("yplus2450", "SA_asym_pretilt_cw_cyclic_kinkleft_yplus2450", 24.5,
     "all straight-lip pairs remain closed"),
)

CMAP = LinearSegmentedColormap.from_list(
    "midnight_sage_gold",
    ["#101B3D", "#244F78", "#3D7F98", "#65A9A3", "#BCD4AF", "#EAC16A"],
    N=256,
)

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 15,
    "axes.labelsize": 16,
    "axes.labelweight": "bold",
    "axes.titlesize": 17,
    "axes.titleweight": "bold",
    "axes.linewidth": 1.35,
    "xtick.labelsize": 14,
    "ytick.labelsize": 14,
    "pdf.fonttype": 42,
})


datasets = []
all_stress = []
for tag, job, yk, outcome in CASES:
    run = SOURCE / "runs" / tag / "kink_left"
    nodes = pd.read_csv(run / f"{tag}_max_nodes.csv")
    elements = pd.read_csv(run / f"{tag}_max_elements.csv")
    stress = pd.read_csv(run / f"{tag}_max_stress.csv")
    lips = pd.read_csv(run / f"{job}_straight_lip_nodes.csv")
    max_frame = int(nodes.frame.iloc[0])
    lips = lips[lips.frame == max_frame].sort_values("pair_index")
    datasets.append((nodes, elements, stress, lips, yk, outcome))
    all_stress.extend(stress.mises.dropna().tolist())

vmax = float(np.nanpercentile(all_stress, 99.0))
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.1), constrained_layout=True)
colorbar_source = None

for col, (nodes, elements, stress, lips, yk, outcome) in enumerate(datasets):
    ax = axes[col]
    nframe = nodes.set_index("node")
    sframe = stress.set_index("element")["mises"]
    polygons, values = [], []
    for element in elements.itertuples(index=False):
        labels = [int(value) for value in (element.n1, element.n2, element.n3, element.n4) if pd.notna(value)]
        if not all(label in nframe.index for label in labels):
            continue
        polygons.append([(nframe.loc[label, "x"], nframe.loc[label, "y"]) for label in labels])
        values.append(float(sframe.get(element.element, math.nan)))
    collection = PolyCollection(
        polygons, array=np.asarray(values), cmap=CMAP, edgecolors="0.22",
        linewidths=0.14, clim=(0.0, vmax),
    )
    ax.add_collection(collection)
    colorbar_source = collection

    lip_x = np.r_[lips.upper_x.to_numpy(float), lips.lower_x.to_numpy(float)]
    lip_y = np.r_[lips.upper_y.to_numpy(float), lips.lower_y.to_numpy(float)]
    ax.set_xlim(float(lip_x.min()) - 0.55, float(lip_x.max()) + 0.55)
    ax.set_ylim(float(lip_y.min()) - 0.45, float(lip_y.max()) + 0.45)
    ax.set_aspect("equal", adjustable="box")

    for xcol, ycol in (("upper_x", "upper_y"), ("lower_x", "lower_y")):
        line, = ax.plot(lips[xcol], lips[ycol], color="#111111", lw=1.55, zorder=6)
        line.set_path_effects([
            path_effects.Stroke(linewidth=4.0, foreground="white"),
            path_effects.Normal(),
        ])

    for idx, marker, label, dx, dy in (
        (0, "o", "mouth", -0.10, 0.18),
        (-1, "s", "tip", 0.08, 0.18),
    ):
        px = 0.5 * (float(lips.iloc[idx].upper_x) + float(lips.iloc[idx].lower_x))
        py = 0.5 * (float(lips.iloc[idx].upper_y) + float(lips.iloc[idx].lower_y))
        ax.scatter(px, py, s=54, marker=marker, facecolor="white", edgecolor="#111111",
                   linewidth=1.3, zorder=7)
        ax.text(px + dx, py + dy, label, fontsize=12, fontweight="bold", ha="center", zorder=8)

    short_outcome = "mouth flare; tip closed" if yk == 22.5 else "all lip pairs closed"
    ax.set_title(f"$y_k=+{yk:g}$ mm\n{short_outcome}", pad=9, fontsize=16)
    ax.set_xlabel("deformed x (mm)")
    ax.set_ylabel("deformed y (mm)")
    ax.tick_params(direction="out", width=1.25, length=5, top=True, right=True)
    ax.text(-0.10, 1.09, "ab"[col], transform=ax.transAxes,
            fontsize=22, fontweight="bold", va="top")

if colorbar_source is not None:
    cb = fig.colorbar(colorbar_source, ax=axes, shrink=0.92, pad=0.02)
    cb.set_label("Mises stress", fontweight="bold")

fig.suptitle(
    r"Objective Abaqus slit-lip geometry at maximum compression ($\varepsilon\approx0.08$)",
    fontsize=20, fontweight="bold",
)

png = FIG / "03_corrected_Abaqus_slit_centered_zoom.png"
pdf = FIG / "03_corrected_Abaqus_slit_centered_zoom.pdf"
fig.savefig(png, dpi=400, facecolor="white")
fig.savefig(pdf, facecolor="white")
print(png)
print(pdf)
