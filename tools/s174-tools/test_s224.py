"""Regression tests for the QEMU-only short-output geometry controls."""
import struct
import unittest
from unittest.mock import Mock, patch
from s214_stop import align
from s215_planes import BASE, descriptor, geometry, layout_check
from s224_guest import resize


class OutputTest(unittest.TestCase):
    def test_archived_descriptor_footprint(self):
        from s224_footprint import report
        rows = report()["cases"]
        self.assertEqual([(r["height"], r["guest_lines"], r["old_footprint_lines"])
                          for r in rows], [(2784, 2800, 2800), (2176, 2192, 2192),
                                           (1984, 2000, 4048)])

    def test_layout(self):
        for h, slot in ((2176, 14230528), (1984, 12986368)):
            g = geometry(4176, h)
            self.assertEqual(g["slot"], slot)
            y = BASE + 33 * slot
            raw = struct.pack("<10HII", 2, 4320, 4320, 4320, h+16, 4176, h,
                              128, 0, 0, y, y+g["delta"]).hex()
            a, b = descriptor(raw, g)
            self.assertEqual(layout_check(a, b, g, 34), 33)
            with self.assertRaises(ValueError):
                descriptor(raw, geometry(4176, 2784))
            for dy, dc in ((slot, slot), (0, 256), (128, 128)):
                with self.assertRaises(ValueError):
                    layout_check(a+dy, b+dc, g, 34)

    def test_level(self):
        for h, initial in ((2176, 51), (1984, 41)):
            r = Mock()
            buf = bytearray(104)
            struct.pack_into("<3H", buf, 2, 4176, h, 25)
            buf[10] = buf[40] = 12
            buf[97] = initial
            r.memory.return_value = buf
            with patch("s214_stop.write_ram") as wr:
                result = align(r, 0xc1d83174, False, h)
                self.assertEqual(result["level"], 51)
                if h == 2176:
                    wr.assert_not_called()
                else:
                    wr.assert_called_once_with(r, 0xc1d83174 + 97, bytes([51]))
                wr.reset_mock()
                for bad in (None, 2784, 1984 if h == 2176 else 2176):
                    with self.assertRaises(ValueError):
                        align(r, 0xc1d83174, False, bad)
                buf[97] = 52
                with self.assertRaises(ValueError):
                    align(r, 0xc1d83174, False, h)
                wr.assert_not_called()

    def test_wrong_guest(self):
        with self.assertRaises(ValueError):
            resize(bytearray(128), bytearray(4096), {}, 2176)
