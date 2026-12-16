"""Draw each component that splits. Untouched components are listed in the title."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analyse import OUT


def plot(results):
    for result in results:
        hierarchy(result)
        # Rebuild a binary tree in reverse. An old ID can persist in one child.
        roots = {}
        for cut, a, b, left, right in reversed(result["splits"]):
            roots[a] = (
                cut,
                roots.pop(a, ("leaf", a, left)),
                roots.pop(b, ("leaf", b, right)),
            )
        fig, ax = plt.subplots(
            figsize=(11, 4 + len(result["splits"]) * 0.32), layout="constrained"
        )
        last = result["cuts"]
        index = 0

        def draw(node, start):
            nonlocal index
            if node[0] == "leaf":
                y = index
                index += 1
                ax.text(
                    last * 1.02,
                    y,
                    f"#{node[1]}   ·   {node[2]:,}",
                    va="center",
                    fontsize=9,
                    color="#173453",
                )
                end = last
            else:
                end, left, right = node
                first = draw(left, end)
                second = draw(right, end)
                y = (first + second) / 2
                ax.plot([end, end], [first, second], color="#345fc3")
                ax.scatter([end], [y], s=13, color="#163877", zorder=3)
            ax.plot([start, end], [y, y], color="#345fc3")
            return y

        for root in roots.values():
            draw(root, 0)
        unchanged = result["gn"][0]["groups"] - len(roots)
        ax.set_title(
            f"{result['name']}   /   Girvan–Newman splits\n{unchanged} unchanged components omitted    ·    Branch labels show minimum ID and member count",
            loc="left",
            pad=18,
            color="#173453",
        )
        ax.set(
            xlabel="Edges removed, with shortest paths recalculated after each cut",
            yticks=[],
            xlim=(-0.01 * last, 1.24 * last),
        )
        ax.spines[:].set_visible(False)
        ax.grid(axis="x", alpha=0.18)
        fig.savefig(OUT / (result["name"] + "-tree.png"), dpi=150)
        plt.close(fig)


def hierarchy(result):
    """Compact Louvain merge tree. Each horizontal pixel represents a share of accounts."""
    import csv
    from itertools import groupby

    with (OUT / (result["name"] + "-members.csv")).open() as f:
        data = list(csv.DictReader(f))
    # Only completed levels nest. A node can still change groups after sweep one.
    keys = [stage["label"] for stage in result["louvain"][1:]][::-1]
    data.sort(key=lambda row: tuple(int(row[key]) for key in keys))
    fig, ax = plt.subplots(figsize=(9.5, 1.5 + 0.62 * len(keys)), layout="constrained")
    palette = ["#2353b4", "#0c827d", "#99501b", "#7c53aa", "#4074a0"]
    groups = []
    for y, key in enumerate(keys):
        blocks = [
            (int(g), len(list(group)))
            for g, group in groupby(data, key=lambda row: row[key])
        ]
        assert len(blocks) == len({g for g, size in blocks})
        groups.append(f"{key}   ·   {len(blocks)}")
        start = 0
        for i, (_, size) in enumerate(blocks):
            ax.add_patch(
                plt.Rectangle(
                    (start, y - 0.43),
                    size,
                    0.86,
                    facecolor=palette[i % len(palette)],
                    edgecolor="white",
                    lw=0.2,
                )
            )
            start += size
    ax.set(
        yticks=range(len(keys)),
        yticklabels=groups,
        ylim=(len(keys) - 0.5, -0.5),
        xticks=[],
        xlim=(0, len(data)),
    )
    ax.tick_params(length=0, labelcolor="#21426a")
    ax.spines[:].set_visible(False)
    ax.set_title(
        result["name"] + "   /   Louvain groups",
        loc="left",
        weight="bold",
        color="#173453",
    )
    ax.set_xlabel(
        "Read upwards. Width shows the number of accounts. Aligned blocks merge into the row above.",
        color="#21426a",
    )
    fig.savefig(OUT / (result["name"] + "-levels.png"), dpi=170)
    plt.close(fig)
