# SPDX-License-Identifier: GPL-2.0-or-later
import unittest

from s184_mode import DESC, WI, ModeLab, hardware, report


class HardwareTest(unittest.TestCase):
    def test_measured_record_cycle(self):
        observed = hardware()
        self.assertEqual(observed["video"]["dimensions"], [3840, 2160])
        self.assertEqual([(r["mode"], r["prep"]) for r in observed["samples"]],
                         [(25, 0)] * 2 + [(16, 3)] * 4 + [(25, 0)] * 2)


@unittest.skipUnless(WI.exists(), "Local C2.60 WI reference needed")
class SelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = ModeLab()

    def test_movie_date_bounds(self):
        self.assertEqual(self.lab.fat_timestamp([0]*8)[0], 0xfffff844)
        for year in (1979, 2108):
            self.assertNotEqual(self.lab.fat_timestamp([year, 1, 1, 0, 0, 0, 0, 0])[0], 0)
        for year in (1980, 2000, 2026, 2107):
            status, packed = self.lab.fat_timestamp([year, 12, 11, 10, 22, 5, 0, 0])
            self.assertEqual(status, 0)
            self.assertEqual(packed, (((year-1980)<<9) | (12<<5) | 11, (10<<11) | (22<<5) | 2, 100))

    def test_property_mapping(self):
        self.assertEqual(self.lab.table, 0x11dcc374)
        self.lab.run(2, 4, aux=7, profile=1)
        self.assertEqual(self.lab.cpu.mem_read(DESC + 0x490, 6), bytes([2, 2, 4, 7, 1, 0]))
        self.assertIn(0x1013f2b6, self.lab.path)
        self.assertIn(0x1013f3b0, self.lab.path)

    def test_usb_replay_and_controls(self):
        fhd, movie = report(self.lab, sizes=[], preps=[])["usb"]
        for source, mode, desc, controls in (
            (fhd, 24, "020102020000", [24, 6, 25, 16]),
            (movie, 25, "020204040100", [24, 10, 25, 16]),
        ):
            self.assertTrue(source["rows"])
            for row in source["rows"]:
                self.assertTrue(row["match"])
                self.assertEqual(row["descriptor_490"], desc)
                self.assertEqual(row["selected"], mode)
            self.assertEqual([r["selected"] for r in source["controls_from_first_sample"]], controls)

    def test_one_selector_change(self):
        cases = report(self.lab, sizes=[1, 2], preps=[0, 3], rate=2)["cases"]
        self.assertEqual([case["mode"] for case in cases], [24, 6, 25, 16])

    def test_record_matches_s177_with_synthetic_descriptor(self):
        for sample in hardware()["samples"]:
            for rate in range(5):
                mode = self.lab.run(size=2, rate=rate, prep=sample["prep"], op=sample["op"])
                self.assertEqual(mode, sample["mode"])

    def test_rate_and_profile_change_result(self):
        self.assertEqual(self.lab.run(1, 1), 6)
        self.assertEqual(self.lab.run(1, 1, profile=1), 15)
        self.assertEqual(self.lab.run(1, 2, prep=3, profile=1), 10)
        self.assertEqual(self.lab.run(1, 2), 24)
        self.assertIn(0x1013f35c, self.lab.path)

    def test_exceptions_not_all_size_two_modes_are_25(self):
        self.assertEqual(self.lab.run(2, flags=4), 17)
        self.assertEqual(self.lab.run(2, flags=4, crop=1), 16)
        self.assertEqual(self.lab.run(2, flags=4, alt=1, extra=1), 23)
        self.assertEqual(self.lab.run(2, subtype=0x12, pending=1), 37)
        self.assertEqual(self.lab.run(2, op=3), 16)
        self.assertEqual(self.lab.run(2, busy=1), 16)
        self.assertEqual(self.lab.run(2), 25)


if __name__ == "__main__":
    unittest.main()
