import unittest

from s219_measure import edge_windows


def obs(t, k):
    return [t / 1000, (t + 2) / 1000, k + 9, k]


class TestBounds(unittest.TestCase):
    def test_read_uncertainty(self):
        result = edge_windows([[obs(0, 0), obs(5, 1), obs(33, 1), obs(38, 2)]])
        for measured, expected in zip(
            result["bounds_ms"][0], (26, 33, 40), strict=True
        ):
            self.assertAlmostEqual(measured, expected)

    def test_no_interpolation(self):
        seq = [obs(0, 0), obs(5, 1), obs(100, 4), obs(135, 5), obs(169, 6)]
        result = edge_windows([seq, [obs(500, 15), obs(534, 16)]])
        self.assertEqual((result["intervals"], result["skips"]), (1, 1))

    def test_reset(self):
        with self.assertRaises(ValueError):
            edge_windows([[obs(0, 3), obs(5, 1)]])
