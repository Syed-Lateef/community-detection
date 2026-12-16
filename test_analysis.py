import unittest
from analyse import analyse, load, cluster


class Network(unittest.TestCase):
    def test_bridge(self):
        # Two triangles with one link between them.
        parts, _ = cluster([(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (2, 3)])
        self.assertEqual([sorted(g) for g in parts], [[0, 1, 2], [3, 4, 5]])

    def test_modularity(self):
        edges = load()
        group, r = analyse(edges)
        self.assertEqual(len(group), 7624)
        self.assertEqual(len(edges), 27806)
        self.assertEqual(sum(group[a] == group[b] for a, b in edges), r["within"])
        self.assertEqual(
            sum(g["outside"] for g in r["groups"]), 2 * (len(edges) - r["within"])
        )
        q = sum(
            g["inside"] / len(edges)
            - ((2 * g["inside"] + g["outside"]) / (2 * len(edges))) ** 2
            for g in r["groups"]
        )
        self.assertAlmostEqual(q, r["trace"][-1][1], places=6)
        self.assertEqual((len(r["groups"]), r["within"]), (43, 26222))
        self.assertEqual(r["edges"], edges)
        self.assertEqual([node[0] for node in r["nodes"]], list(range(7624)))
        self.assertEqual(len(r["circles"]), 43)
        self.assertEqual(len(r["history"]), 7624 - 43)
        from collections import Counter
        import math

        degrees = Counter(i for edge in edges for i in edge)
        for u, g, d, x, y in r["nodes"]:
            self.assertEqual((g, d), (group[u], degrees[u]))
            cx, cy, radius = r["circles"][g]
            self.assertLess(math.hypot(x - cx, y - cy), radius)
        for i, (x, y, s) in enumerate(r["circles"]):
            for u, v, t in r["circles"][:i]:
                self.assertGreater(math.hypot(x - u, y - v), s + t)
        sizes = {k: 1 for k in group}
        internal = 0
        score = r["initial"]
        for a, b, x, y, ka, kb, joined, count, largest, q in r["history"]:
            self.assertEqual((sizes[a], sizes[b]), (x, y))
            self.assertEqual((degrees[a], degrees[b]), (ka, kb))
            sizes[a] += sizes.pop(b)
            degrees[a] += degrees.pop(b)
            internal += joined
            self.assertEqual(count, internal)
            gain = joined / len(edges) - ka * kb / (2 * len(edges) ** 2)
            self.assertGreater(gain, 0)
            score += gain
            self.assertAlmostEqual(q, score, places=8)
        self.assertEqual(internal, r["within"])
        self.assertEqual(
            sorted(sizes.values(), reverse=True), [g["size"] for g in r["groups"]]
        )
