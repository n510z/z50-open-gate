"""Independent WI paths, including negative controls for the S226 conclusions."""
import unittest
import s227_owners
import s227_timing
import s227_offset
import s227_d08
from s226_alt_profiles import d08_pack, POOL_2D_TOTAL


class Audit(unittest.TestCase):
    def test_owner_ambiguity(self):
        result = s227_owners.run()
        for bit, case in enumerate(("late_FE", "late_IIP_callback"),1):
            v = result[case]
            self.assertEqual(v["samples_matched"],26)
            self.assertEqual(v["queued_owner_mask_after_unlink"],bit)
            self.assertEqual(v["last"],dict(pending=126,iip=98,gap=28))
            self.assertEqual(v["after_synthetic_drain"],dict(pending=0,iip=0,gap=0))
        with self.assertRaises(ValueError):
            s227_owners.fit([(10,1,4)])

    def test_shadow_and_timer(self):
        report = s227_timing.run()
        self.assertEqual(report["literal_S226_with_55_sentinel"]["rate"],[0x55555555]*2)
        self.assertEqual(report["private_shadow_56"]["rate"],[32000,1000])
        self.assertEqual(report["private_shadow_56"]["timer_ticks"],[1562500,None,1562500])
        self.assertEqual(report["pcm_synthetic"]["group_bytes"],96000)
        self.assertEqual([r["reached_10275d68"] for r in report["gate"]],[True,False,True])

    def test_boundary_and_callback(self):
        report=s227_d08.report()
        self.assertFalse(report["hardware_width_limit_known"])
        r=next(r for r in report["rows"] if (r["width"],r["height"])==(4176,2784))
        for kind in ("irq","restart"):
            self.assertEqual(r[kind]["size"],334080)
            self.assertEqual(r[kind]["signals"],[128])
            self.assertTrue(all(x==[0,1] for x in r[kind]["callback_reads"]))
        self.assertIn([4,4],report["controls"]["type4"]["reads"])
        self.assertFalse(d08_pack(4097,2176)["exact"])
        with self.assertRaises(ValueError):
            d08_pack(0,2176)

    def test_shifted_consumer(self):
        report=s227_offset.run()
        self.assertTrue(all(x["ring"][1]==POOL_2D_TOTAL for x in report["snapshots"].values()))
        self.assertEqual(len(report["cases"]),8)
        for v in report["cases"]:
            self.assertEqual(v["ring_capacity_slots"],POOL_2D_TOTAL//v["slot"])
            if v["x"]==0:
                self.assertEqual(v["row_margin"],0)
                self.assertEqual(v["unchanged_qemu_x128_row_margin"],-128)
                self.assertEqual([int(x,16)+128 for x in v["reg43c"]],
                                 [int(x,16) for x in v["invalid_plus128_still_forwarded"]])
