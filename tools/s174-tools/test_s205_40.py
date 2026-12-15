"""Run the recorder's actual Thumb routines against the disposable image."""

import struct
import unittest
from pathlib import Path

from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R2,
    UC_ARM_REG_SP,
)

from s190_uhd import BASE, WI, checked
from s205_40 import patch_guest


class ClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        raw = checked(root / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        image = patch_guest(raw)
        cls.cpu = m = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for addr in (0x10248000, 0x10249000, 0x10277000, 0x10463000, 0x104F5000, 0x10276000):
            m.mem_map(addr, 4096)
            m.mem_write(addr, bytes(image[addr - BASE : addr - BASE + 4096]))
        m.mem_map(0x30000000, 0x10000)
        m.mem_map(0xC1F76000, 8192)
        m.mem_map(0xC1F6A000, 4096)
        m.mem_write(0xC1F777B0, struct.pack("<HHIIIHH", 3840, 2160, 40000, 1000, 0, 1, 20))
        cls.out = 0x30003000

    def call(self, addr, r0=0):
        m = self.cpu
        for reg, value in (
            (UC_ARM_REG_R0, r0),
            (UC_ARM_REG_R1, 2),
            (UC_ARM_REG_R2, self.out),
            (UC_ARM_REG_SP, 0x3000F000),
            (UC_ARM_REG_LR, 0x30000001),
        ):
            m.reg_write(reg, value)
        m.mem_write(self.out, b"\xff" * 4)
        m.emu_start(addr | 1, 0x30000000, count=5000)
        self.assertEqual(m.reg_read(UC_ARM_REG_PC), 0x30000000)
        return m.reg_read(UC_ARM_REG_R0), struct.unpack("<I", m.mem_read(self.out, 4))[0]

    def test_stop(self):
        for count in (1, 19, 20, 21, 40, 45, 60, 120, 2400, 72000):
            with self.subTest(count=count):
                self.cpu.mem_write(0xC1F77890, struct.pack("<I", count))
                self.assertEqual(self.call(0x102776A2, self.out)[1], 1200 * count)
                self.assertEqual(self.call(0x10463A6A, count)[1], 25 * count)

    def test_gop(self):
        self.cpu.mem_write(0xC1F76BE7, b"\x02")
        self.cpu.mem_write(0xC1F6A8A8, struct.pack("<I", 1000))
        for f in (0x102762AE, 0x104F50EE):
            self.assertEqual(self.call(f)[0], 96000)
