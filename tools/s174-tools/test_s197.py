import unittest

import numpy as np
from PIL import Image

from s197_crosscheck import measure, polygon_percent
from s197_width import plan


class Coverage(unittest.TestCase):
    def test_still_or_extra_border(self):
        for fit in (np.zeros((3, 2)), np.array([[2, 0], [0, 2], [0, 0]])):
            self.assertEqual(polygon_percent(fit), 100)

    def test_translation(self):
        fit = np.array([[0, 0], [0, 0], [1, -1]])
        self.assertAlmostEqual(polygon_percent(fit), 100 * 3839 * 2559 / (3840 * 2560), 6)
        fit[2, 0] = 3841
        self.assertEqual(polygon_percent(fit), 0)

    def test_shear_costs_two_triangles(self):
        fit = np.array([[0, 0], [4, 0], [0, 0]])
        self.assertAlmostEqual(polygon_percent(fit), 100 * (1 - 1 / 3840), 6)

    def test_flat_is_unmeasurable(self):
        im = Image.new("L", (640, 480))
        with self.assertRaisesRegex(ValueError, "Too few"):
            measure(im, im)


class Width(unittest.TestCase):
    def test_w2_slot_matches_hardware(self):
        p = plan(3840, 2560)
        self.assertEqual((p["slot"], p["proposed_pitch"], p["max_slots"]), (0xEB4400, 3984, 40))
        self.assertEqual(p["stock_row_overflow"], 0)
        self.assertTrue(p["avc_25p"]["exceeds_51_frame"])
        self.assertFalse(p["avc_25p"]["exceeds_51_rate"])

    def test_4096(self):
        p = plan(4096, 2736)
        self.assertEqual((p["stock_row_overflow"], p["proposed_pitch"], p["max_slots"]), (240, 4224, 35))
        self.assertEqual(p["avc_25p"]["per_second"], 1094400)
        self.assertEqual(p["pre_scaler_upscale"], [True, True])
        self.assertFalse(plan(4096, 2730)["macroblock_aligned"])
        with self.assertRaises(ValueError):
            plan(4096, 2731)

    def test_exact_aligned(self):
        self.assertEqual(plan(4080, 2720)["ratio_error_percent"], 0)
        self.assertFalse(plan(3744, 2496)["avc_25p"]["exceeds_51_frame"])
        self.assertTrue(plan(3792, 2528)["avc_25p"]["exceeds_51_frame"])
        self.assertTrue(plan(3888, 2592)["avc_25p"]["exceeds_51_rate"])
