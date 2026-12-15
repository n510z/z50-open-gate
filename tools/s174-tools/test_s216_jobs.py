"""Checks on disposable EG copies and archived QEMU events only."""

import binascii
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from s190_uhd import SHADOW_MODE, Fixture
from s205_release import missing_exit_sample
from s216_analyze import OUT, analyze, compare, inspect
from s216_jobs import GRID20_HASH, USE, extend_fifo, snapshot


class GridJobs(unittest.TestCase):
    def test_guest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(__file__).resolve().parents[2]
            args = (
                root,
                root / "mv10/apps/out/usbw/EG1630WI.BIN",
                Path(directory),
                SHADOW_MODE,
            )
            original = Fixture(*args, keep_tail=True).path.read_bytes()
            patched = Fixture(*args, keep_tail=True, grid20=True).path.read_bytes()
            self.assertEqual(hashlib.sha256(patched).hexdigest(), GRID20_HASH)
            self.assertEqual(binascii.crc_hqx(patched, 0), 0)
            offset = 0x100B00EC - 0x10020000
            self.assertEqual((original[offset], patched[offset]), (10, 20))
            self.assertEqual(original[:offset], patched[:offset])
            self.assertEqual(original[offset + 1 : -2], patched[offset + 1 : -2])
            with self.assertRaises(ValueError):
                extend_fifo(bytearray(patched))

    def test_no_invalid_read(self):
        s = snapshot(lambda *_: self.fail("invalid access"), USE, {"r4": "0x0"})
        self.assertEqual(s, {"job": 0, "stage": "use"})

    def test_exit_preflight(self):
        for name, reason in (("base", "no_disarm"), ("fast", None)):
            info = json.loads((OUT / name / "trace.json").read_bytes())["uhd25"]
            self.assertEqual(missing_exit_sample(info), reason)
        info["release_samples"].pop()
        self.assertEqual(missing_exit_sample(info), "missing_pool_samples")

    def test_event_order(self):
        events = json.loads((OUT / "base/trace.json").read_bytes())["events"]
        a = analyze(events)["first_mismatch"]
        self.assertEqual((a["tag"], a["seen"], a["queue"]), (28, 38, 12))
        self.assertTrue(a["same_buffer"])
        seq = [events[a[k + "_event"]] for k in ("submit", "release", "reuse", "use")]

        def counts(events):
            return analyze(events)["counts"]

        self.assertEqual(counts(seq)["reuse_confirmed"], 1)
        self.assertNotIn("reuse_confirmed", counts([seq[0], seq[2], seq[1], seq[3]]))
        self.assertNotIn("released_before_use", counts([seq[0], seq[2], seq[3]]))
        finished = copy.deepcopy(seq[0])
        finished["grid_job"].update(stage="finish", flags=[4])
        self.assertEqual(counts([seq[0], finished, *seq[1:]])["no_submit"], 1)
        altered = copy.deepcopy(seq)
        altered[1]["grid_job"]["pool"] = 1
        with self.assertRaises(ValueError):
            counts(altered)

    def test_same_window(self):
        data = {k: inspect(OUT / k) for k in ("base", "fast", "grid20")}
        c = compare(data)
        for name in ("base", "fast"):
            self.assertIn(28, c["runs"][name]["wrong"])
            self.assertEqual(c["runs"][name]["wrong"], c["runs"][name]["reused"])
        self.assertEqual(c["tags"], list(range(6, 39)))
        self.assertEqual(c["runs"]["grid20"]["released"], [])
        self.assertEqual(c["runs"]["grid20"]["wrong"], [])
        self.assertEqual(data["grid20"]["fifo"]["counts"], {"uses": 103})
        self.assertEqual(
            data["grid20"]["movies"]["fat-001.mov"]["indices"],
            data["base"]["movies"]["fat-001.mov"]["indices"],
        )
        data["fast"]["shift"] = 3
        with self.assertRaises(ValueError):
            compare(data)

    def test_plane_order(self):
        from s216_planes import first_pair, measure

        p = measure()
        self.assertEqual(p["Z50_S214_control"]["bits"], [8, 8, 8])
        for k in ("base", "fast", "grid20"):
            entry = p[k]["QEMU"]
            self.assertEqual(
                [i["y_index"] for i in entry["index_pairs"]],
                [32] if k == "fast" else [4, 8],
            )
            self.assertEqual(entry["requested_before_slot"], k != "fast")
            self.assertEqual(
                entry["kind"],
                "Z50_IIP_VIDEO_DMA" if k == "fast" else "Z50_IIP_VIDEO_MISS",
            )
        with self.assertRaises(ValueError):
            first_pair(
                (OUT / "base/devices.log").read_text(errors="replace"),
                0xA4EE6080,
                0xA5A73684,
            )

    def test_diagnostic_layout(self):
        import struct

        from s216_jobs import diagnostic

        def read(addr, length):
            self.assertEqual((addr, length), (0xC295C50C, 28))
            return struct.pack(
                "<BB8H2xII",
                1,
                2,
                4320,
                4320,
                4200,
                2816,
                4176,
                2784,
                3,
                8,
                0xA4EE6080,
                0xA5A73680,
            )

        row = diagnostic(read)
        self.assertEqual(
            [row[k] for k in ("LineBytesY", "SizeH", "SizeV", "AddressY", "AddressC")],
            [4320, 4176, 2784, 0xA4EE6080, 0xA5A73680],
        )
