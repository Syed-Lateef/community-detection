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
        self.assertTrue(set(r["edges"]) <= set(edges))
        self.assertEqual(len(r["nodes"]), 256)
