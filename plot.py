"""Redraw the README figure from the saved full-precision analysis."""

import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

out = Path(__file__).resolve().parent / "results"
r = json.loads((out / "report.json").read_text())
fig, ax = plt.subplots(figsize=(10.4, 5.7), layout="constrained")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.17)
ax.set_axisbelow(True)
colors = [
    "#4056cc",
    "#00917b",
    "#d47729",
    "#984fc4",
    "#d44f73",
    "#1384af",
    "#6c8c2f",
    "#ae5843",
]
centers = [
    (1.35, 3.6),
    (3.7, 4.55),
    (6.25, 4.32),
    (8.75, 3.65),
    (8.15, 1.28),
    (5.65, 1.22),
    (3.1, 1.12),
    (4.95, 2.86),
]
pos = {
    u: (centers[g][0] + x * 0.97, centers[g][1] + y * 0.97, g, d)
    for u, g, d, x, y in r["nodes"]
}
for u, v in r["edges"]:
    x, y, g, d = pos[u]
    a, b, h, _ = pos[v]
    ax.plot(
        [x, a],
        [y, b],
        color=colors[g] if g == h else "#43516c",
        alpha=0.17 if g == h else 0.34,
        lw=0.65,
        zorder=1,
    )
for x, y, g, d in pos.values():
    ax.scatter(
        x,
        y,
        s=13 + min(d, 200) * 0.65,
        color=colors[g],
        edgecolor="white",
        linewidth=0.7,
        zorder=2,
    )
ax.axis("off")
ax.set_aspect("equal")
ax.set_title(
    "LastFM Asia   /   32 most connected accounts in each of the eight largest communities"
)
ax.set_xlabel("Each line represents a mutual follow")
fig.savefig(out / "chart.png", dpi=160, bbox_inches="tight")
