"""Regression tests for the disposable two-take recorder."""

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import s207_repeat as pair
from s190_uhd import PRM, ROW5, SHADOW_MODE, Fixture

ROOT = Path(__file__).resolve().parents[2]
S206 = ROOT / "emulator/reports/s206-evidence"


class TestPair(unittest.TestCase):
    def test_guarded_second_long_stream(self):
        log = ["Z50_PPC_FRAME_START seq=100 test", "Z50_H264_TIMING coded=movie"]
        events = []
        count = 240
        for i in range(count):
            y = 0x85000080 + (i % 30) * 0x1000000
            uv = y + 0x848700
            seq = 101 + i
            log.append(
                f"Z50_IIP_VIDEO_SLOT seq={seq} row={i % 8} slot=1 mask=2 y={y - 128:08x} delta=00848700"
            )
            events.append(
                {"wi_push": [3840, 2160, y, 3984, uv, 3984], "wi_attempt_done": [i], "iip_frame": seq}
            )
            events.append({"wi_source": "fresh", "iip_frame": seq})
            bank = (i // 3 % 2) * 32 + i % 3 * 4
            for idx, (value, caller) in enumerate(
                zip((bank, y, bank + 1, uv), ("102ab345", "102ab351", "102ab35d", "102ab365"))
            ):
                reg = 0x24070438 + 4 * (idx % 2)
                log.append(
                    f"Z50_CAPTURE_OBSERVE W 0x{reg:x} size=4 value=0x{value:08x} "
                    f"pc=0x102bed06 lr=0x{caller} test ns={i} rejected=0"
                )
            log.append(
                f"Z50_IIP_VIDEO_DMA order={500 + i} seq={seq} win=1 submitted=1 repeat=0 "
                f"replaced_unread=0 y={y:08x} uv={uv:08x}"
            )
        part = "\n".join(log)
        self.assertEqual(pair.prove_preroll(part, events, 40, count)["verified_slots"], count)
        for bad in (
            part.replace("VIDEO_SLOT seq=337", "MISSING seq=337"),
            part.replace("seq=340 row=7", "seq=340 row=6"),
            part.replace("order=735", "order=736"),
            part + "\nZ50_IIP_OVERWRITE seq=340 old=310 order=739 prev=709 y=85000080",
        ):
            with self.assertRaises(ValueError):
                pair.prove_preroll(bad, events, 40, count)

    def test_second_stream_preserves_unread_warning(self):
        for name, count, prior in [("207irq25", 36, 15), ("207irq40", 63, 14)]:
            p = ROOT / "emulator/reports/s207-evidence" / name
            part = (p / "devices.log").read_text(errors="replace").split("Z50_H264_STOP")[1]
            observed = pair.check_second_inputs(part, count)
            self.assertEqual(len(observed["replaced_before_first_order"]), prior)
            with self.assertRaises(ValueError):
                pair.check_second_inputs(part, count - 1)

    def test_second_stream_rejects_stale_or_lost_input(self):
        log = (
            "Z50_PPC_FRAME_START seq=42 other\nZ50_H264_TIMING coded=movie\n"
            "Z50_IIP_VIDEO_DMA order=60 seq=43 win=1 submitted=1 repeat=0 replaced_unread=0 y=aa\n"
            "Z50_IIP_VIDEO_DMA order=61 seq=44 win=1 submitted=1 repeat=0 replaced_unread=1 y=bb\n"
        )
        self.assertEqual(pair.check_second_inputs(log, 2)["replaced_before_first_order"], [2])
        for old, new in [
            ("y=bb", "y=aa"),
            ("seq=43", "seq=42"),
            ("order=61", "order=62"),
            ("repeat=0", "repeat=1"),
            ("submitted=1", "submitted=0"),
        ]:
            with self.assertRaises(ValueError):
                pair.check_second_inputs(log.replace(old, new), 2)

    def test_direct_release(self):
        log = (
            "Z50_IIP_DIRECT_START unit=4 seq=100\n"
            "Z50_IIP_DIRECT_START unit=5 seq=100\n"
            "Z50_IIP_DIRECT_DONE mask=30 enabled=f1 seq=100 pixel_dma=0\n"
        )
        rows = [
            {"name": "0x1011a754", "iip_active_mask": 256, "iip_context": {"r4": "0"}},
            {"name": "0x1018ffa2", "iip_context": {"r5": "0", "r1": "0x60"}},
            {"name": "0x1018ffa6", "iip_context": {"r5": "0", "r0": "1"}},
            {
                "name": "0x101195f2",
                "iip_active_mask": 257,
                "iip_context": {"r9": "0", "r2": "0x100"},
                "t": 2,
            },
        ]
        result = pair.direct_jobs(log, rows)
        self.assertEqual(result["wi_release_s"], [2])
        self.assertEqual(result["status_masks"], [48])
        self.assertEqual(result["wi_wait_masks"], [96])
        for broken in [log.replace("mask=30", "mask=10"), log.splitlines()[0], ""]:
            with self.assertRaises(ValueError):
                pair.direct_jobs(broken, rows)
        with self.assertRaises(ValueError):
            pair.direct_jobs(log, rows[:-1])
        with self.assertRaises(ValueError):
            pair.direct_jobs(log, rows[:2] + rows[3:])
        rows[1]["iip_context"]["r1"] = "0x20"
        with self.assertRaises(ValueError):
            pair.direct_jobs(log, rows)

    def test_observed_stall(self):
        for name in ("207dual25", "207dual40"):
            p = ROOT / "emulator/reports/s207-evidence" / name
            tr = json.loads((p / "trace.json").read_bytes())
            rows = [e for e in tr["events"] if e["name"] == "sample"]
            self.assertTrue(pair.stalled(rows))
            self.assertFalse(pair.stalled(rows[-6:]))
            for field in [
                {"queue": 59},
                {"allocated": 12},
                {"stop_count": 0},
                {"mode": 25},
                {"rec_words": [3, 0, 0]},
                {"svc15": "0009"},
                {"error_mask": 1},
            ]:
                self.assertFalse(pair.stalled(rows[:-1] + [dict(rows[-1], **field)]))

    def test_clock(self):
        def frame(i, t, delay):
            return (
                f"Z50_H264_PICTURE n={i} ns={t} draining=0\n"
                f"Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=0x00001080 pc=0x102bed14 ns={t + delay} rejected=0\n"
            )

        good = frame(1, 1, 600000) + frame(2, 25000001, 50)
        self.assertEqual(pair.picture_clock(good, 40, 2)["outside_1pct"], 0)
        self.assertEqual(pair.picture_clock(good, 40, 2)["max_read_delay_ns"], 600000)
        self.assertEqual(pair.picture_clock(good, 25, 2)["outside_1pct"], 1)
        for bad in [good.replace("n=2", "n=3"), good.replace("ns=600001", "ns=0"), good.splitlines()[0]]:
            with self.assertRaises(ValueError):
                pair.picture_clock(bad, 40, 2)

    def setUp(self):
        self.trace = {
            "repeat_rec": True,
            "sd_copy": True,
            "lv_returns": [{"t": 8, "event_count": 2}, {"t": 20, "event_count": 4}],
            "events": [1, 2, 3, 4],
            "record_return_s": 20,
            "fat": {"movies": [{}, {}]},
        }
        self.result = {
            "keys": [1, 2, 11, 12],
            "encoder_stops": [3, 6],
            "movies": [{"path": "A"}, {"path": "B"}],
        }
        self.log = "Z50_H264_STOP frames=3 ok\nZ50_H264_STOP frames=6 ok\n"

    def test_selector_order(self):
        trace = dict(self.trace, selector_cycle=True)
        for modes in [[], [(9, 2)], [(9, 25), (10, 2)], [(8, 2), (10, 25)], [(9, 2), (12, 25)]]:
            trace["selector_observed"] = [{"t": t, "mode": m} for t, m in modes]
            with self.assertRaises(ValueError):
                pair.boundaries(trace, self.result, self.log)
        trace["selector_observed"] = [{"t": 9, "mode": 2}, {"t": 11, "mode": 25}]
        self.assertEqual(pair.boundaries(trace, self.result, self.log)[0], 2)

    def test_two_stops(self):
        self.assertEqual(pair.boundaries(self.trace, self.result, self.log)[0], 2)
        for key, value in [
            ("sd_copy", False),
            ("repeat_refused", True),
            ("early_stop", 1),
            ("lv_returns", []),
            ("record_return_s", 19),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                pair.boundaries(dict(self.trace, **{key: value}), self.result, self.log)
        for bad in (self.log.splitlines()[0], self.log + "Z50_IIP_VIDEO_DMA n=10"):
            with self.assertRaises(ValueError):
                pair.boundaries(self.trace, self.result, bad)
        for key, value in [("keys", [1, 2]), ("movies", [{"path": "A"}] * 2), ("encoder_stops", [4])]:
            with self.assertRaises(ValueError):
                pair.boundaries(self.trace, dict(self.result, **{key: value}), self.log)

    def test_rearm_once(self):
        tr = json.loads((S206 / "25-again/qemu/trace.json").read_bytes())
        info = tr["uhd25"]
        event = tr["events"][-1]
        event["og"] = tuple(event["og"])
        event["row5"] = tuple(event["row5"])
        remote = Mock()
        memory = {PRM: bytes(4), 0x101247AC: struct.pack("<I", 6000 * 2268)}
        remote.memory.side_effect = lambda addr, length: memory[addr][:length]

        def send(cmd):
            header, blob = cmd.split(":")
            memory[int(header[1:].split(",")[0], 16)] = bytes.fromhex(blob)
            return "OK"

        remote.command.side_effect = send
        with tempfile.TemporaryDirectory() as temp:
            fixture = Fixture(ROOT, ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", Path(temp), SHADOW_MODE)
            fixture.info = info
            for change in (
                {"lock": 1},
                {"ready": 1},
                {"row5": ROW5[:-1]},
                {"prm_magic": 1},
                {"mode": 16},
            ):
                with self.assertRaises(ValueError):
                    pair.rearm(fixture, remote, dict(event, **change), self.trace)
            remote.command.assert_not_called()
            pair.rearm(fixture, remote, event, self.trace)
            self.assertEqual(memory[PRM], b"PRM1")
            self.assertIn("disarmed", self.trace["first_layout"])
            self.assertNotIn("disarmed", fixture.info)
            with self.assertRaises(ValueError):
                pair.rearm(fixture, remote, event, self.trace)

    def test_reject_single_clip(self):
        folder = S206 / "25-native/qemu"
        t, m = [json.loads((folder / name).read_bytes()) for name in ("trace.json", "movie.json")]
        self.assertFalse(pair.evaluate_pair(folder, t, m)["passed"])
