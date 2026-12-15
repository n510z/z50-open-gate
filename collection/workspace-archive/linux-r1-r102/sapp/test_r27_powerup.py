"""Unicorn: linux-r27 loader with the EG power-up block (stages 0xA1..0xA5) still reaches the kernel jump."""
import functools
import struct
import sys
import unittest

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

sys.path.insert(0, r'Z:\proshivka\линукс\sapp')
import build_sapp_linux as L  # noqa: E402
import test_sapp_linux as T  # noqa: E402


class PowerupMachine(T.Machine):
    def __init__(self, mailbox_answers=True, powerup=True, **kw):
        orig = L.build_stage2
        L.build_stage2 = functools.partial(orig, powerup=powerup)
        try:
            super().__init__(**kw)
        finally:
            L.build_stage2 = orig
        u = self.u
        u.mem_map(0x04260000, 0x22000)
        u.mem_map(0x04283000, 0xd000)
        u.mem_write(0x04281028, struct.pack('<I', 0x310041de))
        u.mem_write(0x0426a000, struct.pack('<I', 0xf))
        self.ticks = 0x7ab6f17f
        self.mailbox_answers = mailbox_answers
        self.writes = []
        u.hook_add(UC_HOOK_MEM_READ, self.sys_read, begin=0x04260000, end=0x0428ffff)
        u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, a, addr, size, v, d: self.writes.append((addr, v & 0xffffffff)),
                   begin=0x04260000, end=0x0428ffff)

    def sys_read(self, uc, access, addr, size, value, data):
        if addr == 0x04266008:
            self.ticks = (self.ticks + 0x100) & 0xffffffff
            uc.mem_write(addr, struct.pack('<I', self.ticks))
        if addr == 0x04287004 and self.mailbox_answers:
            uc.mem_write(addr, struct.pack('<I', 1))


class PowerupTest(unittest.TestCase):
    def test_powerup_then_kernel(self):
        m = PowerupMachine().run()
        self.assertEqual(m.end, 'kernel')
        st = m.stages()
        for s in (0xa1, 0xa2, 0xa3, 0xa4, 0xa5):
            self.assertIn(s, st)
        self.assertLess(st.index(0xa5), st.index(0x90))
        w = dict(m.writes)
        self.assertEqual(w[0x04264020], 0x153b0803)
        self.assertEqual(w[0x04281144], 0xbb7db08a)
        seq = [v for a, v in m.writes if a == 0x04281028]
        self.assertEqual(seq, [0x310041dc & 0xfffcfffd, 0x310041d8, 0x310041d0])
        self.assertEqual(w[0x04280088], 0x4ee)
        self.assertEqual(w[0x04280078], 0x73ffffff)
        cmds = [v for a, v in m.writes if a == 0x04287000]
        self.assertEqual(cmds, [0, 0x1000, 0x3000])
        last = struct.unpack('<24I', m.records[-1][:96])
        self.assertEqual(last[16], 0x310041de)      # +64 before
        self.assertEqual(last[17], 0x310041d0)      # +68 after
        self.assertGreaterEqual(last[18], 0x12c0)   # +72 tick delta
        self.assertEqual(last[22], 0b1011)          # +88 mailbox answered 0, 1, 3
        self.assertEqual(last[23], 0xf)             # +92 0x0426A000
        print('stages', [hex(s) for s in st])

    def test_mailbox_silent_times_out(self):
        m = PowerupMachine(mailbox_answers=False).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual(struct.unpack('<24I', m.records[-1][:96])[22], 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)


