"""Regression: r30 loader powers 0x04281028 bits 6/7 after the r28 domain and still reaches Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine


class Domain67Machine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='domain67', **kw)


class Domain67Test(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb4, 0xa6, 0x90)]
        self.assertEqual(order, sorted(order))
        for s in (0xa2, 0xa4, 0xa5):
            self.assertNotIn(s, stages)
        self.assertEqual(set(a for a, v in m.writes), {0x04264000, 0x04264020, 0x04281028, L.LED_REG})
        seq = [v for a, v in m.writes if a == 0x04281028]
        self.assertEqual(seq, [0x310041dc, 0x310041d8, 0x310041d0, 0x31004190, 0x31004110])
        words = struct.unpack('<24I', m.records[-1][:96])
        self.assertEqual(words[16:18], (0x310041de, 0x310041d0))
        self.assertEqual((words[21], words[20], words[22]), (0x310041d0, 0x31004110, 0x67000000))
        return words

    def test_domain67(self):
        self.check_result(Domain67Machine().run())

    def test_real_r30_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r30'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(Domain67Machine(images=images).run())
        stage = L.build_stage2(images, powerup='domain67')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
