"""Combine negative tests with observed live layouts and recording failures."""

import copy
import json
import unittest
from pathlib import Path

import s205_release as release
import s206_boot as boot
import s206_cycle as cycle
import s206_pool as imp
import s206_sensor as sensor
import s206_stop as stop

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports"


def trace(key):
    return json.loads((ROOT / key / "trace.json").read_bytes())


class TestContinuity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT / "s206-evidence/40-long/qemu"
        cls.log = (folder / "devices.log").read_text(errors="replace")
        cls.markers = json.loads((folder / "decoded.json").read_bytes())["markers"]

    def test_observed_repeat(self):
        (r,) = cycle.correlate(self.log, self.markers)["anomalies"]
        self.assertEqual((r["frame"], r["step"], r["marker"]), (489, 0, 15))
        self.assertTrue(r["same_descriptor"])
        self.assertEqual(r["previous_reads"], 1)

    def test_wi_inputs(self):
        inputs = cycle.check_writes(self.log, len(self.markers))
        self.assertEqual(inputs["matched"], 606)
        (dup,) = inputs["duplicates"]
        self.assertEqual(dup["frame"], 489)
        self.assertEqual([w["slot"] for w in dup["writes"]], [4, 8])
        self.assertEqual(dup["writes"][1]["ns"] - dup["writes"][0]["ns"], 352)
        for corrupted in (
            self.log.replace(
                "0x24070438 size=4 value=0x00000000", "0x24070438 size=4 value=0x00000001", 1
            ),
            self.log.replace(
                "0x2407043c size=4 value=0x8af00080", "0x2407043c size=4 value=0x8af00084", 1
            ),
        ):
            with self.assertRaises(ValueError):
                cycle.check_writes(corrupted, len(self.markers))

    def test_incomplete_or_changed_marker(self):
        for bad in (self.markers[:-1], self.markers[:488] + [16] + self.markers[489:]):
            with self.assertRaises(ValueError):
                cycle.correlate(self.log, bad)

    def test_unused_preload_requires_complete_evidence(self):
        folder = ROOT / "s206-evidence/25-again/qemu"
        log = (folder / "devices.log").read_text(errors="replace")
        markers = json.loads((folder / "decoded.json").read_bytes())["markers"]
        r = cycle.correlate(log, markers)
        self.assertEqual(r["anomalies"], [])
        self.assertEqual(
            r["unused_preloads"], [{"frame": 30, "old_order": 0, "new_order": 30, "y": "8af00080"}]
        )
        for bad in (
            log.replace("Z50_IIP_VIDEO_ROW seq=146", "missing"),
            log.replace("Z50_IIP_VIDEO_SLOT seq=152", "missing", 1),
            log.replace("age=8 repeat=0 replaced_unread=1", "age=8 repeat=1 replaced_unread=1"),
        ):
            self.assertTrue(cycle.correlate(bad, markers)["anomalies"])

    def test_wrap_and_gap(self):
        lines = [r for r in self.log.splitlines() if r.startswith("Z50_IIP_VIDEO_DMA ")]
        good = "\n".join(lines[:60])
        self.assertEqual(cycle.correlate(good, self.markers[:60])["anomalies"], [])
        skipped = good.replace(" order=59 ", " order=118 ")
        (gap,) = cycle.correlate(skipped, self.markers[:60])["anomalies"]
        self.assertEqual(gap["step"], 60)
        overwritten = good.replace(" replaced_unread=0", " replaced_unread=1", 1)
        (issue,) = cycle.correlate(overwritten, self.markers[:60])["anomalies"]
        self.assertTrue(issue["overwrote_unread"])


class TestRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tr = trace("s206-evidence/25-imp/qemu")
        cls.st = cls.tr["photo_exit"][0]

    def test_imp(self):
        st = self.st
        p = st["pools"]["27"]
        ref = st["imp_teardown"]
        self.assertEqual(imp.plan(p, ref["tag"], ref["child"]), imp.DELETE)
        self.assertEqual(ref["entry"], hex(imp.DELETE))
        self.assertEqual(self.tr["photo_exit"][1]["name"], "exit_1019091e")
        self.assertEqual(self.tr["photo_exit"][1]["r0"], "0x011b0000")
        self.assertTrue(release.photo_exit(self.tr)["confirmed"])
        self.assertFalse(release.photo_exit(trace("s205-evidence/25-restored/qemu"))["confirmed"])

    def test_held(self):
        for source, index in [
            ("runtime", 11),
            ("runtime", 16),
            ("runtime", 24),
            ("parent_record", 0),
            ("parent_record", 11),
            ("parent_record", 2),
            ("child", 5),
            ("child", 2),
        ]:
            with self.subTest(source=source, index=index):
                p = copy.deepcopy(self.st["pools"]["27"])
                child = self.st["imp_teardown"]["child"].copy()
                (child if source == "child" else p[source])[index] += 1
                with self.assertRaises(ValueError):
                    imp.plan(p, imp.TAG, child)

    def test_foreign(self):
        p = copy.deepcopy(self.st["pools"]["27"])
        with self.assertRaises(ValueError):
            imp.plan(p, 0x1220000, self.st["imp_teardown"]["child"])
        p["fixed_free"] = 1
        with self.assertRaises(ValueError):
            imp.plan(p, imp.TAG, self.st["imp_teardown"]["child"])

    def test_empty(self):
        p = copy.deepcopy(self.st["pools"]["27"])
        p["parent_record"][1:12] = [0] * 11
        self.assertEqual(imp.plan(p, 0, None), imp.CLOSE)
        p["runtime"][25] = 0
        self.assertIsNone(imp.plan(p, 0, None))

    def test_stop(self):
        good = stop.inspect_stop(self.tr)
        bad = stop.inspect_stop(trace("s205-evidence/25-stop-wait"))
        self.assertEqual(
            (good["reset_pending"], good["drain_gap"], good["outcome"]), (0, 0, "lv_return")
        )
        self.assertEqual(
            (bad["reset_pending"], bad["drain_gap"], bad["outcome"]), (1, 1, "pending_after_drain")
        )

    def test_start_counter_may_recover(self):
        tr = trace("s206-evidence/25-minute/qemu")
        r = stop.inspect_stop(tr)
        self.assertEqual((r["reset_pending"], r["first_encoder_gap"], r["drain_gap"]), (1, 0, 0))
        self.assertEqual(r["outcome"], "lv_return")
        self.assertTrue(release.photo_exit(tr)["confirmed"])

    def test_irq_read_time_is_not_pts(self):
        folder = ROOT / "s206-evidence/25-minute/qemu"
        log = (folder / "devices.log").read_text(errors="replace")
        j = cycle.read_jitter(log, 25, 1506)
        self.assertEqual(len(j["outliers"]), 8)
        self.assertLess(j["max_phase_ns"], 800000)
        self.assertLess(abs(j["end_phase_ns"]), 20000)
        with self.assertRaises(ValueError):
            cycle.read_jitter(log, 25, 1505)

    def test_boot(self):
        def stalled(key):
            samples = [e for e in trace(key)["events"] if e["name"] == "sample"]
            return any(boot.undrained_start(samples[i : i + 3]) for i in range(len(samples) - 2))

        self.assertTrue(stalled("s205-evidence/25-boot-timeout"))
        self.assertFalse(stalled("s206-evidence/25-imp/qemu"))
        self.assertFalse(stalled("s205-evidence/25-boot-fault"))

    def test_counters(self):
        self.assertEqual([v["frames"] for v in sensor.physical()], [1860, 198])
        owner = sensor.owner()
        self.assertEqual(owner["expanded"][:5], self.st["imp_teardown"]["child"][:5])
        self.assertEqual(owner["before"][:5], owner["reopened"][:5])

    def test_physical_open_gate_reference(self):
        refs = sensor.archived_open_gate()
        self.assertEqual([r["frames"] for r in refs], [1503, 1503])
        self.assertNotEqual(refs[0]["sha256"], refs[1]["sha256"])
        self.assertEqual(sensor.target_load(4176, 2784, 25, 3780)["macroblocks_s"], 1135350)
        self.assertEqual(sensor.target_load(3840, 2160, 40, 3174)["macroblocks_s"], 1296000)
