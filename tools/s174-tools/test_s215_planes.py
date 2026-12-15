import struct
import unittest

from s215_planes import (
    BASE,
    DX,
    REPORTS,
    H,
    W,
    compare_registers,
    descriptor,
    geometry,
    hypothetical,
    layout_check,
    staged,
)


class Planes(unittest.TestCase):
    def setUp(self):
        self.g = geometry(W, H)

    def test_end_slots(self):
        for idx in (0, 33, 34):
            y = BASE + DX + self.g["slot"] * idx
            if idx == 34:
                with self.assertRaisesRegex(ValueError, "ring origin"):
                    layout_check(y, y + self.g["delta"], self.g, 34)
            else:
                self.assertEqual(layout_check(y, y + self.g["delta"], self.g, 34), idx)
        self.assertEqual(
            (self.g["row_margin"], self.g["y_to_uv_margin"], self.g["uv_tail_margin"]),
            (16, 86544, 44048),
        )
        with self.assertRaisesRegex(ValueError, "chroma offset"):
            layout_check(BASE + DX, BASE + DX + 4320 * 2800, self.g, 34)

    def test_descriptor_origin(self):
        def fixture(offset):
            return struct.pack(
                "<10HII",
                2,
                4320,
                4320,
                4320,
                2800,
                W,
                H,
                offset,
                0,
                0,
                BASE,
                BASE + self.g["delta"],
            ).hex()

        self.assertEqual(
            descriptor(fixture(128), self.g), (BASE + 128, BASE + 128 + self.g["delta"])
        )
        with self.assertRaisesRegex(ValueError, "descriptor fields"):
            descriptor(fixture(0), self.g)

    def test_staged(self):
        s = staged(REPORTS / "s214-evidence/take25", W)
        self.assertEqual(
            (s["slots"], s["ring_margin"], s["secondary_slot"]), (34, 7550976, 25165824)
        )
        self.assertFalse(geometry(3936, 2624)["pitch_over_4095"])
        self.assertTrue(geometry(3984, 2656)["pitch_over_4095"])
        self.assertFalse(geometry(3984, 2656)["slot_over_16MiB"])
        self.assertTrue(self.g["slot_over_16MiB"])

    def test_wrong_origin(self):
        self.assertEqual(
            hypothetical(4320 * 2800, 4320),
            {
                "early_bytes": 17408,
                "full_luma_lines_before_first_valid_chroma": 8,
                "unwritten_chroma_bytes_at_left_each_remaining_row": 128,
            },
        )
        self.assertEqual(hypothetical(self.g["delta"], 4320)["early_bytes"], 0)

    def test_narrow_register(self):
        log = (REPORTS / "s214-evidence/og25/devices.log").read_text(errors="replace")
        self.assertEqual(compare_registers(log)["0x480"], "0x400010e0")
        with self.assertRaisesRegex(ValueError, "AVC 0x480"):
            compare_registers(log.replace("0x400010e0", "0x400000e0"))
