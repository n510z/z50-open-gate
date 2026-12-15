"""Regression: domain probe must preserve board GPIO/clock state and reach Linux.
Unicorn mocks MMIO: these checks do not prove USB or SD operation on hardware.
"""
import struct
import unittest
from pathlib import Path
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine


class DomainMachine(PowerupMachine):
    def __init__(self, stopped_counter=False, **kw):
        self.stopped_counter = stopped_counter
        super().__init__(powerup='domain', **kw)

    def sys_read(self, uc, access, addr, size, value, data):
        if self.stopped_counter and addr == 0x04266008:
            uc.mem_write(addr, struct.pack('<I', 123))
        else:
            super().sys_read(uc, access, addr, size, value, data)


class DomainTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        self.assertLess(stages.index(0xa1), stages.index(0xb2))
        self.assertLess(stages.index(0xb2), stages.index(0xa3))
        self.assertLess(stages.index(0xa3), stages.index(0x90))
        for s in (0xa2, 0xa4, 0xa5):
            self.assertNotIn(s, stages)
        # Allow the existing diagnostic LED; forbid unplanned GPIO/clock writes.
        self.assertEqual(set(a for a, v in m.writes), {0x04264000, 0x04264020, 0x04281028, L.LED_REG})
        seq = [v for a, v in m.writes if a == 0x04281028]
        self.assertEqual(seq, [0x310041dc, 0x310041d8, 0x310041d0])
        words = struct.unpack('<24I', m.records[-1][:96])
        self.assertEqual(words[16:18], (0x310041de, 0x310041d0))
        return words

    def test_domain_only_preserves_other_registers(self):
        self.check_result(DomainMachine().run())

    def test_stopped_soc_counter_is_bounded(self):
        words = self.check_result(DomainMachine(stopped_counter=True).run())
        self.assertEqual(words[18], 0x80000000)

    def test_real_r28_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r28'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(DomainMachine(images=images).run())
        stage = L.build_stage2(images, powerup='domain')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
