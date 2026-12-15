"""Regression: r38 loader = r36 without RAM_PD + DWC3 write probes P1/P2 behind the bus gate, reaching Linux.
Unicorn mocks MMIO (the DWC3 page here keeps every write): this checks the probe sequence, not the camera.
"""
import struct
import unittest
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine


class ProbeMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='stockprobe', **kw)
        u = self.u
        u.mem_write(0x04281030, struct.pack('<I', 0x3f001303))
        u.mem_map(0x2aa0c000, 0x1000)
        u.mem_write(0x2aa0c408, struct.pack('<I', 0x80001000))
        u.mem_write(0x2aa0c16c, struct.pack('<I', 0x1234))
        u.mem_write(0x2aa0c110, struct.pack('<I', 0x2ee12004))
        self.dwc, self.gate_at_dwc = [], []
        u.hook_add(UC_HOOK_MEM_WRITE, self.dwc_write, begin=0x2aa0c000, end=0x2aa0cfff)

    def dwc_write(self, uc, access, addr, size, value, data):
        self.dwc.append((addr, value & 0xffffffff))
        self.gate_at_dwc.append(struct.unpack('<I', uc.mem_read(0x28000000, 4))[0])


class StockprobeTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        seq = (0xa1, 0xb2, 0xa3, 0xb6, 0xa7, 0xb7, 0xa5, 0xb8, 0xa9, 0xe1, 0xb9, 0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xda,
               0xdb, 0xe2, 0xe3, 0x90)
        order = [stages.index(s) for s in seq]
        self.assertEqual(order, sorted(order))
        self.assertNotIn(0x04281058, {a for a, v in m.writes})          # no RAM_PD write
        self.assertNotIn(0x0428105c, {a for a, v in m.writes})
        probe = [(0x2aa0c400, 0xa0001000), (0x2aa0c400, 0xc95c8c00), (0x2aa0c400, 0x1000), (0x2aa0c400, 0),
                 (0x2aa0c408, 0x400), (0x2aa0c408, 0x80001000), (0x2aa0c804, 0xc95c7420), (0x2aa0c804, 0)]
        self.assertEqual(m.dwc, probe * 2)
        self.assertEqual(set(m.gate_at_dwc), {0xf})          # every DWC3 access behind the open USB gate
        self.assertEqual(struct.unpack('<I', m.u.mem_read(0x28000000, 4))[0], 0)   # loader hand-over unchanged
        words = struct.unpack('<128I', m.records[-1])
        p1, p2 = words[91:100], words[100:109]
        for p in (p1, p2):
            self.assertEqual(p, (0, 0xa0001000, 0xc95c8c00, 0x1000, 0x80001000, 0x400, 0xc95c7420, 0x1234, 0x2ee12004))
        self.assertEqual(words[109], 0xc1c20037)
        return words

    def test_stockprobe(self):
        self.check_result(ProbeMachine().run())

    def test_real_r38_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r38'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(ProbeMachine(images=images).run())
        stage = L.build_stage2(images, powerup='stockprobe')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
