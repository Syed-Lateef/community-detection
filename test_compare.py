"""Validate both algorithms and independently rescore published partitions."""

import csv, json, unittest
from compare import (
    OUT,
    networks,
    project,
    betweenness,
    modularity,
    components,
    divisive,
    louvain,
)


class Comparisons(unittest.TestCase):
    def test_two_triangles(self):
        edges = [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4), (3, 5), (4, 5)]
        self.assertEqual(betweenness(6, edges)[3], 9)
        levels, best, cuts, _ = divisive(6, edges)
        self.assertEqual(cuts[0][:2], (2, 3))
        self.assertEqual(levels[best][1], [0, 0, 0, 3, 3, 3])
        self.assertAlmostEqual(levels[best][2], 5 / 14)
        self.assertEqual(louvain(6, edges)[-1][1], levels[best][1])

    def test_tied_routes_and_isolates(self):
        edges = [(0, 1), (0, 3), (1, 2), (2, 3)]
        self.assertEqual(betweenness(5, edges), [2] * 4)
        self.assertEqual(components(5, edges), [0, 0, 0, 0, 4])
        self.assertEqual(project([(9, 3), (3, 9), (5, 5)]), ([3, 9], [(0, 1)]))

    def test_exports(self):
        exported = json.loads((OUT / "comparison.json").read_text())
        for (name, raw), info in zip(networks(), exported):
            nodes, edges = project(raw)
            lookup = {u: i for i, u in enumerate(nodes)}
            with (OUT / (name + "-members.csv")).open() as f:
                members = list(csv.DictReader(f))
            self.assertEqual([int(row["node"]) for row in members], nodes)
            with (OUT / (name + "-cuts.csv")).open() as f:
                cuts = [
                    (lookup[int(r["from"])], lookup[int(r["to"])])
                    for r in csv.DictReader(f)
                ]
            self.assertEqual(len(set(cuts)), info["cuts"])
            self.assertTrue(set(cuts) <= set(edges))
            moves = louvain(len(nodes), edges)
            for j, stage in enumerate(info["gn"] + info["louvain"]):
                step = stage["label"]
                key = f"cut_{step}" if isinstance(step, int) else step
                labels = [lookup[int(r[key])] for r in members]
                self.assertEqual(len(set(labels)), stage["groups"])
                self.assertAlmostEqual(modularity(edges, labels), stage["q"], places=6)
                if isinstance(step, int):
                    remaining = set(edges) - set(cuts[:step])
                    self.assertEqual(components(len(nodes), remaining), labels)
                else:
                    self.assertEqual(labels, moves[j - len(info["gn"])][1])
                self.assertTrue(
                    all(x <= i and labels[x] == x for i, x in enumerate(labels))
                )
            self.assertEqual(
                info["gn"][info["best"]]["q"], max(r["q"] for r in info["gn"])
            )
