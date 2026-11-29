from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def parse_nodes(path: Path) -> dict[int, tuple[float, float]]:
    nodes = {}
    active = False
    with path.open("r", encoding="latin1") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            if text.startswith("*"):
                active = text.lower().startswith("*node")
                continue
            if active:
                parts = [part.strip() for part in text.split(",")]
                if len(parts) >= 3:
                    try:
                        nodes[int(parts[0])] = (float(parts[1]), float(parts[2]))
                    except ValueError:
                        pass
    return nodes


def parse_sets(path: Path) -> dict[str, list[int]]:
    sets: dict[str, list[int]] = {}
    current = None
    active = False
    with path.open("r", encoding="latin1") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            if text.startswith("*"):
                active = text.lower().startswith("*nset")
                current = None
                if active:
                    for token in text.split(","):
                        token = token.strip()
                        if token.lower().startswith("nset="):
                            current = token.split("=", 1)[1]
                            sets.setdefault(current, [])
                continue
            if active and current:
                for part in text.split(","):
                    try:
                        sets[current].append(int(part.strip()))
                    except ValueError:
                        pass
    return sets


def main() -> None:
    inp = Path(sys.argv[1])
    figure = Path(sys.argv[2])
    table = Path(sys.argv[3])
    nodes = parse_nodes(inp)
    sets = parse_sets(inp)
    colors = {
        "SET_TOP": "#0072B2",
        "SET_BOTTOM": "#000000",
        "SLIT_1_UPPER_LIP": "#D55E00",
        "SLIT_1_LOWER_LIP": "#E69F00",
        "SLIT_1_TIP_WALL": "#009E73",
        "SLIT_1_MOUTH_EDGE": "#CC79A7",
        "SET_MIDPOINT_MARKER": "#984EA3",
    }
    rows = []
    fig, ax = plt.subplots(figsize=(5.2, 8.5), constrained_layout=True)
    ax.scatter([point[0] for point in nodes.values()], [point[1] for point in nodes.values()], s=2, color="0.76", label="all nodes")
    for name, color in colors.items():
        labels = sets.get(name, [])
        points = [nodes[label] for label in labels if label in nodes]
        if points:
            ax.scatter([point[0] for point in points], [point[1] for point in points], s=10, color=color, label=f"{name} ({len(points)})")
            rows.append({
                "set": name,
                "node_count": len(points),
                "xmin": min(point[0] for point in points),
                "xmax": max(point[0] for point in points),
                "ymin": min(point[1] for point in points),
                "ymax": max(point[1] for point in points),
            })
    ax.axhline(5.0, color="#d7301f", ls=":", lw=1.1, label="target kink/slit y=+5 mm")
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("Asymmetric constant-width Abaqus mesh audit from INP")
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")
    ax.grid(alpha=0.18)
    ax.legend(fontsize=7, loc="upper right")
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=280)
    fig.savefig(figure.with_suffix(".pdf"))
    plt.close(fig)
    pd.DataFrame(rows).to_csv(table, index=False)
    print(figure)
    print(table)


if __name__ == "__main__":
    main()
