from pathlib import Path
p = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
s = p.read_text(encoding='utf-8')
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep("0x28000000 = 0xF first (EG FUN_103303c2; bit 3 = USB, the loader keeps 7 = card only) and writes 7 back after.\n",
    "0x28000000 = 0xF first (EG FUN_103303c2; bit 3 = USB, the loader keeps 7 = card only) and writes 7 back after.\n"
    "linux-r39 (after linux-r38 on camera: still hung at 0xE1 with the gate open - the loader cannot touch the DWC3\n"
    "before the kernel's reset cycle, and has no abort guard): mode 'stocknopd' = r36 without the RAM_PD step and\n"
    "without loader probes; the kernel's own GEVNTADR test (z50-stages.c, ~48 s) reports under nearly stock clocks.\n")
rep("                    'stockall', 'stockprobe'):", "                    'stockall', 'stockprobe', 'stocknopd'):")
for a in ("(CLKRST_ASM if mode in ('clkrst', 'clkmbox', 'usbdom', 'stockall', 'stockprobe') else '')",
          "(MBOX_ASM if mode in ('clkmbox', 'usbdom', 'stockall', 'stockprobe') else '')",
          "(DOM8_ASM if mode in ('usbdom', 'stockall', 'stockprobe') else '')"):
    rep(a, a.replace("'stockprobe')", "'stockprobe', 'stocknopd')"))
rep(" + STOCKPROBE_TAIL if mode == 'stockprobe' else '')", " + STOCKPROBE_TAIL if mode in ('stockprobe', 'stocknopd') else '')")
rep("('' if powerup in ('stockall', 'stockprobe') else eg_powerup_asm(powerup))",
    "('' if powerup in ('stockall', 'stockprobe', 'stocknopd') else eg_powerup_asm(powerup))")
rep("eg_powerup_asm(powerup) if powerup in ('stockall', 'stockprobe') else '')",
    "eg_powerup_asm(powerup) if powerup in ('stockall', 'stockprobe', 'stocknopd') else '')")
rep("    modes.add_argument('--eg-stockprobe', action='store_true', help='r37: r36 without RAM_PD + DWC3 write probes')\n",
    "    modes.add_argument('--eg-stockprobe', action='store_true', help='r37: r36 without RAM_PD + DWC3 write probes')\n"
    "    modes.add_argument('--eg-stocknopd', action='store_true', help='r39: r36 without RAM_PD, no loader probes')\n")
rep("write_kit(a.bundle, a.output, 'stockprobe' if a.eg_stockprobe else",
    "write_kit(a.bundle, a.output, 'stocknopd' if a.eg_stocknopd else 'stockprobe' if a.eg_stockprobe else")
p.write_text(s, encoding='utf-8')

t = '''"""Regression: r39 loader = r36 without the RAM_PD step and without loader DWC3 access, reaching Linux.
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

    def test_real_r39_kit(self):
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r39'
        images = {'zImage': (0xa2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xa8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xa8100000, (kit / 'INITRD.GZ').read_bytes())}
        self.check_result(NopdMachine(images=images).run())
        stage = L.build_stage2(images, powerup='stocknopd')
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(stage))


if __name__ == '__main__':
    unittest.main(verbosity=2)
'''
Path(r'C:\\Users\\user\\AppData\\Local\\Temp\\claude\\Z--proshivka\\77baa8ee-a53a-4723-abcc-be85440500df\\scratchpad\\test_r39_stocknopd.py').write_text(t, encoding='utf-8')
print('ok')
