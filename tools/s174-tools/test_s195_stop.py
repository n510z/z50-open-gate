import unittest

import numpy as np
from s195_stop import analyze
from s195_switch import NEW, OLD, valid


class StopTest(unittest.TestCase):
    def test_chroma_before_geometry(self):
        frames = np.full((24, 2, 5, 12), 128, dtype=np.uint8)
        frames[21:, 0, :2] = 87
        result = analyze(frames, dict(frames=24, tail_start=23, earlier_jumps=[]))
        self.assertEqual(result["clean_prefix"], 21)
        self.assertEqual(result["color_jumps"], [21, 22, 23])
        self.assertEqual(result["luma_jumps"], [23])

    def test_early_and_incomplete(self):
        frames = np.full((24, 2, 5, 12), 128, dtype=np.uint8)
        frames[14, 1] = 167
        g = dict(frames=24, tail_start=None, earlier_jumps=[])
        r = analyze(frames, g)
        self.assertEqual(r["earlier_jumps"], [14])
        self.assertEqual(r["tail_frames"], 0)
        with self.assertRaises(ValueError):
            analyze(frames[:21], g)

    def test_real_region_distinct_from_guest(self):
        tag = 0x1220000
        s = dict(
            runtime=[17, OLD[4], OLD[1], OLD[2], 7, 4, 0, OLD[0]],
            base=OLD[4],
            slot=NEW[2],
            layout=3,
            active=1,
            flags=[0] * 4,
            tag=tag,
            region=[tag, NEW[4], NEW[1], NEW[2], 4, 0],
        )
        self.assertTrue(valid(s, False, external=True))
        self.assertFalse(valid(s, True))
        for k in range(5):
            region = s["region"].copy()
            region[k] -= 1
            self.assertFalse(valid(dict(s, region=region), False, external=True))

    def test_shift(self):
        from s195_shift import displacement

        ref = np.random.default_rng(42).integers(0, 255, (580, 64), dtype=np.uint8)
        self.assertEqual(displacement(ref, ref)["rows"], 0)
        self.assertEqual(displacement(ref, np.roll(ref, -402, axis=0))["rows"], 402)
