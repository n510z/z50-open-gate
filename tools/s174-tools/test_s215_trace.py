"""Replay checks use only archive files and the local WI reference."""

import json
import unittest

from s215_counters import load_wi
from s215_fault import observe
from s215_trace import OUT, fault, limits, selection


class Trace(unittest.TestCase):
    def test_instruction(self):
        image = load_wi()
        self.assertEqual(
            image[0x1012EE6A - 0x10020000 : 0x1012EE82 - 0x10020000].hex(),
            "d4f824090df1540e0023d0f800c0d0e95112dcf804000068",
        )

    def test_no_null_read(self):
        regs = {
            "r0": "0x0",
            "r4": "0xc2334b54",
            "r12": "0xc2b613d8",
            "r1": "0x23",
            "r2": "0x17",
        }
        table = {
            0xC2334B54 + 0x924: [0xC2000000],
            0xC2000000: [0xC2B613D8],
            0xC2B613D8: [1, 0, 0, 0, 0],
        }

        def read(a, n):
            self.assertNotEqual(a, 0)
            return table[a][:n]

        v = observe(read, regs)
        self.assertTrue(v["coherent"])
        self.assertEqual(v["payload"], [])
        table[0xC2B613D8][1] = 4
        self.assertFalse(observe(read, regs)["coherent"])

    def test_measured_div1(self):
        tr = json.loads((OUT / "div1/trace.json").read_bytes())
        detail = selection(tr["events"])
        self.assertEqual((detail["new"], detail["cached"]), (60, 0))
        self.assertIsNone(fault(tr)["diagnostic"])

    def test_stall(self):
        p = OUT / "hold5"
        tr = json.loads((p / "trace.json").read_bytes())
        detail = selection(tr["events"])
        self.assertEqual((detail["new"], detail["cached"]), (15, 9))
        self.assertEqual(
            fault(tr)["diagnostic"],
            {"pc": "1012EE80", "task": "LVIIP", "dfar": "00000000"},
        )
        data = limits((p / "devices.log").read_text(errors="replace"))
        self.assertFalse(data["complete"])
        self.assertEqual(data["skipped"], 20)

    def test_invalid_schedule(self):
        with self.assertRaises(ValueError):
            limits("Z50_IIP_REC_LIMIT tick=15 seq=10 divisor=5 hold=0")
        with self.assertRaises(ValueError):
            limits("Z50_IIP_REC_LIMIT tick=16 seq=10 divisor=5 hold=1")

    def test_pointer_period(self):
        events = []
        for i in range(30):
            events.append(
                {
                    "lviip": {
                        "data": 0xD0000000 + (i % 10) * 24,
                        "coherent": True,
                        "info": [i + 10 * (i >= 15)],
                        "head": i,
                    },
                    "wi_iip_queues": [0, 0, i],
                    "iip_frame": i,
                    "stop_count": i,
                    "prep": 3,
                    "wi_attempt_done": [i, i],
                }
            )
        result = fault({"events": events})
        self.assertEqual(result["pointer_period"], 10)
        self.assertEqual(result["jumps"], [{"a": 14, "b": 25, "q": 15}])
        events[-1]["lviip"]["data"] = 0
        result = fault({"events": events})
        self.assertIsNone(result["pointer_period"])
        self.assertEqual(result["null"], 1)

    def test_control_episode(self):
        rows = [
            f"Z50_IIP_REC_LIMIT tick={t} seq={t} divisor=1 hold=0"
            for t in range(15, 45)
        ]
        with_tail = rows + [rows[0].replace("seq=15", "seq=99")]
        self.assertEqual(limits("\n".join(with_tail))["extra_control_ticks"], 1)
        with self.assertRaises(ValueError):
            limits("\n".join(with_tail).replace("divisor=1", "divisor=2"))

    def test_full_pipeline_vs_decoded_mov(self):
        from s215_trace import inspect

        for name, n, unique, peak in (
            ("hold1", 51, 51, 2),
            ("fault2", 42, 30, 17),
            ("fault5", 45, 24, 26),
        ):
            with self.subTest(name=name):
                record = inspect(OUT / name)
                self.assertTrue(record["rec_return"])
                self.assertEqual(record["keys"], 2)
                self.assertEqual(record["encoder_stop_frames"], [n])
                self.assertEqual(record["dma_indices"], unique)
                self.assertEqual(record["selection"]["cached"], n - unique)
                self.assertEqual(record["repeat_reads"], n - unique)
                self.assertEqual(max(r["iip"] for r in record["pressure"]), peak)
                movie = record["movies"]["fat-001.mov"]
                self.assertEqual(movie["frames"], n)
                self.assertEqual(movie["distinct"], unique)
                self.assertEqual(movie["adjacent_repeats"], n - unique)
                if unique < n:
                    self.assertEqual(record["lviip"]["pointer_period"], 10)
                    self.assertEqual(record["lviip"]["pointer_steps"], [24])
                    self.assertEqual(record["lviip"]["null"], 0)
                    jumps = record["lviip"]["jumps"]
                    self.assertTrue(jumps)
                    self.assertTrue(
                        all(j["b"] - j["a"] == 11 and j["q"] > 10 for j in jumps)
                    )
