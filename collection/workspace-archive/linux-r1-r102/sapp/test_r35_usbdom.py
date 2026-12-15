"""Regression: r35 loader = r34 + EG FUN_1024d00c(0) on power domain 8 (0x04281030), reaching Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

SETS = [(0x0428113c, 0x0f070000), (0x04281140, 0xcc900100), (0x04281144, 0xa019a000), (0x0428114c, 0x20080a0b)]


class UsbdomMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='usbdom', **kw)
        self.u.mem_write(0x04281030, struct.pack('<I', 0x3f001303))
        self.u.mem_write(0x0426a000, struct.pack('<I', 0xf))


class UsbdomTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb6, 0xa7, 0xb7, 0xa5, 0xb8, 0xa9, 0x90)]
        self.assertEqual(order, sorted(order))
        self.assertEqual([v for a, v in m.writes if a == 0x04281030],
                         [0x3f001303, 0x3f032c03, 0x3f032c02, 0x3f032c00, 0x09032c00])
        self.assertEqual(set(a for a, v in m.writes),
                         {0x04264000, 0x04264020, 0x04281028, 0x04281030, L.LED_REG} | {a for a, v in SETS} |
                         {0x04287000, 0x04287010, 0x04287004})
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[66:71], (0xc1c20035, 0x3f001303, 0x09032c00, 0xf, 0xf))
        return words

    def test_domain8_ends_at_stock(self):
        self.check_result(UsbdomMachine().run())

    def test_real_r35_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r35'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(UsbdomMachine(images=images).run())
        stage = L.build_stage2(images, powerup='usbdom')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
