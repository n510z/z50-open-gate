import json
import unittest

from s206_boot import stalled_fe
from s207_repeat import published_slots
from s215_trace import limits
from s221_duration import ranges
from s222_bursts import OUT, windows
from s222_hardware import observation


class BurstTests(unittest.TestCase):
    def test_physical_poll_order(self):
        from s222_stock import brackets

        row = {
            "pending_before": [1, 2, 5],
            "iip": [2, 3, 6],
            "pending_after": [3, 4, 6],
            "other_pending": [4, 5, 0],
        }
        self.assertEqual(brackets([row])["changed_between_reads"], 1)
        row["pending_after"][0] = 2.5
        with self.assertRaises(ValueError):
            brackets([row])

    def test_native_cases(self):
        from s222_return import run
        from s222_width import ROOT, WI, checked, matrix

        image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
        rows = matrix(image)["controls"]
        (odd,) = [r for r in rows if not r["exact_block_count"]]
        self.assertEqual((odd["mb_frame"], odd["wi_c80"]), (32385, 32384))
        self.assertEqual(rows[4]["wi_c80"], 32364)
        branches = run(image)["cases"]
        self.assertEqual(len(branches), 48)
        self.assertEqual(sum(bool(b["writes"]) for b in branches), 12)

    def test_rescan(self):
        log = """Z50_IIP_VIDEO_SLOT seq=448 row=0 slot=1 mask=2 y=8af00000 delta=00b8d600
Z50_IIP_DEFER seq=448 row=0 y=8af00080
Z50_IIP_VIDEO_ROW seq=449 ch=0 row=0 mask=11f slots=0/8af00000/0
Z50_IIP_RESCAN seq=449 row=0 y=8af00080"""
        self.assertEqual(published_slots(log, 25), [(449, 0x8AF00080, 0x8BA8D680)])
        for bad in [
            log.replace("449", "456"),
            log.replace("ch=0", "ch=1"),
            log.replace("/8af00000", "/8b000000"),
            log.rsplit("\n", 1)[0],
            log + "\n" + log.splitlines()[-1],
        ]:
            with self.assertRaises(ValueError):
                published_slots(bad, 25)
        with self.assertRaises(ValueError):
            published_slots(log, 40)

    def test_intervals(self):
        log, events = [], []
        for tick in range(15, 195):
            if (tick - 15) % 60 < 30:
                log.append(
                    f"Z50_IIP_REC_LIMIT tick={tick} seq={tick + 5} divisor=2 hold={tick % 2}"
                )
                if tick % 2:
                    log.append(
                        f"Z50_IIP_RECOVER seq={tick + 6} from={tick + 5} pending=1 events=4 out=f1 fe={tick}"
                    )
            events.append(
                {
                    "grid_job": {"stage": "use"},
                    "prep": 3,
                    "iip_frame": tick,
                    "wi_iip_queues": [0, 0, 2],
                    "stop_count": 3,
                }
            )
        log = "\n".join(log)
        self.assertEqual(limits(log, 3)["skipped"], 45)
        report = windows(log, events)
        self.assertEqual([x["uses"] for x in report], [30] * 6)
        self.assertEqual(report[-1]["pending_minus_iip"], [1, 1])
        for bad in (
            log.replace("tick=75 ", "tick=74 "),
            log.replace("from=140 ", "from=141 "),
            log.replace("fe=135", "fe=136"),
            log.replace("events=4", "events=0"),
            log.replace("tick=164 ", "tick=169 "),
            log.replace("out=f1", "out=0"),
        ):
            with self.assertRaises(ValueError):
                windows(bad, events)
        with self.assertRaises(ValueError):
            limits(log)
        with self.assertRaises(ValueError):
            windows(log, events[:150])

    def test_boot(self):
        rows = [
            json.loads(x) for x in (OUT / "boot40/events.log").read_bytes().splitlines()
        ]
        samples = [e for e in rows if e["name"] == "sample"]
        episodes = [
            samples[i - 2 : i + 1]
            for i in range(2, len(samples))
            if stalled_fe(samples[i - 2 : i + 1])
        ]
        first = episodes[0]
        self.assertEqual(first[2]["fe_pending"], 547)
        for k, v in {
            "ready": 1,
            "mode": 25,
            "fe_pending": 0,
            "queue": 4,
            "prep": 1,
            "rec_state": 1,
            "key_request": True,
            "allocated": 2,
        }.items():
            self.assertFalse(stalled_fe([first[0], dict(first[1], **{k: v}), first[2]]))

    def test_tail_and_ring(self):
        self.assertEqual(ranges([7] * 2400 + [10] * 15, 40)[-1]["count"], 15)
        self.assertEqual(observation(28, 20, 25, [4, 0], [0, 29])["input_used"], 1)
        with self.assertRaises(ValueError):
            observation(1, 1, 1, [1, 1], [30, 0])
