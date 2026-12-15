"""Offline stock baselines and the WI task statistics display."""
import unittest
import s227_cpu
import s227_stock


class Stock(unittest.TestCase):
    def test_monitor_fixture(self):
        image=(s227_cpu.ROOT/"mv10/apps/out/usbw/EG1630WI.BIN").read_bytes()
        report=s227_cpu.probe(image)
        self.assertEqual([x['percent'] for x in report["synthetic_output"]],[12.5,50.1,2.0,100.0])
        with self.assertRaises(ValueError):
            s227_cpu.probe(image[:32])

    def test_stock_files(self):
        info=s227_stock.baseline()
        self.assertEqual((info["polls"],info["frames"]),(374,1272))
        self.assertIsNone(info["cpu"]["rec_cpu_busy_percent"])
        self.assertEqual(info["histograms"]["out_ring"],{0:374})
        self.assertEqual(info["histograms"]["iip"],{5:96,6:278})
        self.assertEqual(len({c["mov_sha256"] for c in info["clips"]}),5)
        self.assertTrue(all(v["queues"]["attempt_minus_done"]==[9,10] for v in info["clips"]))
        self.assertEqual({v["avc"]["level_idc"] for v in info["clips"]},{51})
        self.assertEqual({v["avc"]["entropy"] for v in info["clips"]},{"CAVLC"})
