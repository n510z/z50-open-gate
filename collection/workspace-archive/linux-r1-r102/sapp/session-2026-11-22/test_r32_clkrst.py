"""Regression: r32 loader sets the boot-only IP clock/reset bits after the r28 domain and still reaches Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

SETS = {0x0428113c: 0x0f070000, 0x04281140: 0xcc900100, 0x04281144: 0xa019a000, 0x0428114c: 0x20080a0b}


class ClkrstMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='clkrst', **kw)


class ClkrstTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb6, 0xc1, 0xc2, 0xc3, 0xc4, 0xa7, 0x90)]
        self.assertEqual(order, sorted(order))
        for s in (0xa2, 0xa4, 0xa5, 0xa6, 0xb4, 0xb5):
            self.assertNotIn(s, stages)
        self.assertEqual(set(a for a, v in m.writes),
                         {0x04264000, 0x04264020, 0x04281028, L.LED_REG} | set(SETS))
        self.assertEqual([v for a, v in m.writes if a == 0x04281028], [0x310041dc, 0x310041d8, 0x310041d0])
        self.assertEqual([(a, v) for a, v in m.writes if a in SETS], list(SETS.items()))
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[16:18], (0x310041de, 0x310041d0))
        self.assertEqual(words[35], 0xc1c20032)
        return words

    def test_clkrst(self):
        self.check_result(ClkrstMachine().run())

    def test_real_r32_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r32'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(ClkrstMachine(images=images).run())
        stage = L.build_stage2(images, powerup='clkrst')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
