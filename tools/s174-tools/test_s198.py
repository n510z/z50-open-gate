import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from s190_uhd import WI, WIDE_LAB, checked
from s198_framing import framing, restart
from s198_ring import Context, ROOT, run, validate


class TestRing(unittest.TestCase):
    def test_production_of_descriptors(self):
        with TemporaryDirectory() as tmp:
            data = run(WIDE_LAB, Path(tmp))
        self.assertEqual(data["output"], (4096, 2736))
        self.assertEqual(data["slots_checked"], 35)
        self.assertEqual(data["descriptor"]["row_tail"], 16)
        self.assertEqual(data["region"]["free"], 11851776)
        self.assertEqual(data["secondary"]["slot"], 4096 * 2736 * 3 // 2)

    def test_do_not_accept_short_pitch_or_slot(self):
        d = bytearray(0x68)
        for pitch, slot in ((3984, 0x10B7800), (4240, 0xEB4400)):
            struct.pack_into("<8H", d, 0x1A, pitch, pitch, pitch, 2752, 4096, 2736, 128, 0)
            struct.pack_into("<2I", d, 0x2C, 0, (pitch * 2756 + 255) & ~255)
            with self.assertRaises(ValueError):
                validate(d, 0, slot, (4096, 2736))

    def test_native_restart_width(self):
        c = Context(bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)))
        self.assertTrue(restart(c, 4096, 2736)["representable"])
        self.assertEqual(restart(c, 4200, 2816)["read_mb"], [7, 176])
        self.assertFalse(restart(c, 4112, 2736)["representable"])

    def test_coverage_is_not_just_area(self):
        self.assertFalse(framing(10, 4, 3980, 2656, 7 / 5)["includes_centred_still"])
        self.assertFalse(framing(10, 4, 4180, 2792, 4 / 3)["inside_scene"])
        crop = framing(10, 6, 4180, 2792, 4 / 3)
        self.assertTrue(crop["inside_scene"] and crop["includes_centred_still"])
        self.assertGreater(min(crop["margin_lrtb"]), 2)
        self.assertFalse(framing(16, 6, 4180, 2792, 4 / 3)["includes_centred_still"])
