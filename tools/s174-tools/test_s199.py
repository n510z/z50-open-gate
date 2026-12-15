from pathlib import Path
import tempfile
import unittest
import numpy as np
from s190_uhd import FIELD, GUARD, GUARD_LAB, GUARD_4096
from s198_ring import run
from s199_guard import margins, project, table
from s199_motion import identify
from s197_crosscheck import worst_endpoints


class GuardTest(unittest.TestCase):
    def test_all_corners_count_for_margins(self):
        fit = np.array([[4.0, -1.0], [0.5, 6.0], [1.0, -2.0]])
        np.testing.assert_allclose(worst_endpoints(fit), [-0.75, -2.75, -4.5, -0.5])
        fit[0, 1] = 1.0
        fit[1, 0] = -0.5
        np.testing.assert_allclose(worst_endpoints(fit), [-0.75, -2.75, -4.5, -0.5])

    def test_guard_preserves_field_width_and_pyramid(self):
        self.assertEqual(GUARD[:5], FIELD[:5])
        self.assertEqual(GUARD[5:], (2656, 3988, 2656))
        with tempfile.TemporaryDirectory() as temp:
            for kind, count, pitch in [(GUARD_LAB, 40, 3984), (GUARD_4096, 35, 4240)]:
                row = run(kind, Path(temp))
                self.assertEqual(row["slots_checked"], count)
                self.assertEqual(row["descriptor"]["pitch"], pitch)
                self.assertEqual(row["imp"]["rect"], [4, 2, 3992, 2660])
                self.assertEqual(row["imp"]["free"], 137984)
                self.assertEqual(row["pyramid"], (670, 335))
                if kind == GUARD_4096:
                    self.assertEqual(row["output_experiment"]["scaled_from"], [3988, 2656])

    def test_signed_origin_and_off_diagonal(self):
        q = [0x80000000, 0x7FFF8000, 0x10000, 0, 0, 0x10000, 2560 << 16 | 3840, 0]
        a = table(q)
        self.assertEqual(a, dict(origin=[0, -0.5], step=[1, 1], output=[3840, 2560]))
        self.assertEqual(margins(**a, rect=[0, 0, 3840, 2560]), [0, 0, -0.5, 0.5])
        q[3] = 1
        with self.assertRaises(ValueError):
            table(q)

    def test_margin_sign_and_pixels(self):
        old = dict(output=[100, 60], origin=[3, 4], step=[2, 2])
        new = dict(old, origin=[5, 2])
        self.assertEqual(project(old, new, [0, 0, 1, -1]), [-1, 1, 2, -2])
        with self.assertRaises(ValueError):
            project(old, dict(new, output=[120, 80]), [0] * 4)

    def test_motion_finds_swapped_and_stale_frames(self):
        src = np.random.default_rng(199).normal(size=(60, 1024))
        test = src[:27].copy()
        self.assertFalse(identify(src, test)["mismatch"])
        self.assertFalse(identify(src, src[1:28], first=1)["mismatch"])
        self.assertTrue(identify(src, src[1:28], first=0)["mismatch"])
        test[[3, 4, 26]] = test[[4, 3, 25]]
        self.assertEqual(identify(src, test)["mismatch"], [3, 4, 26])
