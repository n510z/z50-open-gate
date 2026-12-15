import struct
import unittest
from unittest.mock import patch

import s201_capacity as p
from s208_sensor import MODES, fit_series
from test_s201_capacity import Replay


class Gate(Replay):
    def write(self, a, data):
        if a != 0xD0395EC0:
            return super().write(a, data)
        self.fixed[a] = struct.unpack("<I", data)[0]
        self.writes += 1
        if self.writes == self.fail:
            raise OSError("lost gate reply")

    def words(self, a, n):
        if a == 0xD0395EC0 and n == 2:
            return [self.fixed[a], self.fixed[a + 4]]
        return super().words(a, n)

    def set_prop(self, k, v):
        super().set_prop(k, v)
        if k == p.SIZE:
            self.fixed[0xD0395EC4] = self.fixed[0xD0395EC0]
            self.fixed[0x2006123C] = 3780 if self.fixed[0xD0395EC4] == 0x3154474F else 3174


class TestHardware(unittest.TestCase):
    def test_budget_and_guard(self):
        import s208_open as z
        from s208_budget import budget
        from s208_width import change, words

        base = budget(3840, 2560)
        self.assertEqual((base["input_bytes"], base["slot"]), (0xE97000, 0xEB4400))
        self.assertEqual(budget(4080, 2720)["padded_422_margin"], 105472)
        target = budget(4176, 2784)
        self.assertEqual(target["padded_422_margin"], -973568)
        self.assertGreaterEqual(target["alternative_2e"]["margin"], 0)
        self.assertEqual(target["available_slots"], 34)
        self.assertTrue(budget(3984, 2656)["pitch_above_4096"])
        self.assertFalse(budget(3984, 2656)["above_16_mib"])
        with self.assertRaises(ValueError):
            budget(4200, 2800)
        profile = z.guard()
        page, flags = z.lc.prm_page(profile)
        self.assertEqual(flags, 15)
        self.assertEqual(struct.unpack_from("<II", page, 0xBE0), (3840, 2560))
        geo = change(profile, z.tables()[0])
        self.assertEqual(struct.unpack_from("<HH", geo, z.c2.GEO_4K - z.c2.GEO_LO + 0xD0), (4224, 2736))
        self.assertEqual(len(words()), 7)
        with self.assertRaises(RuntimeError):
            z.capture(None, intermediate=True)

    def test_temporary_profile(self):
        import s208_40 as u
        from s208_wi import lc, wi

        class ReplayWI:
            def __init__(self):
                self.mem = {}
                self.writes = 0

            def read(self, a, n):
                if a == u.SCRATCH:
                    return self.mem.get(a, b"\x55" * n)
                key = lc.alias(a)
                if key in self.mem:
                    return self.mem[key]
                return wi(a - 0xBC400000 if a >= 0xCC400000 else a, n)

            def word(self, a):
                return int.from_bytes(self.read(a, 4), "little")

            def write(self, a, data):
                self.mem[a] = data
                self.writes += 1
                if self.writes == fail:
                    raise OSError("Lost reply")

        for fail in range(27):
            c = ReplayWI()
            j = u.plan(c, lambda *args: None)
            with patch("s208_wi.c2.evict"):
                try:
                    if 1 <= fail <= 13:
                        with self.assertRaises(IOError):
                            j.apply()
                    else:
                        j.apply()
                        self.assertEqual(c.word(u.CLOCK), 539460000)
                        self.assertEqual(c.word(u.PTR), u.SCRATCH)
                finally:
                    j.restore()
            self.assertTrue(all(j.matches(a, b, old) for a, b, old, _, _ in j.rows))

    def test_restore(self):
        def probe(c, state):
            self.assertEqual(state["tg"], 3780)
            if fail == 10:
                raise OSError("read failed")

        for fail in range(11):
            c = Gate(fail)
            out = {}
            with (
                self.subTest(fail=fail),
                patch.object(p, "snapshot", lambda words, device=c: device.child),
                patch.object(p.time, "sleep"),
            ):
                if fail:
                    with self.assertRaises(IOError):
                        p.run(c, c, out.__setitem__, True, reserve=True, gate_probe=probe)
                else:
                    p.run(c, c, out.__setitem__, True, reserve=True, gate_probe=probe)
                    self.assertEqual(out["expanded"]["gate"], [0x3154474F] * 2)
                self.assertTrue(out["recheck"]["restored"])
                self.assertEqual(c.mem, c.original)
                self.assertEqual(c.words(0xD0395EC0, 2), c.initial["gate"])

    def test_sensor(self):
        series = [[(32047593, 4901), (32047593, 4903)], [(32047593, 5875), (32047593, 5877)]]
        self.assertTrue(fit_series(series, list(MODES.values()))["consistent"])
        for bad in [[(32047593, 4901), (32047593, 4921)], [(0, 0)] * 2, [(32047593, 5101)] * 2]:
            self.assertFalse(fit_series([bad, series[1]], list(MODES.values()))["consistent"])

    def test_padded_2e(self):
        with self.assertRaises(ValueError):
            p.verify_map(padded=True)
        for fail in range(19):
            c = Gate(fail)
            out = {}
            with (
                self.subTest(fail=fail),
                patch.object(p, "snapshot", lambda words, device=c: device.child),
                patch.object(p.time, "sleep"),
            ):
                try:
                    p.run(
                        c,
                        c,
                        out.__setitem__,
                        True,
                        reserve=True,
                        padded=True,
                        gate_probe=lambda *_: None,
                    )
                except OSError:
                    self.assertIn(fail, range(1, 10))
                else:
                    self.assertNotIn(fail, range(1, 10))
                    pool = out["expanded"]["pools"][46]
                    self.assertEqual(pool[1:4], [0xB8821000, 48 << 20, 24 << 20])
                    self.assertEqual(pool[5], 2)
                    self.assertEqual(pool[3] - 4320 * 2804 * 2, 939264)
                self.assertTrue(out["recheck"]["restored"])
                self.assertEqual(c.mem, c.original)
                self.assertEqual(c.words(0xD0395EC0, 2), c.initial["gate"])

    def test_scratch_profile(self):
        from unittest.mock import Mock

        import s208_open as z

        device = Mock()
        device.read.side_effect = lambda a, n: b"\x55" * n
        self.assertEqual(len(z.scratch_snapshot(device)), 3)
        device.read.side_effect = lambda a, n: bytes(128) + b"\x55" * (n - 128)
        with self.assertRaises(RuntimeError):
            z.scratch_snapshot(device)
        device.read.side_effect = lambda a, n: (
            (z.pack(z.lc.P_MAGIC) if a == z.lc.P else b"\x55" * 4) + b"\x55" * (n - 4)
        )
        with self.assertRaises(RuntimeError):
            z.scratch_snapshot(device)
