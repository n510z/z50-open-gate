"""Offline regression checks for 4176x2784. No USB or live device."""

import struct
import unittest

import numpy as np
from PIL import Image

from s202_chart import OUT, PERIOD, read_marker
from s202_ring import PLAN, inspect_ring, load, secondary


class RingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = load(PLAN, "plan")
        folder = OUT / "full-run"
        cls.events = load(folder, "trace")["events"]
        cls.log = (folder / "devices.log").read_text(errors="replace")

    def test_native_sequence(self):
        rows, count = inspect_ring(self.log, self.events, self.plan, 4)
        self.assertEqual((len(rows), count), (81, 16))
        self.assertEqual({r["slot"] for r in rows}, set(range(34)))
        self.assertEqual([r["frame"] for r in rows if r["preload_replaced"]], [29])

    def test_reject_repeated_or_invalid_dma(self):
        for old, new in [
            ("repeat=0", "repeat=1"),
            ("replaced_unread=0", "replaced_unread=1"),
            ("uv=8cbe1a80", "uv=8cbe1a81"),
            ("order=1 age=", "order=3 age="),
        ]:
            with self.subTest(old=old):
                changed = self.log.replace(old, new, 1)
                self.assertNotEqual(self.log, changed)
                with self.assertRaises(ValueError):
                    inspect_ring(changed, self.events, self.plan, 4)

    def test_counter_copies(self):
        for i in range(PERIOD):
            with Image.open(OUT / "counter" / f"test-{i:02}.png") as image:
                y = np.array(image.convert("L"))
            self.assertEqual(read_marker(y), i)
        y[816:908, 110:290] = 255
        with self.assertRaises(ValueError):
            read_marker(y)

    def test_secondary(self):
        for idx in (0, 1):
            pool = self.plan["secondary"]
            y = pool["start"] + idx * pool["slot"]
            for w, h, margin in [(3840, 2160, 851968), (4176, 2784, -5811200)]:
                data = bytearray(104)
                struct.pack_into("<8H", data, 0x1A, w, w, w, h, w, h, 0, 0)
                struct.pack_into("<II", data, 0x2C, y, y + w * h)
                result = secondary(
                    [{"t": 1, "secondary_2e": {"descriptor": data.hex(), "prm": [0]}}], self.plan
                )
                self.assertEqual(result[0]["margin422"], margin)
                self.assertGreater(result[0]["margin420"], 0)

    def test_extended_trace_and_stop(self):
        folder = OUT / "counter-run"
        events = load(folder, "trace")["events"]
        log = (folder / "devices.log").read_text(errors="replace")
        rows, count = inspect_ring(log, events, self.plan, PERIOD)
        self.assertEqual((len(rows), count), (111, 122))
        desc = secondary(events, self.plan)
        self.assertEqual(len(desc), 1)
        self.assertEqual(desc[0]["output"], [3840, 2160])
        self.assertEqual(desc[0]["margin422"], 851968)
        self.assertEqual(desc[0]["prm"][0], 0)
        self.assertEqual(rows[110]["phase"], 51)


if __name__ == "__main__":
    unittest.main()
