"""Run the actual WI classifier instructions on the 4176 lab image without USB."""

import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from unicorn.arm_const import (
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R4,
    UC_ARM_REG_R5,
    UC_ARM_REG_R6,
    UC_ARM_REG_R7,
    UC_ARM_REG_R8,
    UC_ARM_REG_R9,
)

from s185_record import chart_matches
from s190_uhd import EXACT_MODE, FULL_MODES, WI, Fixture, checked
from s198_ring import RAM, ROOT, Context
from s200_report import predict


class Output200(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp:
            fixture = Fixture(ROOT, ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", Path(tmp), "lab-full-4176")
            cls.ctx = Context(fixture.path.read_bytes())

    def test_thumb_classifiers(self):
        u = self.ctx.u
        for w, h in [
            (4176, 2784),
            (4175, 2784),
            (4177, 2784),
            (4176, 2752),
            (4096, 2736),
            (1280, 720),
            (1280, 1080),
            (1920, 1080),
            (3840, 2160),
            (4224, 2816),
        ]:
            u.mem_write(RAM + 10, struct.pack("<HH", w, h))
            u.reg_write(UC_ARM_REG_R5, RAM)
            u.emu_start(0x100B2E3B, 0x100B2ED2, count=30)
            self.assertEqual(u.reg_read(UC_ARM_REG_PC), 0x100B2ED2)
            self.assertEqual(
                u.reg_read(UC_ARM_REG_R6),
                2 if (w, h) == (4176, 2784) else 0 if (w, h) == (1280, 720) else 1,
            )
            for r in (UC_ARM_REG_R4, UC_ARM_REG_R7, UC_ARM_REG_R8):
                self.assertEqual(u.reg_read(r), 0)
            self.assertEqual(u.reg_read(UC_ARM_REG_R9), 1)
            u.reg_write(UC_ARM_REG_R0, RAM)
            u.reg_write(UC_ARM_REG_R1, w)
            u.reg_write(UC_ARM_REG_R4, 1)
            u.reg_write(UC_ARM_REG_R6, 1)
            u.mem_write(RAM, b"\xff")
            u.emu_start(0x100B2F51, 0x100B2F6E, count=20)
            self.assertEqual(u.reg_read(UC_ARM_REG_PC), 0x100B2F6E)
            self.assertEqual(u.mem_read(RAM, 1)[0], 2 if w == 4176 else 0 if w == 1280 else 1)
            self.assertEqual(u.reg_read(UC_ARM_REG_R6), 1)

    def test_nominal_coverage(self):
        chart = {
            "source_size": [5600, 3728],
            "x": {"visible_percent": 100 * 4180 / 4200, "source_edges_px": [40 / 3, 5600 - 40 / 3]},
            "y": {"visible_percent": 100 * 3723 / 3728, "source_edges_px": [2, 3725]},
        }
        self.assertTrue(chart_matches(chart, 3723, 4180, top=2, full_width=4200))
        self.assertFalse(chart_matches(chart, 3723, 4180, top=2))
        chart["y"]["source_edges_px"] = [7, 3730]
        self.assertFalse(chart_matches(chart, 3723, 4180, top=2, full_width=4200))

    def test_4176_is_largest_aligned_3_2_mode_inside_input(self):
        w, h = FULL_MODES["lab-full-4176"]
        self.assertEqual((w % 16, h % 16, w * 2 - h * 3), (0, 0, 0))
        self.assertTrue(w <= 4180 and h <= 2792)
        self.assertLess(4180, w + 48)

    def test_exact_scaler_fits_with_same_stride(self):
        path = ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
        img = bytes(checked(path, WI))
        layouts = []
        for profile in ("lab-full-4176", EXACT_MODE):
            with TemporaryDirectory() as tmp:
                fixture = Fixture(ROOT, path, Path(tmp), profile)
                p = fixture.info
                crop = p["isp_row"][4:6]
                rect = [p["imp_x"], p["imp_y"], crop[0] + 4, crop[1] + 4]
                result = predict(
                    img, dict(p, profile=profile, output=FULL_MODES[profile], imp={"rect": rect})
                )
                margin = result["imp_margin_lrtb"]
                if profile == EXACT_MODE:
                    self.assertEqual(crop[0] * 2, crop[1] * 3)
                    self.assertGreaterEqual(min(margin), 2)
                else:
                    self.assertLess(max(margin[:2]), 0)
                self.assertEqual((rect[2] + 15) & ~15, 4192)
                layouts.append((p["pool1b"], p["raw_size"], p["output_experiment"]["slot"]))
        self.assertEqual(layouts[0], layouts[1])
