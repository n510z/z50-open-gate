"""Regression tests for archived WI serializer and virtual cadence."""

import unittest

from s205_sensor import budget, cadence, run


class SensorTest(unittest.TestCase):
    def test_budget(self):
        wide = budget(4200, 2816, 3780, 4, 3, 25)
        self.assertEqual(wide["output_pixel_rate"], 295680000)
        self.assertEqual(wide["excess_output_rows"], 19)
        for w, h in [(4200, 2836), (4201, 2816)]:
            with self.assertRaises(ValueError):
                budget(w, h, 3780, 4, 3, 25)

    def test_cadence(self):
        def sample(period):
            return "\n".join(
                f"Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=0x00001080 pc=0x102bed14 ns={t} rejected=0"
                for t in (0, period, 2 * period)
            )

        self.assertTrue(cadence(sample(40000000), 3)["cadence_25p_within_1pct"])
        self.assertFalse(cadence(sample(66666667), 3)["cadence_25p_within_1pct"])
        with self.assertRaises(ValueError):
            cadence(sample(40000000), 4)
        with self.assertRaises(ValueError):
            cadence(sample(0), 3)

    def test_archived_inputs(self):
        proof = run()
        self.assertFalse(proof["sensor_timing_verified"])
        self.assertEqual([v["completion"]["events"] for v in proof["qemu"].values()], [27, 171, 75])
        self.assertTrue(
            all(not v["completion"]["cadence_25p_within_1pct"] for v in proof["qemu"].values())
        )
        self.assertEqual({v["vertical_b"] for v in proof["camera"].values()}, {492})
        self.assertEqual([r["b"] for r in proof["stock_profiles"] if r["type"] == 3], [1638] * 3)
        self.assertTrue(all(r["T2"][1] != 4200 for r in proof["stock_profiles"]))
        self.assertEqual(proof["register_20069eec_sweep"][1638], "0x6660007")
