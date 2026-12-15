"""Regression: r34 loader = r32 clock/reset words + EG boot mailbox commands 0, 1, 3, bounded, reaching Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine

SETS = [(0x0428113c, 0x0f070000), (0x04281140, 0xcc900100), (0x04281144, 0xa019a000), (0x0428114c, 0x20080a0b)]


class ClkmboxMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='clkmbox', **kw)


class ClkmboxTest(unittest.TestCase):
    def check_result(self, m, answered):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        order = [stages.index(s) for s in (0xa1, 0xb2, 0xa3, 0xb6, 0xc4, 0xa7, 0xb7, 0xa5, 0x90)]
        self.assertEqual(order, sorted(order))
        for s in (0xa2, 0xa4, 0xa6, 0xa8, 0xc5):
            self.assertNotIn(s, stages)
        mbox = [(a, v) for a, v in m.writes if 0x04287000 <= a < 0x04287100]
        cmds = [v for a, v in mbox if a == 0x04287000]
        self.assertEqual(cmds, [0, 0x1000, 0x3000])
        self.assertEqual([v for a, v in mbox if a == 0x04287010], [0xa1] * 3)
        self.assertEqual(set(a for a, v in m.writes),
                         {0x04264000, 0x04264020, 0x04281028, L.LED_REG} | {a for a, v in SETS} |
                         {0x04287000, 0x04287010} | ({0x04287004} if answered else set()))
        words = struct.unpack('<128I', m.records[-1])
        self.assertEqual(words[48], 0xc1c20034)
        self.assertEqual(words[57], 0xb if answered else 0)
        return words

    def test_mailbox_answers(self):
        self.check_result(ClkmboxMachine().run(), True)

    def test_mailbox_silent_is_bounded(self):
        self.check_result(ClkmboxMachine(mailbox_answers=False).run(), False)

    def test_real_r34_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r34'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(ClkmboxMachine(images=images).run(), True)
        stage = L.build_stage2(images, powerup='clkmbox')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
