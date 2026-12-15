"""Regression: r48 loader = r40 loader (r36 without the RAM_PD step, no loader DWC3 access), reaching Linux.
r48 changes only the kernel (r44 matrix off + 0x2b000004 bit 3 clear); the loader still never writes RAM_PD.
Unicorn mocks MMIO: this checks the sequence, not the camera.
"""
import struct
import unittest
from pathlib import Path
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
import build_sapp_linux as L
from test_r27_powerup import PowerupMachine


class NopdMachine(PowerupMachine):
    def __init__(self, **kw):
        super().__init__(powerup='stocknopd', **kw)
        u = self.u
        u.mem_write(0x04281030, struct.pack('<I', 0x3f001303))
        u.mem_map(0x2aa00000, 0x40000)
        self.dwc = []
        u.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, lambda uc, a, addr, *r: self.dwc.append(addr),
                   begin=0x2aa00000, end=0x2aa3ffff)


class StocknopdTest(unittest.TestCase):
    def check_result(self, m):
        self.assertEqual(m.end, 'kernel')
        stages = m.stages()
        seq = (0xa1, 0xb2, 0xa3, 0xb6, 0xa7, 0xb7, 0xa5, 0xb8, 0xa9, 0xb9, 0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xda, 0xdb, 0x90)
        order = [stages.index(s) for s in seq]
        self.assertEqual(order, sorted(order))
        for s in (0xe1, 0xe2, 0xe3):
            self.assertNotIn(s, stages)
        self.assertEqual(m.dwc, [])                                    # the loader never touches the USB block
        w = {a: v for a, v in m.writes}
        self.assertNotIn(0x04281058, w)
        self.assertNotIn(0x0428105c, w)
        for a, v in ((0x0428007c, 0xffffffff), (0x04280080, 0x01ffc1ff), (0x04280084, 0x11ffffc3), (0x04280088, 0xee),
                     (0x04281020, 0x90000)):
            self.assertEqual(w[a], v, hex(a))

    def test_stocknopd(self):
        self.check_result(NopdMachine().run())

    def test_real_r48_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r48'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(NopdMachine(images=images).run())
        stage = L.build_stage2(images, powerup='stocknopd')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)




