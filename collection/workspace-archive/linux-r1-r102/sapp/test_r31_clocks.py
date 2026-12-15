"""Regression: r31 loader writes the EG boot clock enables after both domains and still reaches Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

CLOCKS = {0x04280078: 0x73ffffff, 0x0428007c: 0xffffffff, 0x04280080: 0x01ffc1ff,
          0x04280084: 0x31ffffff, 0x04280088: 0x4ee}


class ClocksMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='clocks', **kw)


class ClocksTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb4, 0xa6, 0xb5, 0xa4, 0x90)]
        self.assertEqual(order, sorted(order))
        for s in (0xa2, 0xa5):
            self.assertNotIn(s, stages)
        self.assertEqual(set(a for a, v in m.writes),
                         {0x04264000, 0x04264020, 0x04281028, L.LED_REG} | set(CLOCKS))
        self.assertEqual([v for a, v in m.writes if a == 0x04281028],
                         [0x310041dc, 0x310041d8, 0x310041d0, 0x31004190, 0x31004110])
        self.assertEqual({a: v for a, v in m.writes if a in CLOCKS}, CLOCKS)
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[16:18], (0x310041de, 0x310041d0))
        self.assertEqual((words[21], words[20], words[22]), (0x310041d0, 0x31004110, 0x67000000))
        self.assertEqual(words[24:29], tuple(CLOCKS.values()))
        self.assertEqual(words[29], 0xc10c0001)
        return words

    def test_clocks(self):
        self.check_result(ClocksMachine().run())

    def test_real_r31_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r31'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(ClocksMachine(images=images).run())
        stage = L.build_stage2(images, powerup='clocks')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
