# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE2 (EG1630XV) in Unicorn: every hooked window, original WI bytes vs patched image, and the journal.

Covers: registers r0-r11/sp/lr and NZCVQ flags after the window, stack frame and MMIO writes identical; the
logger reads only the listed 0x0428xxxx words and DWC3 only inside hooks 6..9; ring layout (first 40 kept,
circular rest, repeats skipped, stop 24 after DEVTEN, freeze, boot reset, checksum); reader round trip.
Unicorn lets every access succeed and models no timing: this is NOT proof that the camera boots (QEMU boot
probe and the camera are separate evidence).
"""
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import build_usbtrace as B          # noqa: E402
import read_usbtrace as R           # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ  # noqa: E402
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,  # noqa: E402
                               UC_ARM_REG_CPSR, UC_ARM_REG_R12, UC_CPU_ARM_CORTEX_A15)

BASE = 0x10020000
SOURCE = B.SOURCE.read_bytes()
IMAGE, MANIFEST = B.build(SOURCE)
RING, RING_END = B.RING, B.RING + B.RING_BYTES
STACK_TOP = 0xd1008000
PAGES = [(0x0426a000, 0x1000), (0x04280000, 0x2000), (0x04287000, 0x1000), (0x2aa0c000, 0x1000),
         (0x2aa20000, 0x1000), (0x2aa31000, 0x1000)]
SYS = set(R.SYS)
DWC = set(R.DWC)
HOOK = {i: (site, w) for (i, site, _, _), w in zip(B.HOOKS, [h['window'] for h in MANIFEST['hooks'].values()])}
REGS = [UC_ARM_REG_R0 + i for i in range(12)]


class Machine:
    def __init__(self, image, seed=0, ring=None, stub=False):
        self.u = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15)
        u.mem_map(0x10000000, 0x2000000)
        u.mem_write(BASE, image)
        if stub:
            u.mem_write(0x103697ca, b'\x70\x47')      # callee of hook 6 stubbed (bx lr) in both images
        rnd = random.Random(seed)
        for at, n in PAGES:
            u.mem_map(at, n)
            u.mem_write(at, bytes(rnd.getrandbits(8) for _ in range(n)))
        u.mem_map(RING, 0x5000)
        u.mem_write(RING, ring if ring is not None else bytes(rnd.getrandbits(8) for _ in range(0x5000)))
        u.mem_map(STACK_TOP - 0x8000, 0x8000)
        self.writes, self.reads, self.hook_id = [], [], None
        u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, a, addr, n, v, d: self.writes.append((addr, n, v & 0xffffffff)))
        u.hook_add(UC_HOOK_MEM_READ, lambda uc, a, addr, n, v, d: self.reads.append((self.hook_id, addr)))

    def call(self, hook_id, regs, flags=0, sp=STACK_TOP - 0x100, until=None):
        site, size = HOOK[hook_id]
        until = until or site + size
        u = self.u
        for r, v in zip(REGS, regs):
            u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_R12, 0x12121212)
        u.reg_write(UC_ARM_REG_LR, 0x10500001)
        u.reg_write(UC_ARM_REG_SP, sp)
        u.reg_write(UC_ARM_REG_CPSR, (u.reg_read(UC_ARM_REG_CPSR) & 0x07ffffff) | flags)
        self.hook_id, self.writes, self.reads = hook_id, [], []
        u.emu_start(site | 1, until, count=50000)
        if u.reg_read(UC_ARM_REG_PC) != until:
            raise AssertionError(f'hook {hook_id}: stopped at {u.reg_read(UC_ARM_REG_PC):#x}')
        return [u.reg_read(r) for r in REGS], u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_LR), \
            u.reg_read(UC_ARM_REG_CPSR) & 0xf8000000

    def ring(self):
        return bytes(self.u.mem_read(RING, 0x5000))

    def header(self):
        return struct.unpack('<64I', self.ring()[:256])


def args(rnd):
    return [rnd.getrandbits(32) for _ in range(12)]


class Equivalence(unittest.TestCase):
    def test_windows(self):
        cases = 0
        for hook_id in HOOK:
            for k in range(12):
                rnd = random.Random(hook_id * 100 + k)
                regs, flags = args(rnd), rnd.getrandbits(5) << 27
                ring = None if k % 3 == 0 else bytes(0x5000)          # random / zero / frozen journal
                if k % 3 == 1:                       # frozen journal
                    ring = bytearray(Machine(IMAGE, k).ring())
                    struct.pack_into('<I', ring, 0, B.MAGIC)
                    struct.pack_into('<4I', ring, 8, 99, 48, 40, 40)
                    struct.pack_into('<I', ring, 24, 1)
                    struct.pack_into('<I', ring, 44, 3)
                    ring = bytes(ring)
                old, new = Machine(SOURCE, k, ring, hook_id == 6), Machine(IMAGE, k, ring, hook_id == 6)
                a, b = old.call(hook_id, regs, flags), new.call(hook_id, regs, flags)
                self.assertEqual(a[0], b[0], f'hook {hook_id} r0-r11')
                self.assertEqual(a[1], b[1], f'hook {hook_id} sp')
                self.assertEqual(a[3], b[3], f'hook {hook_id} flags')
                if hook_id != 6:                    # 6 relocates a bl: lr then points into the trampoline
                    self.assertEqual(a[2], b[2], f'hook {hook_id} lr')
                sp = a[1]
                self.assertEqual(bytes(old.u.mem_read(sp, STACK_TOP - sp)), bytes(new.u.mem_read(sp, STACK_TOP - sp)))
                outside = lambda w: [x for x in w if not RING <= x[0] < RING_END and not STACK_TOP - 0x8000 <= x[0] < STACK_TOP]   # stack: compared as memory above
                self.assertEqual(outside(old.writes), outside(new.writes), f'hook {hook_id} writes')
                extra = {addr for _, addr in new.reads if any(p <= addr < p + n for p, n in PAGES)} - \
                    {addr for _, addr in old.reads}
                allowed = SYS | (DWC if 6 <= hook_id <= 9 else set())
                self.assertFalse(extra - allowed, f'hook {hook_id} reads {sorted(map(hex, extra - allowed))}')
                cases += 1
        print('equivalence cases', cases)


class Journal(unittest.TestCase):
    def test_sequence(self):
        m = Machine(IMAGE, 7)
        rnd = random.Random(1)
        m.call(2, [0x11, 0x00030004] + args(rnd)[2:])         # before the boot hook: header initialised
        self.assertEqual(m.header()[0], B.MAGIC)
        m.call(1, args(rnd))                                    # power-on: ring reset
        h = m.header()
        self.assertEqual((h[1], h[2], h[3], h[4], h[10], h[11], h[13], h[14]), (1, 99, 48, 40, 1, 3, 96, 3))
        for n in range(60):                                     # 60 distinct clock requests
            m.call(2 + n % 2, [0, (n << 16) | 3] + args(rnd)[2:])
        h = m.header()
        self.assertEqual(h[1], 61)
        for n in range(10):                                     # same call site + argument: 3 kept in all
            m.call(3, [0, (59 << 16) | 3] + args(rnd)[2:])
        self.assertEqual((m.header()[1], m.header()[8]), (63, 8))
        dwc_reads_before = [a for i, a in m.reads if a in DWC]
        self.assertEqual(dwc_reads_before, [])
        for hook_id in (6, 7, 8, 9):                            # 6 runs up to its call of 0x103697ca
            m.call(hook_id, args(rnd), until=0x103697ca if hook_id == 6 else None)
            self.assertTrue({a for _, a in m.reads} >= DWC, f'hook {hook_id} DWC snapshot')
        h = m.header()
        self.assertEqual((h[1], h[7]), (67, 67 + 24))
        for n in range(40):
            m.call(4 + n % 2, [0, 100 + n] + args(rnd)[2:])
        h = m.header()
        self.assertEqual(h[1], 91)
        self.assertEqual(h[9], 16)
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        seqs = [r['seq'] for r in result['records']]
        self.assertEqual(seqs[:40], list(range(1, 41)))          # power-on order kept
        self.assertEqual(seqs[-1], 91)
        self.assertEqual(result['records'][0]['name'], R.NAMES[1])
        usb = [r for r in result['records'] if r['dwc']]
        self.assertEqual([r['id'] for r in usb], [6, 7, 8, 9])
        for r in result['records']:
            for a, v in r['sys'].items():
                self.assertEqual(v, struct.unpack('<I', bytes(m.u.mem_read(a, 4)))[0])
        self.assertTrue(R.text(result).startswith('USBTRACE2'))
        # collector freeze: nothing stored, counted
        ring = bytearray(m.ring())
        struct.pack_into('<I', ring, 24, 1)
        m.u.mem_write(RING, bytes(ring))
        m.call(2, [0, 0x77] + args(rnd)[2:])
        self.assertEqual(m.header()[1], 91)
        # next power-on resets everything
        m.call(1, args(rnd))
        h = m.header()
        self.assertEqual((h[1], h[6], h[7], h[8], h[9], h[10]), (1, 0, 0, 0, 0, 2))

    def test_wraparound(self):
        m = Machine(IMAGE, 3)
        rnd = random.Random(2)
        m.call(1, args(rnd))
        for n in range(300):
            m.call(2, [0, n] + args(rnd)[2:])
        result = R.decode(m.ring())
        seqs = [r['seq'] for r in result['records']]
        self.assertEqual(len(seqs), 99)
        self.assertEqual(seqs[:40], list(range(1, 41)))
        self.assertEqual(seqs[40:], list(range(301 - 58, 302)))
        self.assertEqual(m.header()[12], 300 - 96)               # signature table full: still stored

    def test_periodic_toggle(self):
        """QEMU boot: two clocks toggled ~230/s alternately must not flood the ring."""
        m = Machine(IMAGE, 5)
        rnd = random.Random(4)
        m.call(1, args(rnd))
        for n in range(500):
            m.call(2 + n % 2, [0, 0x11 if n % 4 < 2 else 0x2002000d] + args(rnd)[2:])
        h = m.header()
        self.assertEqual((h[1], h[8]), (1 + 4 * 3, 500 - 12))
        m.call(4, [0, 8] + args(rnd)[2:])                       # a new request after the flood is stored
        self.assertEqual(m.header()[1], 14)
        self.assertEqual(R.decode(m.ring())['records'][-1]['id'], 4)


class Static(unittest.TestCase):
    def test_manifest(self):
        self.assertTrue(MANIFEST['exclusive_free'])
        self.assertEqual(len(IMAGE) - len(SOURCE), MANIFEST['appended_bytes'])
        changed = [i for i in range(len(SOURCE) - 2) if SOURCE[i] != IMAGE[i]]
        self.assertEqual([hex(BASE + i) for i in changed], MANIFEST['changed_offsets'])
        built = (ROOT / 'out' / 'EG1630XV.BIN').read_bytes()
        self.assertEqual(built, IMAGE)


if __name__ == '__main__':
    unittest.main(verbosity=2)
