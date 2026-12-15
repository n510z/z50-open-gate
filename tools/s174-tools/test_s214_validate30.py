"""Clock, IRQ, register and PCM invariants for the 30000/1001 WI guest."""

import unittest
from fractions import Fraction

from s214_validate30 import CLOCK, EXPECTED, cadence, expected_pcm, native


class Validate30(unittest.TestCase):
    def test_clock(self):
        opts = {
            "Z50_H264_FPS": "29.970029970030",
            "Z50_PPC_STREAM_PERIOD_NS": "33366666",
            "Z50_UHD30": "1",
        }
        self.assertTrue(native(opts))
        for value in ("30000", "30", "29.97", "25", "0"):
            self.assertFalse(native({**opts, "Z50_H264_FPS": value}))
        self.assertFalse(native({**opts, "Z50_PPC_STREAM_PERIOD_NS": "33333333"}))

    def test_pcm(self):
        self.assertEqual(expected_pcm(51), 81680)
        for n in range(1, 90):
            self.assertTrue(0 <= n * 48000 / CLOCK - expected_pcm(n) < 8)

    def test_regs(self):
        self.assertEqual(CLOCK, Fraction(30000, 1001))
        self.assertEqual(EXPECTED["c80"], [(4176 // 16) * (2784 // 16)])
        self.assertEqual(EXPECTED["c84"], [2073600 * 1001 // 60000])

    def test_irq(self):
        def inspect(period):
            log = "\n".join(
                f"Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=0x1000 pc=0 ns={period * i} rejected=0"
                for i in range(4)
            )
            return cadence(log, 4, CLOCK)["intervals_outside_1pct"]

        self.assertEqual(inspect(33366666), 0)
        self.assertEqual(inspect(40000000), 3)
