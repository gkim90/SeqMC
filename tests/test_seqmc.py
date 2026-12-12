import unittest
from itertools import combinations
from example import first, second
from seqmc import Graph, seq_mc2sat


def project(edges, vertices, keep):
    """Independent vertex elimination for the small exhaustive test."""
    edges = set(edges)
    for v in sorted(vertices - keep):
        incident = {e for e in edges if v in e}
        neighbors = {x for e in incident for x in e if x != v}
        edges -= incident
        edges.update(combinations(sorted(neighbors), 2))
    return frozenset(edges)


class TestSeqMC(unittest.TestCase):
    def test_example(self):
        solutions = seq_mc2sat(first, second)
        self.assertEqual(len(solutions), 2)
        self.assertEqual(solutions, seq_mc2sat(second, first))
        for g in solutions:
            for target in (first, second):
                self.assertEqual(g.marginalize(target.nodes), target)

    def test_path_and_isolate(self):
        g = Graph("abcde", ["ab", "bc", "cd"])
        self.assertEqual(g.marginalize("ade"), Graph("ade", ["ad"]))
        self.assertEqual(g.marginalize([]), Graph([]))

    def test_nested(self):
        g = Graph([1, 2, 3], [(1, 2), (2, 3)])
        self.assertEqual(seq_mc2sat(g, g), [g])
        self.assertEqual(seq_mc2sat(Graph([]), g), [g])
        self.assertEqual(seq_mc2sat(g, Graph([1, 3], [(1, 3)])), [g])
        self.assertEqual(seq_mc2sat(g, Graph([1, 3])), [])
        self.assertEqual(seq_mc2sat(g, Graph(g.nodes)), [])

    def test_matrix(self):
        labels = [20, 100, 1]
        matrix = [[0, 0, 1], [0, 0, 0], [1, 0, 0]]
        g = Graph.from_matrix(labels, matrix)
        self.assertEqual(g.to_matrix(labels), matrix)
        self.assertEqual(g.edges, {(1, 20)})
        for invalid in ([[0, 1], [0, 0]], [[1]], [[0, 2], [2, 0]], [[0, 1]]):
            with self.assertRaises(ValueError):
                Graph.from_matrix(range(len(invalid)), invalid)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Graph("ab", ["aa"])
        with self.assertRaises(ValueError):
            Graph("ab", ["ac"])
        with self.assertRaises(TypeError):
            seq_mc2sat(Graph([1]), Graph(["a"]))

    def test_disjoint_three_by_three(self):
        # Classify all 32,768 graphs by their two projections and compare
        # with the solver on every pair of disjoint three-vertex graphs.
        a, b = frozenset(range(3)), frozenset(range(3, 6))
        vertices = a | b
        edges = list(combinations(sorted(vertices), 2))
        table = []
        for mask in range(1 << len(edges)):
            e = {edge for i, edge in enumerate(edges) if mask & (1 << i)}
            table.append((project(e, vertices, a), project(e, vertices, b)))
        maximal = {}
        for mask, pair in enumerate(table):
            if all(mask & (1 << i) or table[mask | (1 << i)] != pair
                   for i in range(len(edges))):
                g = Graph(vertices, (e for i, e in enumerate(edges) if mask & (1 << i)))
                maximal.setdefault(pair, set()).add(g)
        self.assertEqual(len(maximal), 64)
        for (f, h), wanted in maximal.items():
            self.assertEqual(set(seq_mc2sat(Graph(a, f), Graph(b, h))), wanted)


if __name__ == "__main__":
    unittest.main()
