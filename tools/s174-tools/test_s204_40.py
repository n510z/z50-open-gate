import unittest
from fractions import Fraction

from s204_40 import BASE, ROOT, WI, checked, inventory, report, timing


class TimingTest(unittest.TestCase):
    def test_inventory(self):
        image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        self.assertFalse(inventory(image)["has_40p_in_list"])
        for address in (0x106459D0, 0x10645A08 + 14, 0x11382F54):
            image[address - BASE] ^= 1
            with self.assertRaises(ValueError):
                inventory(image)
            image[address - BASE] ^= 1

    def test_calibration(self):
        data = report()
        self.assertEqual(data["observed_at_25p"]["samples"], 18)
        self.assertEqual(data["projection_40p"]["blocks_per_second"], 1296000)
        self.assertEqual(data["projection_40p"]["worst_observed_slack_us"], 74.25)

    def test_exact_rate(self):
        times = [Fraction(i, 40) for i in range(40)]
        timing(40, 48000, times)
        for samples, pts in (
            (48048, times),
            (48000, [Fraction(i * 1001, 40000) for i in range(40)]),
            (48000, times[:-1] + times[-2:-1]),
            (48000, times[1:]),
        ):
            with self.assertRaises(ValueError):
                timing(40, samples, pts)
