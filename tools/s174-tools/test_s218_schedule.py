import unittest

from s218_schedule import (
    descriptor_prefix,
    jobs,
    pacing,
    publications,
    recovery,
    retention,
    transfers,
)


def event(stage, tick, tag=6, header=6):
    return {
        "prep": 3,
        "iip_frame": tick,
        "wi_iip_queues": [0, 0, 7],
        "grid_job": {"stage": stage, "job": 100, "tag": tag, "header": [header]},
    }


class Schedule(unittest.TestCase):
    def test_probe_duplicate(self):
        hit = {"mode": 16, "encoder_input": "00" * 28, "name": "probe", "iip_frame": 3}
        push = {"wi_push": [20, 10, 0, 32, 0, 32]}
        next_hit = {**hit, "encoder_input": "00" * 20 + "01" + "00" * 7}
        second = {"wi_push": [20, 10, 1, 32, 0, 32]}
        report = descriptor_prefix([hit, hit, push, next_hit, second], 2)
        self.assertEqual(report["checked_prefix"], 2)
        self.assertEqual(report["extra_observations"][0]["position"], 1)
        with self.assertRaises(ValueError):
            descriptor_prefix([hit, push, hit, second], 2)

    def test_release_during_submission(self):
        events = [event("submit", 7)]
        for i in range(9):
            events.extend(
                [{"grid_job": {"stage": "release"}}, event("submit", 8 + i, tag=7 + i)]
            )
        events.extend([{"grid_job": {"stage": "release"}}, event("use", 17, header=16)])
        grid = jobs(events)
        self.assertEqual(grid[0]["later_submits"], 9)
        self.assertEqual(grid[0]["later_releases"], 10)
        self.assertEqual(retention(grid)["at_risk"]["10"], [6])
        self.assertEqual(retention(grid)["at_risk"]["16"], [])

    def test_slot_sequence(self):
        slot = "Z50_IIP_VIDEO_SLOT seq=6 row=4 slot=1 mask=2 y=8000 delta=200"
        dma = "Z50_IIP_VIDEO_DMA seq=6 y=8080 uv=8280 submitted=1 repeat=0"
        self.assertEqual(publications(slot + "\n" + dma)["matched_dma"], 1)
        for bad in (dma.replace("seq=6", "seq=7"), dma.replace("8280", "8288")):
            with self.assertRaises(ValueError):
                publications(slot + "\n" + bad)
        with self.assertRaises(ValueError):
            publications(dma + "\n" + slot)

    def test_live_identity(self):
        submit = event("submit", 7)
        use = event("use", 12, header=16)
        result = jobs([submit, use])
        self.assertEqual(result[0]["delay"], 5)
        self.assertFalse(result[0]["grid_match"])
        for events in (
            [submit, event("use", 8, tag=16)],
            [submit, event("finish", 10), use],
            [submit, event("use", 6)],
        ):
            with self.assertRaises(ValueError):
                jobs(events)

    def test_addresses(self):
        push = {
            "wi_push": [20, 10, 256, 32, 512, 32],
            "iip_frame": 4,
            "wi_attempt_done": [0, 0],
        }
        pair = {"y": "100", "uv": "200"}
        fresh = {"wi_source": "new", "iip_frame": 6}
        cached = {"wi_source": "cached", "iip_frame": 7}
        events = [push, fresh, cached]
        size = [20, 10, 32]
        got = transfers(events, [pair, pair], size)
        self.assertEqual(got["taken"], 1)
        self.assertEqual(got["rows"][0]["delay"], 2)
        for k in ("y", "uv"):
            for n in (0, 1):
                writes = [pair.copy(), pair.copy()]
                writes[n][k] = "300"
                with self.assertRaises(ValueError):
                    transfers(events, writes, size)
        with self.assertRaises(ValueError):
            transfers([push, cached], [pair], size)

    def test_hold(self):
        rows = []
        for tick in range(15, 45):
            rows.append(
                f"Z50_IIP_REC_LIMIT tick={tick} seq={tick} divisor=2 hold={tick % 2}"
            )
            if tick % 2:
                rows.append(
                    f"Z50_IIP_RECOVER seq={tick + 1} from={tick} pending=03 events=0c out=03 fe={tick} ns={tick * 100}"
                )
        log = "\n".join(rows)
        self.assertEqual(recovery(log, "late")["completed_both"], 15)
        for bad in (
            log.replace("from=15", "from=13"),
            log.replace("events=0c", "events=1c"),
        ):
            with self.assertRaises(ValueError):
                recovery(bad, "late")
        with self.assertRaises(ValueError):
            recovery(log, "pace")

    def test_time(self):
        log = """Z50_H264_PICTURE n=1 ns=0
Z50_H264_PICTURE n=2 ns=25000000
Z50_H264_PACE wait=2 depth=1 ns=50000000
Z50_H264_PACE resume=2 depth=3 ns=75000000
Z50_H264_PICTURE n=3 ns=75000000"""
        got = pacing(log, 40)
        self.assertEqual(got["overrun_ms"], 25)
        self.assertAlmostEqual(got["effective_fps"], 80 / 3)
        self.assertFalse(got["delays"][0]["timeout"])
        with self.assertRaises(ValueError):
            pacing(log.replace("resume=2", "resume=3"), 40)
