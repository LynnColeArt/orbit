import unittest
from itertools import combinations

from orbit import packing


class PackingTests(unittest.TestCase):
    def test_descartes_tree(self):
        levels = list(packing(5, 1e6, .37))
        self.assertEqual(list(map(len, levels)), [3, 2, 6, 18, 54, 162])
        circles = [c for level in levels for c in level]
        for a, b in combinations(circles, 2):
            gap = abs(a.center - b.center) - abs(1/a.bend + 1/b.bend)
            if a.bend < 0:
                self.assertLessEqual(gap, 1e-12)
            else:
                self.assertGreaterEqual(gap, -1e-12)

    def test_cutoff(self):
        for level in packing(10, 200, 0):
            for circle in level:
                self.assertGreaterEqual(200 / abs(circle.bend), 1.6)
