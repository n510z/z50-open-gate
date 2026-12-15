import json
import unittest

from s207_repeat import prove_preroll
from s221_check import OUT, retirement
from s221_chroma import sps


class Chromas(unittest.TestCase):
    def test_sps(self):
        for profile, flags, fmt in ((100, 0b10101100, 1), (122, 0b10111100, 2), (66, 0x80, 1)):
            data = bytes([1, profile, 0, 41, 255, 225, 0, 5, 103, profile, 0, 41, flags])
            self.assertEqual(sps(data), (profile, 41, fmt, 8, 8))
            for bad in (
                data[:-1],
                data[:5] + bytes([226]) + data[6:],
                data[:8] + b"\x68" + data[9:],
                data[:-1] + b"\0",
            ):
                with self.assertRaises(ValueError):
                    sps(bad)


class ProductionOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = OUT / "guard25"
        tr = json.loads((path / "trace.json").read_bytes())
        cls.events = tr["events"][tr["lv_returns"][0]["event_count"] :]
        cls.part = (path / "devices.log").read_text().split("Z50_H264_STOP ")[1]

    def test_verified(self):
        self.assertEqual(prove_preroll(self.part, self.events, 25, 51)["discarded_before_wi"], 3)
        self.assertEqual(retirement(self.part, 51, 54)["first_order"], 71)

    def test_cannot_hide_an_active_drop(self):
        for a, b in (
            ("prev=68 ", "prev=71 "),
            ("old=294 order=98", "old=293 order=98"),
            ("seq=294 row=2 slot=1", "seq=294 row=4 slot=1"),
            (
                "seq=294 row=3 slot=1 mask=2 y=8e2fcc00 delta=00b8d600",
                "seq=294 row=3 slot=1 mask=2 y=8e2fcc00 delta=00b8d680",
            ),
            ("Z50_IIP_OVERWRITE seq=325", "unlogged seq=325"),
            ("order=71 age", "order=70 age"),
        ):
            with self.subTest(a=a):
                self.assertIn(a, self.part)
                with self.assertRaises(ValueError):
                    prove_preroll(self.part.replace(a, b, 1), self.events, 25, 51)

    def test_old_restart_cannot_retire_live_slot(self):
        for a, b in (
            ("copied=54", "copied=53"),
            ("old=211 order=58", "old=222 order=58"),
            ("order=58 ", "order=71 "),
        ):
            self.assertIn(a, self.part)
            with self.assertRaises(ValueError):
                retirement(self.part.replace(a, b, 1), 51, 54)


class RestartDrain(unittest.TestCase):
    def test_startup_is_not_drain(self):
        from s206_stop import inspect_stop

        tr = json.loads((OUT / "base25/trace.json").read_bytes())
        rows = tr["events"][tr["lv_returns"][0]["event_count"] :]
        tr["events"] = rows
        with self.assertRaisesRegex(ValueError, "queue topology"):
            inspect_stop(tr)
        stop = inspect_stop(tr, verified_restart=True)
        self.assertEqual(stop["drain_gap"], 0)
        self.assertEqual(stop["restart_transition"]["ticks"], 1)
        probes = [x for x in rows if x["name"] == "0x102bed12" and x["prep"] == 3]
        done = next(x for x in rows if x["name"] == "0x10209718" and x["prep"] == 6)
        for e, key, bad in [
            (probes[1], "wi_attempt_done", probes[0]["wi_attempt_done"]),
            (probes[1], "wi_iip_queues", [1, 0, 1]),
            (probes[1], "error_mask", 1),
            (probes[1], "iip_frame", probes[0]["iip_frame"] + 2),
            (done, "wi_iip_queues", [1, 0, 1]),
        ]:
            with self.subTest(key=key):
                old = e[key]
                e[key] = bad
                with self.assertRaises(ValueError):
                    inspect_stop(tr, verified_restart=True)
                e[key] = old


if __name__ == "__main__":
    unittest.main()
