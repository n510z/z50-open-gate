import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from sd_ddr_probe import checker, fixture


class ProbeTest(unittest.TestCase):
    def test_buffer(self):
        for addr, length, change in [(0x4000,512,None),(0x9000,512,0),
                                     (0x9900,512,511),(0x9000,511,None),(0x9000,513,None)]:
            with self.subTest(addr=addr,length=length,change=change):
                cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
                cpu.mem_map(addr & ~4095,4096)
                cpu.mem_write(addr,checker())
                data = bytearray(fixture())
                if change is not None:
                    data[change] ^= 128
                if length == 512:
                    cpu.mem_map(0x20000,4096)
                    cpu.mem_write(0x20000,bytes(data))
                cpu.reg_write(UC_ARM_REG_R0,0x20000)
                cpu.reg_write(UC_ARM_REG_R1,length)
                cpu.reg_write(UC_ARM_REG_LR,addr+0x500)
                cpu.emu_start(addr,addr+0x500,count=5000)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),addr+0x500)
                self.assertEqual(cpu.reg_read(UC_ARM_REG_R0),
                                 0xffffffff if length != 512 else (512 if change is None else change))
