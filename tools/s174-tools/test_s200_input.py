"""Offline validation of WI's actual ARM producers. No camera calls."""

import struct
import unittest

from s190_uhd import BASE, PRM, REQUEST, STOCK, W2, WI, checked, parameters, tall_geometry
from s198_isp import Context, RAM, serialize
from s200_input import END, POOL, ROOT, ROW, SLOT, expand


class WiderInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        tall_geometry(image, W2, imp_y=2, large=True)
        cls.base = bytes(image)
        cls.w2 = parameters(checked(ROOT / "emulator/firmware/extracted/z50-eg-stock.bin", STOCK))
        cls.prm = bytearray(cls.w2)
        cls.info = expand(image, cls.prm)
        cls.image = bytes(image)

    def machine(self):
        c = Context(self.image)
        c.map(PRM, 0x20000)
        c.write(PRM, self.prm)
        c.word(REQUEST + 4, 0x3154474F)
        state, desc = RAM + 0x4000, RAM + 0x8000
        st = bytearray(0x4000)
        st[0] = 1
        st[0x491:0x493] = bytes((2, 2))
        c.write(state, st)
        return c, state, desc

    def test_raw_and_preview_restore(self):
        c, state, desc = self.machine()
        c.call(0x101244AA, (desc, state))
        self.assertEqual(struct.unpack("<3H", c.u.mem_read(desc + 2, 6)), (6304, 4200, 2816))
        self.assertEqual(c.call(0x1012464A, (state, 0)), 6304 * 2816)
        self.assertGreater(self.info["raw_slot"], 6304 * 2816)
        c.word(0x101247AC, 6000 * 2268)
        c.word(PRM, 0)
        c.call(0x101244AA, (desc, state))
        self.assertEqual(struct.unpack("<3H", c.u.mem_read(desc + 2, 6)), (6000, 4000, 2268))
        self.assertEqual(c.call(0x1012464A, (state, 0)), (6000 * 2268 + 511) & ~511)

    def test_native_writer_geometry(self):
        c, _, _ = self.machine()
        c.map(0x20069000, 4096)
        regs = serialize(c, self.prm)
        self.assertEqual(regs["horizontal"], ["0x106815e0", "0x90810", "0xec40000", "0x10680000"])
        self.assertEqual(regs["vertical"][1], "0xb00")
        self.assertEqual(regs["vertical"][6:], ["0x120004", "0x6660007"])

    def test_imp_and_downsampled_buffers(self):
        c, state, desc = self.machine()
        self.assertEqual(POOL + 2 * SLOT, END)
        for base in (POOL, POOL + SLOT):
            c.word(desc + 4, desc + 0x200)
            c.word(desc + 0x200, base)
            c.call(0x10126074, (desc, state, 0x1B))
            self.assertEqual(
                struct.unpack("<8H", c.u.mem_read(desc + 0x1A, 16)),
                (4192, 4192, 4184, 2796, 4184, 2796, 8, 4),
            )
            y, uv = struct.unpack("<2I", c.u.mem_read(desc + 0x2C, 8))
            self.assertEqual((y, uv), (base, base + 4192 * 2796))
            self.assertLessEqual(uv + 4192 * 2796, base + SLOT)
        self.assertEqual(self.info["isp_row"], ROW)
        c.call(0x10125AA4, (desc + 0x100, state))
        self.assertEqual(struct.unpack("<3H", c.u.mem_read(desc + 0x102, 6)), (1050, 704, 4736))
        # The second builder targets pool 0x24, separate from the
        # dynamically relocated 0x22 quarter-scale pool.
        ptr = c.read_word(0x11369B48 + 4 * 0x24)
        _, total, slot, _, start, _ = struct.unpack("<6I", c.u.mem_read(ptr, 24))
        self.assertEqual((total, slot, start), (0x1403400, 0x6ABC00, 0x88A4A400))
        c.word(desc + 0x204, desc + 0x300)
        c.word(desc + 0x300, start)
        c.call(0x10125DDA, (desc + 0x200, state))
        self.assertEqual(struct.unpack("<3H", c.u.mem_read(desc + 0x232, 6)), (525, 352, 1584))
        self.assertEqual(c.read_word(desc + 0x22C), start)
        second = c.read_word(desc + 0x240)
        self.assertEqual(second, start + (c.read_word(0x1012606C) & ~511))
        self.assertLessEqual(start + 4736 * 704, second)
        self.assertLessEqual(second + 1584 * 352, start + slot)

    def test_wrong_predecessor_leaves_both_buffers_intact(self):
        for addr in (0x11369544, 0x101247AC, 0x1136A304, 0x113690E8, 0x1136A0E8, None):
            wi = bytearray(self.base)
            page = bytearray(self.w2)
            if addr is not None:
                wi[addr - BASE] ^= 1
            else:
                page[0x36C] ^= 1
            before = bytes(wi), bytes(page)
            with self.assertRaises(ValueError):
                expand(wi, page)
            self.assertTrue(wi == before[0] and page == before[1])
