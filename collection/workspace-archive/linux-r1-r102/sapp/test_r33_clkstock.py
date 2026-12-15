"""Regression: r33 loader brings 0x04281038-4C to the stock values after the r28 domain and still reaches Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

SETS = [(0x0428113c, 0x0f070000), (0x04281140, 0xcc900100), (0x04281144, 0xa019a000), (0x0428114c, 0x20080a0b),
        (0x04281138, 0x00860b00), (0x0428113c, 0x00000052), (0x04281140, 0x11000000), (0x04281144, 0x1004108a),
        (0x04281148, 0x00000080), (0x0428114c, 0x1003b1b0)]
STOCK = [0x00860b00, 0x0f070052, 0xdd900900, 0xb03db08a, 0x00000080, 0x300bbbbb]
SAPP = [0, 0, 0x800, 0x00200000, 0, 0]


class ClkstockMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='clkstock', **kw)


class ClkstockTest(unittest.TestCase):
    def test_masks_reach_stock(self):
        words = list(SAPP)
        for alias, mask in SETS:
            words[(alias - 0x04281138) // 4] |= mask
        self.assertEqual(words, STOCK)

    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb6, 0xc1, 0xc4, 0xc5, 0xca, 0xa8, 0x90)]
        self.assertEqual(order, sorted(order))
        for s in (0xa2, 0xa4, 0xa5, 0xa6, 0xa7, 0xb4, 0xb5):
            self.assertNotIn(s, stages)
        self.assertEqual(set(a for a, v in m.writes),
                         {0x04264000, 0x04264020, 0x04281028, L.LED_REG} | {a for a, v in SETS})
        self.assertEqual([(a, v) for a, v in m.writes if 0x04281138 <= a <= 0x0428114c], SETS)
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[35], 0xc1c20033)
        return words

    def test_clkstock(self):
        self.check_result(ClkstockMachine().run())

    def test_real_r33_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r33'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(ClkstockMachine(images=images).run())
        stage = L.build_stage2(images, powerup='clkstock')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
