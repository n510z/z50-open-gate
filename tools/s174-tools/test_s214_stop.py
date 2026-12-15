import unittest
from unittest.mock import Mock

from s214_report import OUT, load, replay, rows
from s214_stop import DRAIN, IIP, evf_address, sample
from s214_take import EXACT, NAME, ROW, ROW5, bounds, capture, layout, lc, pack


class StopTest(unittest.TestCase):
    def test_replay_physical(self):
        data = rows(OUT / "take25/stop.jsonl")
        result = replay(data)
        self.assertEqual(result["iip"], [59, 98])
        self.assertEqual(result["pending"], [77, 126])
        self.assertTrue(result["stalled_before_drain"])
        self.assertEqual(result["counter_order_violation"], result["samples"])
        self.assertFalse(replay(data[:-1])["stalled_before_drain"])
        data[0][1]["request"][2] = 0x190000
        self.assertFalse(replay(data)["stalled_before_drain"])

    def test_evf(self):
        tab = [2, 0xC0000000]
        ids = [0x1000001, 0x1000002]
        cb = evf_address(tab, ids[0])
        with self.assertRaises(ValueError):
            evf_address(tab, ids[1] + 1)
        mem = {
            0xC19013A8: tab,
            IIP: [ids[0]],
            DRAIN: [ids[1]],
            0xC1890864: [0, 0, 0x190000, 1],
            0xC1890930: [0, 0],
            cb: [0, 0, ids[0], 0, 0, 0x10000, 0, 0],
            cb + 32: [0, 0, ids[1], 0, 0, 0, 0, 0],
        }

        def read(a, n):
            return mem[a][:n]

        self.assertEqual(sample(read)["missing"], 0x180000)

        def moving(a, n):
            data = read(a, n)
            if a == 0xC1890864:
                mem[a][2] = 0
            return data

        self.assertIsNone(sample(moving)["missing"])
        mem[cb][2] = 0
        with self.assertRaises(ValueError):
            sample(read)

    def test_retired_before_io(self):
        with self.assertRaisesRegex(RuntimeError, "disabled"):
            capture(None, True)
        with self.assertRaisesRegex(lc.Fail, "disabled"):
            lc.apply(None, {"name": NAME})
        self.assertNotIn(NAME, lc.PREVIEW_BY_PROFILE)

    def test_allocation(self):
        m = load(OUT / "preflight/expanded.json")
        m["pools"] = {int(k): v for k, v in m["pools"].items()}
        self.assertEqual(bounds(m), load(OUT / "preflight/margins.json"))
        m["pools"][45][2] -= 1
        with self.assertRaisesRegex(ValueError, "Pool 0x2d shape mismatch"):
            bounds(m)

    def test_restoration(self):
        p = layout()[0]
        journal = [
            {"addr": a, "old": old, "new": new, "note": "row"}
            for kind, a, new, old, *_ in p["ops"]
            if kind != "prm" and a in lc.FULL_WORDS
        ]
        cam = Mock()
        cam.read.return_value = pack(*EXACT)
        cam.word.return_value = journal[0]["new"]
        lc._preview_restore(cam, {"journal": journal})
        self.assertEqual(cam.write.call_args_list[0].args, (ROW, pack(*ROW5)))
        self.assertEqual(cam.write.call_count, 2)
        cam.reset_mock()
        cam.read.return_value = pack(*ROW5)
        with self.assertRaises(lc.Fail):
            lc._preview_restore(cam, {"journal": journal})
        cam.write.assert_not_called()
