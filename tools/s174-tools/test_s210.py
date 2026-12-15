import unittest
from unittest.mock import Mock

import s208_open as g
import s210_nr as nr
from s208_wi import lc, pack, wi


class TestProfiles(unittest.TestCase):
    def test_no_mid_recording(self):
        with self.assertRaises(RuntimeError):
            g.capture(None, mid_size=True, padded=True, lower_rate=True)

    def test_native_policy(self):
        import s210_policy

        rows = s210_policy.probe()
        self.assertEqual(len(rows), 8)
        for item in rows:
            result = item["result"]
            wide = item["input_width"] == 3840
            enabled = wide and item["requested"]
            self.assertEqual(item["hits"], int(enabled))
            self.assertEqual(result[-2:], (72000000, 60000000) if enabled else (144000000, 120000000))
            if not item["gate"]:
                self.assertEqual(result[:7], (3840, 2160, 30000, 1001, 0, 1, 15))
            elif wide:
                self.assertEqual(result[:7], (3840, 2560, 25000, 1000, 0, 1, 12))

    def test_bitrate_only(self):
        normal = g.guard()
        lower = g.guard(lower_rate=True)
        self.assertEqual(lower["ops"][:-1], normal["ops"])
        a, af = lc.prm_page(normal)
        b, bf = lc.prm_page(lower)
        self.assertEqual(af, bf)
        self.assertEqual(b, a[:0xA00] + pack(72000000, 60000000) + a[0xA08:])
        self.assertEqual(b[0xA08:0xA0C], bytes(4))

    def test_table_probe(self):
        c = Mock()
        src = wi(nr.UHD30, 56)
        c.read.return_value = src
        j = nr.limits(c, None)
        self.assertEqual(len(j.rows), 1)
        self.assertEqual(j.rows[0][2:4], (pack(180000000, 150000000), pack(72000000, 60000000)))
        c.read.return_value = bytes(56)
        with self.assertRaises(RuntimeError):
            nr.limits(c, None)
        c.write.assert_not_called()
