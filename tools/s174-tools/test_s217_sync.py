import unittest

from s217_check import waits
from s217_demand import predict
from s217_refill import arrival

EVENTS = [
    "Z50_AVC_IIP_WAIT frame=7 y=90000080 uv=90002080 ns=100",
    "Z50_IIP_VIDEO_SLOT seq=5 row=2 slot=1 mask=2 y=90000000 delta=00002000",
    "Z50_AVC_IIP_READY frame=7 ns=10000100",
    "Z50_H264_PICTURE n=8 ns=10000100",
    "Z50_IIP_VIDEO_DMA n=8 seq=5 input=4 y=90000080 uv=90002080 repeat=0",
]


class SyncTests(unittest.TestCase):
    def test_bank_shortfall(self):
        def event(i, count):
            return {
                "wi_attempt_done": [count, 0],
                "wi_banks": [0] * 5 + [i * 3],
                "wi_iip_queues": [0, 0, 3],
            }

        groups, cached = predict(
            [event(i, count) for i, count in enumerate((4, 6, 8, 8, 11, 15))]
        )
        self.assertEqual(cached, [9, 10, 11, 12])
        self.assertEqual([g["available"] for g in groups], [4, 3, 2, 0, 3, 4])
        for bad in ([event(1, 3)], [event(0, 3), event(1, 2)], [event(0, 30)]):
            with self.assertRaises(ValueError):
                predict(bad)

    def test_exact_slot(self):
        self.assertEqual(waits("\n".join(EVENTS), 25)[0]["elapsed_ns"], 10000000)
        self.assertEqual(waits("", 40), [])

    def test_rejections(self):
        for i, old, new in [
            (1, "mask=2", "mask=0"),
            (1, "2000", "2040"),
            (2, "10000100", "50000101"),
            (2, "READY", "TIMEOUT"),
            (3, "n=8", "n=9"),
            (4, "repeat=0", "repeat=1"),
            (4, "seq=5", "seq=6"),
            (4, "90000080", "90000000"),
        ]:
            lines = EVENTS.copy()
            lines[i] = lines[i].replace(old, new)
            with self.subTest(new=new), self.assertRaises(ValueError):
                waits("\n".join(lines), 40)
        for i in range(1, 5):
            with self.assertRaises(ValueError):
                waits("\n".join(EVENTS[:i]), 25)

    def test_schedules(self):
        self.assertEqual(
            [k for k in range(1, 61) if not arrival(k, "burst")], list(range(15, 45, 2))
        )
        self.assertEqual(sum(arrival(i, "sustained") for i in range(1, 121)), 96)
