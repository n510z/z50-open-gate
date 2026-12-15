import unittest

from s190_uhd import WI, checked
from s204_40 import ROOT
from s204_40_lab import candidate
from s204_duration import duration


class ClockPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        cls.rows = candidate(cls.stock)

    def test_not_controlled_by_recorder_row(self):
        self.assertEqual(duration(self.rows, 2400, 2), 80)
        self.assertEqual(duration(self.rows, 2400, 2, local_override=True), 60)
        self.assertEqual(duration(self.rows, 2400, 2), 80)
        self.assertEqual(duration(self.stock, 2400, 2), 80)

    def test_unchanged_25p(self):
        self.assertEqual(duration(self.rows, 1500, 3), 60)

    def test_bad_index(self):
        for index in [-1, 7]:
            with self.assertRaises(ValueError):
                duration(self.rows, 2400, index)
