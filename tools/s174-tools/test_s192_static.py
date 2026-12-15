import unittest

import numpy as np

from s192_static import scan


class StaticTests(unittest.TestCase):
    def test_separate_band_transient_and_tail(self):
        base = np.full((2560, 8), 110, dtype=np.uint8)
        band = base.copy()
        band[-11:] = 0
        jump = base.copy()
        jump[700:1000] = 200
        r = scan([base]*12 + [jump, band, base, jump, jump])
        self.assertEqual(r['earlier_jumps'], [12])
        self.assertEqual(r['bottom_variation_frames'], [13])
        self.assertEqual((r['tail_start'], r['tail_frames']), (15, 2))

    def test_stable(self):
        base = np.full((2560, 8), 110, dtype=np.uint8)
        r = scan([base]*12+[base-3])
        self.assertIsNone(r['tail_start'])
        self.assertEqual(r['tail_frames'], 0)
        with self.assertRaises(ValueError):
            scan([base]*11)
