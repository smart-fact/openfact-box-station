import unittest
from count import estimate


class CountTest(unittest.TestCase):
    def test_sample(self):
        self.assertEqual([estimate(n) for n in (0, 880, 904, 955, 960, 965, 966)],
                         [0, 11, None, 12, 12, 12, None])

    def test_reject_ambiguous_tolerance(self):
        for values in [(-1, 80, 5), (0, 0, 5), (80, 80, 40), (80, 80, -1)]:
            with self.assertRaises(ValueError):
                estimate(*values)
