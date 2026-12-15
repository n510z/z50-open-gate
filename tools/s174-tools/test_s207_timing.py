"""Exercise independent status and callback criteria with failures kept intact."""

import unittest

import s207_timing as timing


class TimingTests(unittest.TestCase):
    def test_bounds(self):
        # 30 ns of apparent guest read lateness need not imply timer drift.
        report = timing.bounds(0, 2, 1000, [1003, 2030, 3004])
        self.assertEqual(report["callback_interval_bounds_ns"], [1000, 1004])
        self.assertTrue(report["callback_intervals_proven_within_1pct"])
        self.assertFalse(report["read_intervals_within_1pct"])
        self.assertEqual(report["read_outliers"][0]["callback_to_read_min_ns"], 26)

    def test_insufficient_precision(self):
        # Constant phase from late observation gives regular reads but a weak bound.
        r = timing.bounds(0, 1, 1000, [1099, 2099, 3099])
        self.assertFalse(r["callback_intervals_proven_within_1pct"])
        self.assertTrue(r["read_intervals_within_1pct"])
        for bad in ([999, 2000], [1001, 1998], [3000, 2999], []):
            with self.assertRaises(ValueError):
                timing.bounds(0, 1, 1000, bad)

    def test_s206(self):
        for key, count, limit in (("25-minute", 8, 11256), ("40-fast", 2, 1884)):
            r = timing.archived(key)
            self.assertEqual(r["max_total_callback_slip_ns"], limit)
            self.assertEqual(len(r["read_outliers"]), count)
            self.assertIn("virtual_interval", r["original_failures"])
            self.assertTrue(r["callback_intervals_proven_within_1pct"])
            self.assertGreater(r["read_outliers"][0]["callback_to_read_min_ns"], r["period_ns"] // 100)
        control = timing.archived("40-long")
        self.assertTrue(control["read_intervals_within_1pct"])
        self.assertFalse(control["original_input_verified"])
        self.assertIn("duplicate_wi_inputs", control["original_failures"])

    def test_discontinuity_rejected(self):
        log = (timing.ROOT / "s206-evidence/25-again/qemu/devices.log").read_text(errors="replace")
        self.assertEqual(timing.audit(log, 25, 54)["frames"], 54)
        for old, new in [
            ("seq=196 ns=", "seq=195 ns="),
            ("0x24070c00 size=4 value=0x00008000", "0x24070c00 size=4 value=0x00000400"),
            ("0x24070c30 size=4 value=0x00001080", "0x24070c30 size=4 value=0x00000000"),
            ("0x24070ea4 size=4", "0x24070ea4 size=2"),
            ("Z50_H264_STOP frames=54", "Z50_H264_STOP frames=53"),
            ("Z50_H264_STREAM ", "Z50_H264_WAIT frames=5\nZ50_H264_STREAM "),
            ("Z50_H264_STREAM ", "Z50_CAPTURE_OBSERVER_TRUNCATED limit=10\nZ50_H264_STREAM "),
        ]:
            with self.subTest(old=old, new=new):
                self.assertIn(old, log)
                with self.assertRaises(ValueError):
                    timing.audit(log.replace(old, new, 1), 25, 54)


if __name__ == "__main__":
    unittest.main()
