from pathlib import Path
p = Path(r'C:\Users\user\AppData\Local\Temp\claude\Z--proshivka\77baa8ee-a53a-4723-abcc-be85440500df\scratchpad\test_usbclk.py')
s = p.read_text(encoding='utf-8')
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:50]
    s = s.replace(a, b)
rep('"""USBCLK 2 (SNAKE.NKA)', '"""USBCLK 3 (SNAKE.NKA)')
rep("    def __init__(self, app, press=None, up_wait=None, usb=USB):\n        super().__init__(app, on_wait=self.scenario)\n        self.press, self.up_wait, self.usb, self.up = press, up_wait, usb, False\n",
    "    def __init__(self, app, press=None, up_wait=None, usb=USB, busy_until=None):\n        super().__init__(app, on_wait=self.scenario)\n        self.press, self.up_wait, self.usb, self.up = press, up_wait, usb, False\n        self.busy, self.busy_until, self.thr_writes = False, busy_until, []\n")
rep("        if self.up_wait and n == self.up_wait:\n            self.up = True\n",
    "        if self.busy_until is not None:\n            self.busy = self.up and n < self.busy_until\n        if self.up_wait and n == self.up_wait:\n            self.up = True\n")
rep("    def on_write(self, u, access, a, size, value, data):\n        self.mmio_writes.append((a, value))\n",
    "    def alive(self):\n        return self.up and (self.word(self.usb[0]) >> self.usb[1]) & 1\n\n    def on_write(self, u, access, a, size, value, data):\n        self.mmio_writes.append((a, value))\n        if a == 0x2aa0c108:\n            self.thr_writes.append(value)\n            u.mem_write(a, struct.pack('<I', value if self.alive() else 0))\n            return\n")
rep("        alive = self.up and (self.word(self.usb[0]) >> self.usb[1]) & 1\n", "        alive = self.alive()\n")
rep("        if name == 'open' and r[1] == 0x301:\n", "        if name == 'open' and r[1] == 0x301 and self.busy:\n            u.reg_write(UC_ARM_REG_R0, 0x0439008c)\n        elif name == 'open' and r[1] == 0x301:\n")
rep("        self.assertFalse([w for w in m.mmio_writes if 0x2aa00000 <= w[0] < 0x2ab00000])   # DWC3 untouched\n",
    "        self.assertEqual({w[0] for w in m.mmio_writes if 0x2aa00000 <= w[0] < 0x2ab00000}, {0x2aa0c108})   # only the probe\n        self.assertEqual(m.word(0x2aa0c108), 0)\n        self.assertEqual(m.thr_writes[:2], [0x10000, 0])\n        self.assertIn('PROBE GTXTHRCFG was 00000000 control 00010000', t)\n")
s += '''

class BusyCardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = build()

    def test_log_survives_a_busy_card_and_is_saved_after_unplug(self):
        m = ClkMachine(self.app, press='ok', up_wait=40, busy_until=4000)
        self.assertEqual(m.run(), 0x600d)
        t = m.card['A:\\\\USBCLK.TXT'].decode()
        self.assertIn('== CARD BUSY: UNPLUG TRACE', t)
        self.assertIn('== SAVED AFTER ms', t)
        self.assertIn('== USB UP at ms', t)
        self.assertIn('T 04281044 b13', t)
        self.assertEqual(len([l for l in t.splitlines() if l.startswith('  HIT')]), 1)
        self.assertTrue(t.rstrip().endswith('== END') or 'SAVED AFTER' in t.splitlines()[-1])
'''
p.write_text(s, encoding='utf-8')
print('ok')
