"""S213 offline regression tests. No camera connection."""

import os
import unittest
from pathlib import Path

import numpy as np
import s213_avc as avc
import s213_clock as clock
import s213_codec as codec
import s213_flags as flags
import s213_queue as q
from s213_analysis import OUT, control, depth, history, lines, slope


class TestStats(unittest.TestCase):
    def test_registers(self):
        from s213_guest import EXPECTED, consistent, setup

        log = "\n".join(
            f"Z50_CAPTURE_OBSERVE W 0x24070{k} size=4 value={v:#x} pc=0x102bed06 rejected=0"
            for k, v in EXPECTED.items()
        )
        self.assertTrue(consistent(setup(log), 1))
        self.assertFalse(consistent(setup(log.replace("0x28 ", "0x1d ")), 1))
        self.assertFalse(consistent(setup(""), 0))

    def test_depth(self):
        self.assertEqual(depth(0, 1, 30), 29)
        self.assertEqual(depth(2, 178, 180), 4)
        with self.assertRaises(ValueError):
            depth(30, 2, 30)

    def test_reset(self):
        with self.assertRaises(ValueError):
            slope(np.arange(5), [0, 1, 2, 0, 1])
        with self.assertRaises(ValueError):
            slope([0, 1, 1, 2, 3], np.arange(5))

    def test_camera_log(self):
        v = control(lines(OUT / "control"))
        self.assertEqual(v["out_ring"], [0, 0])
        self.assertEqual(v["mov_steps"], [0, 15])
        self.assertAlmostEqual(v["done_hz"], 29.97, places=2)

    def test_old_bursts(self):
        v, _ = history()
        self.assertIsNone(v["40"]["rate"])
        self.assertLess(abs(v["32"]["growth_hz"]), 0.1)
        for r in v["35"]["tail"]:
            self.assertTrue(4 < r["growth_hz"] < 6)


class TestWI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = Path(os.environ.get("TEMP", ".")) / "s174/WI-ref.bin"
        if not p.exists():
            p = q.ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
        cls.image = bytes(q.checked(p, q.WI))

    def test_queue(self):
        r = q.execute(self.image)
        self.assertEqual(r["six_jobs_completed_before_mask2"], [12, 18])
        self.assertEqual(r["end"], [0, 0])

    def test_avc(self):
        self.assertNotIn(30, avc.input_probe(self.image)["consumed"])
        self.assertEqual(avc.run(self.image, 15)["cases"][-1][-2:], [2, 1])

    def test_tail(self):
        from s213_tail import trial

        self.assertEqual(trial(self.image, False), [n // 3 * 3 for n in range(20)])
        self.assertEqual(trial(self.image, True), list(range(20)))

    def test_flags(self):
        m = flags.probe(self.image)["matrix"]
        self.assertEqual(m["0x12"]["001"]["pipe"], 5)
        self.assertFalse(m["0x19"]["000"]["genda"])

    def test_pll(self):
        v = clock.qos(self.image)["6"]["selected"]
        self.assertEqual(v["0x20012790"], "0x0")
        self.assertEqual(v["0x20012798"], "0x800002")
        r = clock.probe(self.image, [0] * 10 + [0x31004110])
        self.assertEqual([len(a["writes"]) for a in r["guard"]], [3, 0])

    def test_codec(self):
        r = codec.probe(self.image)
        self.assertEqual([x["twice_c84"] for x in r["modes"][:2]], [24576, 51840])
        self.assertEqual(r["variations"]["30"]["dc3"], {})
        self.assertFalse(r["modes"][3]["within_level_frame_size"])
