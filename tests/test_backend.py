import random
import unittest
from itertools import combinations

from seqmc import Graph, seq_mc2sat
from seqmc import _native


class BackendTests(unittest.TestCase):
    def test_masks_and_fallback(self):
        for n in (1, 2, 32, 63, 64, 65):
            g = Graph(range(n), [(i, i+1) for i in range(n-1)])
            a = g.marginalize(range(n-1))
            b = g.marginalize(range(1,n))
            self.assertEqual(seq_mc2sat(a,b), seq_mc2sat(a,b,backend="python"))
            if n > 64:
                with self.assertRaises(ValueError):
                    seq_mc2sat(a,b,backend="cpp")
        self.assertEqual(seq_mc2sat(Graph([]), Graph([])), [Graph([])])

    def test_options(self):
        a = Graph("ab")
        for kw in ({"workers": 0}, {"workers": 65}, {"workers": True}, {"backend": "bad"}):
            with self.assertRaises(ValueError):
                seq_mc2sat(a, a, **kw)
        with self.assertRaises(ValueError):
            _native.solve(1, [2], 1, [0], 1)

    def test_random_projections(self):
        rng = random.Random(2981)
        for n in range(5, 12):
            for i in range(12):
                g = Graph(range(n), (e for e in combinations(range(n), 2)
                                     if rng.random() < (i % 4 + 1)/7))
                a = g.marginalize(range(n-3))
                b = g.marginalize(range(2,n))
                expected = seq_mc2sat(a,b,backend="python")
                self.assertEqual(seq_mc2sat(a,b,backend="cpp"), expected)
                self.assertEqual(seq_mc2sat(b,a,workers=3), expected)
