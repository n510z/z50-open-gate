import copy
import json
import unittest
from pathlib import Path

import s205_release as r
from s190_uhd import WI, checked


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.image = checked(root / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        folder = root / "emulator/reports/s204-evidence/transition/counter-run"
        cls.trace = json.loads((folder / "trace.json").read_bytes())
        cls.snapshot = cls.trace["uhd25"]["after_stop"]
        cls.movie = json.loads((folder / "movie.json").read_bytes())
        cls.log = (folder / "devices.log").read_text(errors="replace")

    def test_release(self):
        result = r.native_replay(self.image, self.snapshot)
        self.assertEqual(result["stock_child"], [0x1220000, 0x87CB1400, 13920256, 3480064, 4, 0])
        self.assertEqual(result["layouts"][-1]["bases"]["27"], "0xf236ac00")

    def test_child_busy(self):
        with self.assertRaisesRegex(ValueError, "Child still"):
            r.native_replay(self.image, self.snapshot, busy_child=True)

    def test_pool_busy(self):
        for pid in r.PIDS:
            with self.subTest(pid=pid), self.assertRaisesRegex(ValueError, "Busy pool"):
                r.native_replay(self.image, self.snapshot, busy_pool=pid)

    def test_dma_after_stop(self):
        self.assertEqual(len(r.stopped(self.trace, self.movie, self.log)), 2)
        with self.assertRaisesRegex(ValueError, "DMA after"):
            r.stopped(self.trace, self.movie, self.log + "\nZ50_IIP_VIDEO_DMA n=76\n")

    def test_live_preview_blocks_teardown(self):
        path = (
            Path(__file__).resolve().parents[2]
            / "emulator/reports/s205-evidence/25-native/qemu/trace.json"
        )
        info = json.loads(path.read_bytes())["uhd25"]
        samples = info["release_samples"]
        times = [s["t"] for s in samples]
        gate = r.release_gate(info, times)
        self.assertEqual(gate["blocked"], ["0x2e"])
        self.assertFalse(gate["can_release"])
        with self.assertRaisesRegex(ValueError, "Missing final"):
            r.release_gate(info, times[::-1])
        simulated = copy.deepcopy(info)
        self.assertEqual(gate["wi_busy"], ["0x1b", "0x22"])
        for pid in (27, 34):
            self.assertEqual(r.verify_busy(self.image, samples[-1], pid)["can_drop_100e4ee2"], 0)
        for s in simulated["release_samples"]:
            p = s["pools"]["46"]
            p["fixed_free"] = 2
            self.assertFalse(r.release_gate(simulated, times)["can_release"])
            p["runtime"][11] = 0
        self.assertFalse(r.release_gate(simulated, times)["can_release"])
        for s in simulated["release_samples"]:
            for p in s["pools"].values():
                p["runtime"][25] = 0
        self.assertTrue(r.release_gate(simulated, times)["can_release"])
        simulated["release_samples"][0]["pools"]["45"]["queues"][-1][-1] = 0
        self.assertEqual(r.release_gate(simulated, times)["blocked"], ["0x2d"])

    def test_constructor_inputs_only(self):
        import struct
        from unittest.mock import patch

        from s193_pool import OLD, TABLES, layout_for
        from s195_switch import BASE_LITERAL, LITERAL, SHADOW, SITES, TABLE
        from s204_shadow import IMPLIT

        path = (
            Path(__file__).resolve().parents[2]
            / "emulator/reports/s205-evidence/25-native/qemu/trace.json"
        )
        info = json.loads(path.read_bytes())["uhd25"]
        expected = {
            BASE_LITERAL: r.BASES,
            LITERAL: OLD[2],
            IMPLIT: 0x1136A0E8,
            **dict.fromkeys(SITES, TABLES[3]),
        }
        memory = {
            BASE_LITERAL: SHADOW,
            LITERAL: layout_for(704)[2],
            IMPLIT: TABLE + 0x150,
            **dict.fromkeys(SITES, TABLE),
        }

        class Remote:
            def memory(self, addr, size):
                return struct.pack("<I", memory[addr])

        def store(_, addr, data):
            self.assertIn(addr, expected)
            memory[addr] = struct.unpack("<I", data)[0]

        with patch("s190_uhd.write_ram", store):
            # Live GDB unpack returns tuples, archived JSON returns lists.
            snap = info["after_stop"]
            snap["region"] = tuple(snap["region"])
            snap["runtime"] = tuple(snap["runtime"])
            snap["pools"] = {k: tuple(v) for k, v in snap["pools"].items()}
            bad = copy.deepcopy(info)
            bad["release_samples"][0]["child"][5] = 1
            with self.assertRaisesRegex(ValueError, "Recording clients"):
                r.restore_constructor(Remote(), bad)
            r.restore_constructor(Remote(), info)
            self.assertEqual(memory, expected)
            with self.assertRaisesRegex(ValueError, "Unexpected constructor"):
                r.restore_constructor(Remote(), info)

    def test_photo_observation_requires_two_consistent_samples(self):
        from s193_pool import OLD

        self.assertFalse(r.photo_exit({})["confirmed"])
        refs = r.photo_exit({})["expected_layouts"][2]
        state = {
            "name": "sample",
            "t": 1,
            "layout": 2,
            "ready": 3,
            "lock": 0,
            "error_mask": 0,
            "tag": 0x1220000,
            "parent": [0] * 11 + [1],
            "child": [0x1220000, OLD[4], OLD[1], OLD[2], 4, 0],
            "pools": {k: {"runtime": [0, *v] + [0] * 21 + [1], "base": v[0]} for k, v in refs.items()},
        }
        trace = {"photo_exit": [state]}
        self.assertFalse(r.photo_exit(trace)["confirmed"])
        trace["photo_exit"].append(dict(copy.deepcopy(state), t=2))
        self.assertTrue(r.photo_exit(trace)["confirmed"])
        state["child"][1] = 0xB3100000
        self.assertFalse(r.photo_exit(trace)["confirmed"])
        state["child"][1] = OLD[4]
        state["pools"]["46"]["runtime"][2] += 1
        self.assertFalse(r.photo_exit(trace)["confirmed"])

    def test_movie_pools_unregistered_but_child_still_live(self):
        path = (
            Path(__file__).resolve().parents[2]
            / "emulator/reports/s205-evidence/25-selector/qemu/trace.json"
        )
        exit_state = r.photo_exit(json.loads(path.read_bytes()))
        self.assertFalse(exit_state["confirmed"])
        for s in exit_state["states"][-2:]:
            self.assertEqual(s["layout"], 0)
            self.assertEqual(set(s["unregistered"]), {"0x2d", "0x2e"})
            self.assertEqual(s["different_from_photo"], ["0x1b"])
            self.assertFalse(s["stock_child"])
            self.assertIsNone(s["preview_free"])
