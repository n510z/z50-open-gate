"""S203 on saved traces and camera fixtures. No USB."""

import unittest
from unittest.mock import patch

import s201_capacity as p
import s203_refs as r
from s202_chart import PERIOD
from s202_ring import inspect_ring, load, verify_stop
from test_s201_capacity import Replay


class ReserveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load(r.OUT, "capacity")
        cls.plan = load(r.PLAN203, "plan")
        cls.events = load(r.RUN, "trace")["events"]
        cls.log = (r.RUN / "devices.log").read_text(errors="replace")

    def test_profiles(self):
        self.assertEqual(p.verify_map()[46][2], 17440768)
        self.assertEqual(p.verify_map(reserve=True)[46][2], 23252992)
        self.assertEqual(p.RESERVE_SHA, r.SHA)
        self.assertEqual(
            [x["margin_if_422"] for x in self.data["secondary"]], [1024] * 2 + [6664192] * 2
        )
        self.assertEqual(
            [x["slack"]["input_pitch420"] for x in r.budgets(r.LIMITS)], [6842880, 17655296]
        )

    def test_overlap(self):
        pools = r.poolmap(p.checked(r.PLAN203 / "uhd25.lab", r.SHA))
        self.assertEqual(r.validate_pools(pools, self.plan), 79618048)
        for base in [r.REF0, r.REF1, self.plan["secondary"]["start"], self.plan["pool34"]["base"]]:
            with self.assertRaises(ValueError):
                r.validate_pools({**pools, 99: (base - 4, base + 4, 8)}, self.plan)

    def test_registers(self):
        expected = self.data["registers"]
        self.assertEqual(r.register_check(self.log, expected), expected)
        for addr, val in expected.items():
            for changed in (self.log.replace(addr, "0x24070fff"), self.log.replace(val, "0x12345678")):
                with self.assertRaises(ValueError):
                    r.register_check(changed, expected)

    def test_stop_drain(self):
        rows, count = inspect_ring(self.log, self.events, self.plan, PERIOD)
        req = [e for e in self.events if e.get("encoder_input") and e.get("mode") == 16]
        self.assertEqual((len(rows), count), (171, 183))
        self.assertEqual(verify_stop(req, rows, allow_drain=True, events=self.events), 1)
        with self.assertRaises(ValueError):
            verify_stop(req, rows, allow_drain=True)
        with self.assertRaises(ValueError):
            verify_stop(req, rows, events=self.events)
        with self.assertRaises(ValueError):
            verify_stop(req, rows[:-2], allow_drain=True, events=self.events)
        rows[-1]["dma_sequence"] += 1
        with self.assertRaises(ValueError):
            verify_stop(req, rows, allow_drain=True, events=self.events)

    def test_rollback(self):
        for failure in range(9):
            c = Replay(failure)
            result = {}
            with (
                self.subTest(failure=failure),
                patch.object(p, "snapshot", lambda _, c=c: c.child),
                patch.object(p.time, "sleep"),
            ):
                if failure:
                    with self.assertRaises(IOError):
                        p.run(c, c, result.__setitem__, True, reserve=True)
                else:
                    p.run(c, c, result.__setitem__, True, reserve=True)
                    self.assertEqual(
                        result["expanded"]["pools"][46][1:4], [0xB8BC7000, 46505984, 23252992]
                    )
                self.assertEqual(c.mem, c.original)
                self.assertEqual((c.prop(p.SIZE), c.prop(p.APP)), (0, 0))
                self.assertTrue(result["recheck"]["restored"])
