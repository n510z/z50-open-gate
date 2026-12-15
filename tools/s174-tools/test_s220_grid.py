import binascii
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from s190_uhd import SHADOW_MODE, UHD_40, Fixture
from s216_jobs import UHD_GRID_HASH, extend_fifo
from s220_grid import OUT, lifetime, read, wide_history, window


class GridExperiment(unittest.TestCase):
    def test_4176_drain(self):
        cases = wide_history()
        for name, count in (("wait25", 10), ("redo25", 19)):
            self.assertEqual(cases[name]["4"]["uses"], count)
            self.assertEqual(cases[name]["4"]["early"], [])
            self.assertEqual(cases[name]["4"]["bad"], [])

    def test_same_window(self):
        log = "\n".join(
            f"Z50_H264_PICTURE n={i + 1} ns={i * 25000000}" for i in range(5)
        )
        w = window(log, [57, 58, 0, 0, 1], 4)
        self.assertEqual(w["changes"], 2)
        self.assertEqual(w["avc_fps"], 40)
        self.assertEqual(w["elapsed_ms"], 75)
        with self.assertRaises(ValueError):
            window(log, [57, 58, 0, 0, 1], 6)
        with self.assertRaises(ValueError):
            window(log.replace("n=2", "n=3"), [57, 58, 0, 0, 1], 4)

    def test_disposable_guests(self):
        root = OUT.parents[2]
        source = root / "mv10/apps/out/usbw/EG1630WI.BIN"
        with tempfile.TemporaryDirectory() as tmp:
            args = root, source, Path(tmp), UHD_40
            stock = Fixture(*args, keep_tail=True).path.read_bytes()
            self.assertEqual(hashlib.sha256(stock).hexdigest(), UHD_GRID_HASH[10])
            pos = 0x100B00EC - 0x10020000
            for n in (16, 20):
                guest = Fixture(*args, keep_tail=True, uhd_grid=n)
                image = guest.path.read_bytes()
                self.assertEqual(guest.info["uhd_grid"]["limit"], n)
                self.assertEqual(hashlib.sha256(image).hexdigest(), UHD_GRID_HASH[n])
                self.assertEqual(image[pos], n)
                self.assertEqual(image[:pos], stock[:pos])
                self.assertEqual(image[pos + 1 : -2], stock[pos + 1 : -2])
                self.assertEqual(binascii.crc_hqx(image, 0), 0)
                with self.assertRaises(ValueError):
                    extend_fifo(bytearray(image), uhd_limit=n)
            for other in [0, 10, 15, 21, 24]:
                with self.assertRaises(ValueError):
                    extend_fifo(bytearray(stock), uhd_limit=other)
            with self.assertRaises(ValueError):
                Fixture(*args, uhd_grid=16)
            with self.assertRaises(ValueError):
                Fixture(*args[:-1], SHADOW_MODE, keep_tail=True, uhd_grid=16)

    @staticmethod
    def trace(name):
        return read(OUT.parent / "s218-evidence" / name / "trace.json")["events"]

    def test_phase4_is_not_ignored(self):
        events = self.trace("wait40")
        data = lifetime(events, 10)
        self.assertEqual(data["3"]["bad"], list(range(28, 53)))
        self.assertEqual(data["4"]["bad"], list(range(53, 61)))
        self.assertEqual(data["4"]["bad"], data["4"]["early"])
        self.assertEqual(data["blocks"], 10)
        self.assertEqual(data["max_age"], 15)
        self.assertEqual(data["submits"] - data["releases"], 10)
        with self.assertRaises(ValueError):
            lifetime(events, 16)
        with self.assertRaises(ValueError):
            lifetime([e for e in events if e["prep"] != 6], 10)

    def test_invalid_events(self):
        events = self.trace("redo40")
        data = lifetime(events, 10)
        self.assertEqual(data["4"]["bad"], [])
        for field in ["header", "slot", "fifo"]:
            mutated = copy.deepcopy(events)
            g = next(
                e["grid_job"]
                for e in mutated
                if e["prep"] == 3 and e.get("grid_job", {}).get("stage") == "release"
            )
            g[field][-1 if field == "fifo" else 0] += 1
            with self.assertRaises(ValueError):
                lifetime(mutated, 10)
