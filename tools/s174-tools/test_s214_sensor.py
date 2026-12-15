"""Offline regression of S214 measured and conditional bounds."""

import unittest
from fractions import Fraction

from s214_sensor import CLOCK, NTSC, model, schedule


class Timing(unittest.TestCase):
    def test_exact_mix(self):
        for rate in [25, NTSC, 40]:
            row = schedule(rate, 490, 3174)
            lo, hi = row["even_total_lines"]
            count = row["cycle_frames"]
            n = row["long_frames_per_cycle"]
            self.assertEqual(
                Fraction(CLOCK * count, 490 * ((count - n) * lo + n * hi)), rate
            )

    def test_whole_period(self):
        row = schedule(25, 500, 3780)
        self.assertEqual(row["even_total_lines"], [5760])
        self.assertEqual(row["long_frames_per_cycle"], 0)

    def test_window(self):
        self.assertEqual(schedule(40, 490, 3174)["short_frame_margin_lines"], 498)
        self.assertEqual(schedule(40, 490, 3780)["short_frame_margin_lines"], -108)
        self.assertFalse(schedule(40, 490, 3780)["window_fits_before_blanking"])
        self.assertEqual(schedule(NTSC, 490, 3780)["short_frame_margin_lines"], 1122)
        for args in [(0, 490, 3780), (25, 0, 3780), (25, 490, -1)]:
            with self.assertRaises(ValueError):
                schedule(*args)

    def test_evidence(self):
        result = model()
        self.assertFalse(result["observed"]["live_view_only"]["recorded"])
        modes = {(v["size"][0], v["rate"]): v for v in result["cases"]}
        og = modes[(4176, str(NTSC))]
        self.assertEqual(og["blocks"], 45414)
        self.assertAlmostEqual(og["output_megapixels_s"], 348.431, places=2)
        self.assertGreater(min(og["speedup_to_fit_proxy_pct"]), 0)
        self.assertEqual(modes[(4176, "25")]["speedup_to_fit_proxy_pct"], [0, 0])
        self.assertFalse(og["s213_within_rate_and_frame_bounds"]["52"])
        self.assertTrue(
            modes[(3744, str(NTSC))]["s213_within_rate_and_frame_bounds"]["52"]
        )
        self.assertEqual(
            modes[(3840, "40")]["s213_within_rate_and_frame_bounds"],
            {"51": False, "52": True},
        )
