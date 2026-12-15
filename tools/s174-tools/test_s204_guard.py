"""Check archived clocks and reject unsafe temporary layout combinations."""

import copy
import unittest
from fractions import Fraction
from types import SimpleNamespace

from s190_uhd import GUARD_30, GUARD_LAB, uhd_clock
from s202_ring import load
from s204_guard import CLOCK, OUT, check_pts, expected_pcm, parse_sps
from s204_shadow import RECORDS, STAGES, verified_stages, verify_drain


class GuardTest(unittest.TestCase):
    def test_separate_modes(self):
        self.assertEqual(uhd_clock(GUARD_LAB), ((2, 5), (25, 1)))
        self.assertEqual(uhd_clock(GUARD_30), ((2, 4), (30000, 1001)))
        plan = load(OUT / "guard-30", "plan")
        self.assertEqual(plan["slots_checked"], 40)
        self.assertEqual(plan["output"], [3840, 2560])

    def test_timeline(self):
        self.assertEqual(expected_pcm(63), 100896)
        self.assertEqual(expected_pcm(15), 24024)
        f = SimpleNamespace(pts=1001, time_base=Fraction(1, 30000), is_corrupt=False)
        check_pts(f, 1)
        with self.assertRaises(ValueError):
            check_pts(f, 2)
        f.pts = 1200
        with self.assertRaises(ValueError):
            check_pts(f, 1)

    def test_sps(self):
        text = "timing_info_present_flag 1 = 1\nframe_mbs_only_flag 1 = 1\nnum_units_in_tick 1111101001 = 1001\ntime_scale 1110101001100000 = 60000"
        self.assertEqual(parse_sps(text), CLOCK)
        with self.assertRaises(ValueError):
            parse_sps(text + "\ntime_scale 110010 = 50")
        control = load(OUT / "control", "clock")
        self.assertEqual(control["mov_rate"], str(CLOCK))
        self.assertEqual(control["sps_rate"], "25")
        self.assertIn("h264_clock", control["failures"])

    def test_shadow(self):
        expanded = load(OUT.parent / "s203-evidence/capacity1", "expanded")
        snap = dict(expanded["child"], pools=expanded["pools"])
        info = {s: copy.deepcopy(snap) for s in STAGES}
        self.assertTrue(verified_stages(info))
        from s201_capacity import OFFSETS, RECS

        self.assertEqual(RECORDS, {k: (v, OFFSETS[k]) for k, v in RECS.items()})
        for key in STAGES:
            case = copy.deepcopy(info)
            case[key]["pools"]["46"][3] -= 1
            self.assertFalse(verified_stages(case))
        info["allocator"]["flags"][0] = 1
        self.assertFalse(verified_stages(info))

    def test_drain_group(self):
        events = load(OUT / "transition/counter-run", "trace")["events"]
        requests = [e for e in events if e.get("mode") == 16 and e.get("encoder_input")]
        rows = load(OUT / "transition/counter-run", "ring")["rows"]
        self.assertEqual(verify_drain(requests, rows, events), 3)
        with self.assertRaises(ValueError):
            verify_drain(requests, rows, [e for e in events if e["name"] != "key_decoded"])
        with self.assertRaises(ValueError):
            verify_drain(requests, rows, [e for e in events if e["name"] != "0x10209718"])
        with self.assertRaises(ValueError):
            verify_drain(requests, rows[:-3], events)
        requests[len(rows) - 1]["prm_magic"] = 0x314D5250
        with self.assertRaises(ValueError):
            verify_drain(requests, rows, events)
