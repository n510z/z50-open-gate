# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline WI replay of EXMCU channel 7, the movie date copies and FAT packing.

The dispatcher, task scheduling, locks and RTOS ticks are fixtures. This tests
the individual firmware paths and their data, not a recording session.
"""
from datetime import datetime
import struct
import sys
import unittest

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
    UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_SP,
)

from s184_mode import BASE, DESC, ROOT, STACK, STOP, WI, ModeLab

sys.path.insert(0, str(ROOT / "emulator/emulator"))
from z50_input import rtc_body


@unittest.skipUnless(WI.is_file(), "Local C2.60 WI reference needed")
class ClockTests(unittest.TestCase):
    def setUp(self):
        self.lab = ModeLab()  # verifies the WI digest and maps the FAT code
        cpu = self.lab.cpu
        with WI.open("rb") as image:
            for page in (0x10036000, 0x1013b000, 0x10172000, 0x10173000,
                         0x101ba000, 0x101f3000, 0x10242000, 0x10643000):
                cpu.mem_map(page, 4096)
                image.seek(page - BASE)
                cpu.mem_write(page, image.read(4096))
            # Relocated channel 7 receive table at 0xc18da328.
            image.seek(0x10034000 - BASE)
            source, ram, length = struct.unpack("<III", image.read(12))
            self.assertTrue(ram <= 0xc18da000 <= ram + length - 4096)
            image.seek(source - BASE + 0xc18da000 - ram)
            cpu.mem_map(0xc18da000, 4096)
            cpu.mem_write(0xc18da000, image.read(4096))
        for page in (0xc180e000, 0xc1f13000, 0xc2554000):
            cpu.mem_map(page, 4096)
        for addr in (0x10036174, 0x10172f44, 0x10172f3e, 0x10172e60):
            cpu.hook_add(UC_HOOK_CODE, self.rtos, begin=addr, end=addr)

    def rtos(self, cpu, pc, size, user):
        if pc == 0x10036174:
            cpu.mem_write(cpu.reg_read(UC_ARM_REG_R0), struct.pack("<II", 0, self.tick))
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def execute(self, pc, r0=0, r1=0, r2=0, end=STOP):
        cpu = self.lab.cpu
        for reg, value in ((UC_ARM_REG_SP, STACK - 16), (UC_ARM_REG_LR, STOP | 1),
                           (UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, r1), (UC_ARM_REG_R2, r2)):
            cpu.reg_write(reg, value)
        cpu.emu_start(pc | 1, end, count=20000)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), end)
        return cpu.reg_read(UC_ARM_REG_R0)

    def receive(self, value, tick):
        self.tick = tick
        body = rtc_body(value)
        cpu = self.lab.cpu
        cpu.mem_write(DESC, body)
        self.assertEqual(self.execute(0x10242d36, DESC, len(body), DESC + 16), 1)
        msg, = struct.unpack("<I", cpu.mem_read(DESC + 16, 4))
        self.assertEqual(msg, 0xc18da310)
        self.execute(0x101f3c2a, msg)

    def movie_date(self, tick):
        self.tick = tick
        cpu = self.lab.cpu
        cpu.mem_write(STACK - 16, bytes(8))  # UTC, no DST
        cpu.reg_write(UC_ARM_REG_R4, DESC)
        status = self.execute(0x1013b3cc, end=0x1013b3da)
        cpu.reg_write(UC_ARM_REG_R4, DESC)
        cpu.reg_write(UC_ARM_REG_R5, DESC)
        self.execute(0x101bad96, r2=10, end=0x101badb6)
        stamp = cpu.mem_read(DESC + 0x16e4, 10)
        self.assertEqual(cpu.mem_read(DESC + 0x2538, 20), stamp * 2)
        return status, struct.unpack("<H6BH", stamp)

    def test_short_report_leaves_clock_uninitialized(self):
        self.lab.cpu.mem_write(DESC, rtc_body(datetime(2026, 12, 12, 12, 34, 56)))
        self.assertEqual(self.execute(0x10242d36, DESC, 9, DESC + 16), 0)
        status, stamp = self.movie_date(400)
        self.assertEqual((status, stamp), (0, (0,) * 8))
        self.assertEqual(self.lab.fat_timestamp(stamp)[0], 0xfffff844)

    def test_unsolicited_clock_to_fat(self):
        self.receive(datetime(2026, 12, 12, 12, 34, 56), 500)
        status, stamp = self.movie_date(956)
        self.assertEqual((status, stamp), (1, (2026, 12, 12, 12, 34, 56, 0, 456)))
        self.assertEqual(self.lab.fat_timestamp(stamp),
                         (0, ((46 << 9) | (12 << 5) | 12, (12 << 11) | (34 << 5) | 28, 45)))

        # The WI getter clamps subsecond time until a new MCU report arrives.
        self.assertEqual(self.movie_date(1520)[1][-1], 999)
        self.receive(datetime(2026, 12, 12, 12, 34, 57), 1530)
        status, stamp = self.movie_date(1530)
        self.assertEqual((status, stamp), (1, (2026, 12, 12, 12, 34, 57, 0, 0)))
        self.assertEqual(self.lab.fat_timestamp(stamp)[1][2], 100)


if __name__ == "__main__":
    unittest.main()
