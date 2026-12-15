"""Captured WI cross-checks and negative controls for paired REC."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from s185_movie import session_stamps
from s186_date import analyze, event_dates
from s206_stop import inspect_stop
from s207_repeat import checked_creation
from s225_returns import audit, reconcile

ROOT = Path(__file__).resolve().parents[2]/"emulator/reports/s224-evidence"


class OwnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = ROOT.with_name("s225-evidence")
        cls.trace = json.loads((cls.folder/"height2176/trace.json").read_bytes())
        cls.rows = cls.trace["events"][:cls.trace["lv_returns"][0]["event_count"]]

    def test_every_counter_write_and_final_owner(self):
        clips = audit(self.trace)
        self.assertEqual([c["descriptors"] for c in clips], [78,80])
        self.assertEqual([c["final_by_bit1"] for c in clips], [31,66])
        for c in clips:
            self.assertTrue(c["zero"])
            self.assertEqual(c["drain"]["detached"], [])
            self.assertEqual(c["drain"]["pending"], 2)
            self.assertEqual(c["final_by_bit1"]+c["final_by_bit2"], c["descriptors"])

    def test_bad_release(self):
        info = reconcile(self.rows)
        item = info["records"][3]
        self.assertEqual(item["remaining"],1)
        for i,change in [
            (item["finish"], {"grid_job":dict(self.rows[item["finish"]]["grid_job"],tag=8)}),
            (item["clear1"], {"descriptor_mask":3}),
            (item["add1"], {"descriptor_seq":3}),
            (item["dec"], {"saved_lr":"0x10142c21"}),
            (item["inc"], {"stop_count":99}),
            (info["drain"]["event"], {"wi_iip_queues":[0,0,1]}),
        ]:
            with self.subTest(i=i):
                events = self.rows.copy()
                events[i] = dict(events[i],**change)
                with self.assertRaises(ValueError):
                    reconcile(events)
        with self.assertRaises(ValueError):
            reconcile(self.rows[:info["records"][-1]["dec"]])

    def test_callback_can_lag_second_release(self):
        trace = json.loads((self.folder/"height1984/trace.json").read_bytes())
        split = trace["lv_returns"][0]["event_count"]
        first = reconcile(trace["events"][:split])
        rec = first["records"][14]
        self.assertLess(rec["clear2"],rec["clear1"])
        self.assertEqual(rec["remaining"],1)
        # The second start timed out before any video reached the encoder.
        with self.assertRaises(ValueError):
            reconcile(trace["events"][split:])

    def test_reference_limits_and_reset(self):
        from s225_capacity import inspect, report
        result = report(self.folder/"height2176")
        self.assertFalse(result["hardware_dma_extent_measured"])
        self.assertEqual(result["estimated_slack"],[5909760,16722176])
        self.assertEqual(result["input_reduction_vs_guard"],1198080)
        self.assertEqual([r["valid_size"] for r in result["qemu"]],[68,67])
        events = [e for e in self.rows if e["name"] == "0x102772ee"
                  and e["mode"] == 16 and "encoder_input" in e]
        for index in (4,5,8,9,11):
            altered = deepcopy(events[-1])
            altered["wi_avc_buffers"][index] ^= 1
            with self.assertRaises(ValueError):
                inspect(events[:-1]+[altered],result["input_bytes"])


class PairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT/"height1984"
        cls.trace = json.loads((folder/"trace.json").read_bytes())
        cls.cut = cls.trace["lv_returns"][0]["event_count"]
        movie = cls.trace["fat"]["movies"][0]
        cls.dates = event_dates(movie, cls.trace["events"][:cls.cut])
        cls.dates.update(analyze(folder/movie["file"]))

    def test_native_and_directory(self):
        self.assertIsNone(self.dates["verified_local"])
        self.assertEqual(checked_creation(self.dates,25),("2026-12-14T19:25:19",11,True))
        self.assertEqual(session_stamps(self.trace,0),self.dates["wi_stamps"])
        self.assertNotEqual(session_stamps(self.trace,1),self.dates["wi_stamps"])
        self.assertEqual(session_stamps(self.trace,2),[])
        for value in [4,100,200,None]:
            d=deepcopy(self.dates)
            d["fat_times"]["creation_10ms"]=value
            with self.assertRaises(ValueError):
                checked_creation(d,25)
        for key in ("dcf_results","descriptors","headers"):
            with self.assertRaises(ValueError):
                checked_creation(dict(self.dates, **{key:[]}),25)

    def test_push_during_restart(self):
        rows = self.trace["events"][self.cut:]
        tr = dict(self.trace, events=rows)
        with self.assertRaises(ValueError):
            inspect_stop(tr)
        check = inspect_stop(tr,verified_restart=True)
        self.assertTrue(check["restart_transition"]["interleaved_push"])
        first = next(i for i,e in enumerate(rows) if e["name"]=="0x102bed12" and e["prep"]==3)
        push = next(i for i,e in enumerate(rows) if i>first and "wi_push" in e)
        encoder = [i for i,e in enumerate(rows) if i>=first and e["name"]=="0x102bed12"]
        for i,key,bad in [(push,"wi_push",None), (push,"error_mask",1),
                           (push,"iip_frame",rows[push]["iip_frame"]+1),
                           (encoder[1],"wi_iip_queues",[1,0,2]),
                           (encoder[2],"wi_attempt_done",[11,1]), (encoder[2],"stop_count",3)]:
            altered = rows.copy()
            altered[i] = dict(rows[i], **{key:bad})
            with self.assertRaises(ValueError):
                inspect_stop(dict(tr,events=altered),verified_restart=True)

    def test_strict_stop_preserved(self):
        tr = json.loads((ROOT/"height2176/trace.json").read_bytes())
        first = tr["events"][:tr["lv_returns"][0]["event_count"]]
        self.assertEqual(inspect_stop(dict(tr,events=first))["drain_gap"],1)
