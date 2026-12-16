"""Render both figures from the same complete export as the portfolio."""

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle
from matplotlib.ticker import StrMethodFormatter

OUT = Path(__file__).resolve().parent / "results"
INK, MUTED = "#132e53", "#536b89"
PALETTE = [
    "#3856ca",
    "#008777",
    "#cc6b22",
    "#9042c5",
    "#d43f72",
    "#067eab",
    "#698b24",
    "#b2553c",
    "#465d9f",
    "#008684",
    "#9b4c7c",
]


def network(data):
    """Plot every listener and bundle only the links between groups."""
    fig, ax = plt.subplots(figsize=(13, 8.9), facecolor="#f7faff")
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.055, top=0.9)
    ax.set(aspect="equal", xlim=(-485, 460), ylim=(278, -305))
    ax.axis("off")
    fig.text(
        0.045,
        0.945,
        "43 communities in the LastFM network",
        fontsize=22,
        color=INK,
        weight="bold",
    )
    fig.text(
        0.045,
        0.908,
        "7,624 accounts   /   27,806 mutual follows   /   94.30% of links stay within a community",
        color=MUTED,
        fontsize=13,
    )
    circles, nodes = data["circles"], data["nodes"]
    # Thicker strokes indicate more actual mutual follows between the two groups.
    for a, b, w in data["links"]:
        ax.plot(
            *zip(circles[a][:2], circles[b][:2]),
            color="#738baa",
            alpha=0.29,
            lw=0.4 + math.sqrt(w) * 0.17,
            zorder=0
        )

    lines = [[] for _ in circles]
    for a, b in data["edges"]:
        if nodes[a][1] == nodes[b][1]:
            lines[nodes[a][1]].append((nodes[a][3:], nodes[b][3:]))

    for i, (cx, cy, radius) in enumerate(circles):
        color = PALETTE[i % len(PALETTE)]
        ax.add_patch(Circle((cx, cy), radius, color=color, alpha=0.065, lw=0))
        ax.add_collection(
            LineCollection(
                lines[i], colors=color, linewidths=0.31, alpha=0.085, zorder=1
            )
        )
        members = [row for row in nodes if row[1] == i]
        _, _, degree, x, y = zip(*members)
        ax.scatter(
            x,
            y,
            s=[3 + math.sqrt(d) * 1.45 for d in degree],
            c=color,
            linewidths=0.25,
            edgecolors="white",
            zorder=2,
        )
        offset = radius * (0.68 if radius >= 35 else 0.54)
        ax.text(
            cx - offset,
            cy - offset,
            str(i + 1),
            ha="center",
            va="center",
            color="white",
            fontsize=10 if radius >= 35 else 7,
            weight="bold",
            bbox=dict(boxstyle="circle,pad=0.32", fc=color, ec="white", lw=1),
            zorder=3,
        )

    fig.text(
        0.045,
        0.026,
        "Dot size shows the number of neighbours. Thicker lines between circles indicate more shared links.",
        color=MUTED,
        fontsize=12,
    )
    fig.savefig(OUT / "chart.png", dpi=150)
    plt.close(fig)


def progress(data):
    """Keep step zero and all subsequent merges on a shared horizontal scale."""
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(11, 7.4), facecolor="#f7faff")
    fig.subplots_adjust(left=0.10, right=0.88, top=0.84, bottom=0.11, hspace=0.55)
    fig.text(
        0.055,
        0.925,
        "How 7,624 groups became 43",
        weight="bold",
        fontsize=21,
        color=INK,
    )
    history = data["history"]
    for ax, (label, start, field, color) in zip(
        axes,
        [
            (
                "Modularity · extra share of links inside groups",
                data["initial"],
                -1,
                PALETTE[0],
            ),
            ("Links inside groups", 0, -3, PALETTE[1]),
            ("Accounts in the largest group", 1, -2, PALETTE[3]),
        ],
    ):
        series = [start] + [step[field] for step in history]
        ax.set_facecolor("none")
        ax.spines[:].set_visible(False)
        ax.set_xlim(0, len(history))
        ax.set_title(label, loc="left", color=INK, fontsize=12)
        ax.grid(axis="y", color="#dee7f2")
        ax.tick_params(length=0, colors=MUTED, pad=6)
        ax.axvline(4000, color=MUTED, lw=1, ls=":")
        ax.plot(series, lw=2.2, color=color)
        ax.scatter(
            [4000, len(history)],
            [series[4000], series[-1]],
            color=color,
            clip_on=False,
            zorder=3,
        )
        fmt = ".4f" if field == -1 else ","
        ax.annotate(
            format(series[-1], fmt),
            (len(history), series[-1]),
            xytext=(9, 0),
            textcoords="offset points",
            va="center",
            color=color,
            weight="bold",
        )
        if field != -1:
            ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    axes[-1].set_xticks([0, 2000, 4000, 6000, len(history)])
    axes[-1].xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    axes[-1].set_xlabel("Completed merges", color=MUTED, labelpad=8)
    fig.savefig(OUT / "progress.png", dpi=144)
    plt.close(fig)


if __name__ == "__main__":
    report = json.loads((OUT / "report.json").read_text())
    network(report)
    progress(report)
