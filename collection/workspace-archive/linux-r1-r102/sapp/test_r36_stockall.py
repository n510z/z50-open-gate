"""Regression: r36 loader = r35 + the remaining stock USB-up clock words, each step checkpointed, reaching Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

R32 = [(0x0428113c, 0x0f070000), (0x04281140, 0xcc900100), (0x04281144, 0xa019a000), (0x0428114c, 0x20080a0b)]
R36 = [(0x04281138, 0x00860b00), (0x0428113c, 0x00080000), (0x04281140, 0x110b000f), (0x04281144, 0x1004108a),
       (0x04281148, 0x00000080), (0x0428114c, 0x10b3b1b0)]
STOCK_UP = [0x00860b00, 0x0f0f0052 & ~0x52 | 0x00, 0xdd9b090f, 0xb03db08a, 0x80, 0x30bbbbbb]


class StockallMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='stockall', **kw)
        self.u.mem_write(0x04281030, struct.pack('<I', 0x3f001303))


class StockallTest(unittest.TestCase):
    def test_masks(self):
        words = [0, 0, 0x800, 0x00200000, 0, 0]
        for alias, mask in R32 + R36:
            words[(alias - 0x04281138) // 4] |= mask
        self.assertEqual(words, [0x00860b00, 0x0f0f0000, 0xdd9b090f, 0xb03db08a, 0x80, 0x30bbbbbb])
        self.assertFalse(words[1] & 0x52)            # 0x3C bits 1/4/6 stay off (r33)

    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        seq = (0xa1, 0xb2, 0xa3, 0xb6, 0xa7, 0xb7, 0xa5, 0xb8, 0xa9, 0xb9, 0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7,
               0xd8, 0xd9, 0xda, 0xdb, 0x90)
        order = [stages.index(s) for s in seq]
        self.assertEqual(order, sorted(order))
        w = {a: v for a, v in m.writes}
        for a, v in ((0x0428007c, 0xffffffff), (0x04280080, 0x01ffc1ff), (0x04280084, 0x11ffffc3), (0x04280088, 0xee),
                     (0x04281020, 0x90000), (0x04281058, 0x20000000), (0x0428105c, 0)):
            self.assertEqual(w[a], v, hex(a))
        self.assertEqual(w[0x04280024] & 1, 1)
        self.assertEqual(w[0x04280034] & 0x50000000, 0x50000000)
        self.assertEqual(w[0x04281034] & 0x20000000, 0x20000000)
        self.assertEqual([(a, v) for a, v in m.writes if 0x04281138 <= a <= 0x0428114c], R32 + R36)
        self.assertNotIn(0x04280078, w)
        self.assertFalse([a for a, v in m.writes if 0x04281000 <= a < 0x04281020])        # pins untouched
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[71], 0xc1c20036)
        return words

    def test_stockall(self):
        self.check_result(StockallMachine().run())

    def test_real_r36_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r36'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(StockallMachine(images=images).run())
        stage = L.build_stage2(images, powerup='stockall')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)

