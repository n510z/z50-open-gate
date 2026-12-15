# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE3 (EG1630XW) in Unicorn: every hooked window, original WI bytes vs patched image, and the journal.

Covers: registers r0-r11/sp/lr and NZCVQ flags after the window, stack frame and MMIO writes identical on all 10
hooks (hook 10 = RAM_PD 0x101d95d2 with set and clear); the logger reads only the listed 0x0428xxxx words and DWC3
only inside hooks 6..9; main ring (first 20 kept, circular, repeats, stop 16 after DEVTEN, freeze, boot reset),
RAM_PD area (first 48 kept, circular 16, repeats, recent clock requests, after the main stop), global call numbers,
signature table of 256; reader round trip.
Unicorn lets every access succeed and models no timing: this is NOT proof that the camera boots (QEMU boot
probe and the camera are separate evidence).
"""
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import build_usbtrace3 as B         # noqa: E402
import read_usbtrace3 as R          # noqa: E402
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
SYS, DWC, PDW = set(R.SYS), set(R.DWC), set(R.PDW)
HOOK = {i: (site, w) for (i, site, _, _), w in zip(B.HOOKS, [h['window'] for h in MANIFEST['hooks'].values()])}
REGS = [UC_ARM_REG_R0 + i for i in range(12)]
CAP, PD_CAP, PD_FIRST, FIRST = B.CAPACITY, B.PD_CAP, B.PD_FIRST, B.FIRST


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

    def call(self, hook_id, regs, flags=0, sp=STACK_TOP - 0x100, until=None, lr=0x10500001):
        site, size = HOOK[hook_id]
        until = until or site + size
        u = self.u
        for r, v in zip(REGS, regs):
            u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_R12, 0x12121212)
        u.reg_write(UC_ARM_REG_LR, lr)
        u.reg_write(UC_ARM_REG_SP, sp)
        u.reg_write(UC_ARM_REG_CPSR, (u.reg_read(UC_ARM_REG_CPSR) & 0x07ffffff) | flags)
        self.hook_id, self.writes, self.reads = hook_id, [], []
        u.emu_start(site | 1, until, count=100000)
        if u.reg_read(UC_ARM_REG_PC) != until:
            raise AssertionError(f'hook {hook_id}: stopped at {u.reg_read(UC_ARM_REG_PC):#x}')
        return [u.reg_read(r) for r in REGS], u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_LR), \
            u.reg_read(UC_ARM_REG_CPSR) & 0xf8000000

    def ring(self):
        return bytes(self.u.mem_read(RING, 0x5000))

    def header(self):
        return struct.unpack('<64I', self.ring()[:256])

    def word(self, a):
        return struct.unpack('<I', bytes(self.u.mem_read(a, 4)))[0]


def args(rnd):
    return [rnd.getrandbits(32) for _ in range(12)]


def pd(m, desc, on, rnd, lr=0x100da397):
    m.call(10, [desc, on] + args(rnd)[2:], lr=lr)


class Equivalence(unittest.TestCase):
    def test_windows(self):
        cases = 0
        for hook_id in HOOK:
            for k in range(12):
                rnd = random.Random(hook_id * 100 + k)
                regs, flags = args(rnd), rnd.getrandbits(5) << 27
                if hook_id == 10:                    # real arguments: desc (bit, word) and set/clear
                    regs[0] = rnd.choice((0, 0x10000)) | rnd.getrandbits(5)
                    regs[1] = k & 1
                ring = None if k % 3 == 0 else bytes(0x5000)          # random / zero / frozen journal
                if k % 3 == 1:                       # frozen journal
                    ring = bytearray(Machine(IMAGE, k).ring())
                    struct.pack_into('<I', ring, 0, B.MAGIC)
                    struct.pack_into('<4I', ring, 8, CAP, 48, FIRST, FIRST)
                    struct.pack_into('<I', ring, 24, 1)
                    struct.pack_into('<I', ring, 44, B.VERSION)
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
                allowed = (PDW if hook_id == 10 else SYS) | (DWC if 6 <= hook_id <= 9 else set())
                self.assertFalse(extra - allowed, f'hook {hook_id} reads {sorted(map(hex, extra - allowed))}')
                cases += 1
        print('equivalence cases', cases)

    def test_rampd_whole_function(self):
        """Hook 10 through the whole stock function (lock/unlock stubbed): same register write in both images."""
        for k, (desc, on) in enumerate(((22, 0), (29, 1), (0x10000, 0), (0x10000, 1), (6, 1))):
            rnd = random.Random(1000 + k)
            regs = [desc, on] + args(rnd)[2:]
            res = []
            for image in (SOURCE, IMAGE):
                m = Machine(image, k, bytes(0x5000))
                for stub in (0x10172f44, 0x10172f3e):
                    m.u.mem_write(stub, b'\x70\x47')
                m.u.mem_write(0x04281058, struct.pack('<I', 0x61c80040))
                m.u.mem_write(0x0428105c, struct.pack('<I', 1))
                r = m.call(10, regs, until=0x10500000)
                res.append((r[0][4:9], r[1], m.word(0x04281058), m.word(0x0428105c)))
            self.assertEqual(res[0], res[1], f'desc {desc:#x} on {on}')
        print('rampd whole-function cases', k + 1)


class Journal(unittest.TestCase):
    def test_sequence(self):
        m = Machine(IMAGE, 7)
        rnd = random.Random(1)
        m.call(2, [0x11, 0x00030004] + args(rnd)[2:])         # before the boot hook: header initialised
        self.assertEqual(m.header()[0], B.MAGIC)
        m.call(1, args(rnd))                                    # power-on: ring reset
        h = m.header()
        self.assertEqual((h[1], h[2], h[3], h[4], h[10], h[11], h[13], h[14], h[15], h[41], h[42], h[43]),
                         (1, CAP, 48, FIRST, 1, 4, 256, 3, 1, PD_CAP, 32, PD_FIRST))
        for n in range(10):                                     # distinct clock requests
            m.call(2 + n % 2, [0, (n << 16) | 3] + args(rnd)[2:], lr=0x100da300 + 8 * n + 1)
        m.call(4, [0, 8] + args(rnd)[2:], lr=0x10100001)
        for n in range(5):                                      # one clock request repeated: counted, not stored
            m.call(3, [0, 0x20013] + args(rnd)[2:], lr=0x100da391)
        self.assertEqual(m.header()[1], 1 + 11 + 3)
        pd(m, 24, 0, rnd)                                       # call 18: clear bit 24 after the clock requests
        h = m.header()
        self.assertEqual((h[15], h[40], h[26]), (18, 1, 1))
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        p = result['pd'][0]
        self.assertEqual((p['number'], p['pd_seq'], p['r0'], p['r1'], p['lr'], p['main_stored']),
                         (18, 1, 24, 0, 0x100da397, 15))
        self.assertEqual([c['number'] for c in p['recent']], [17, 16, 15, 14])      # newest first, repeats too
        self.assertEqual({(c['id'], c['lr'], c['r1']) for c in p['recent']}, {(3, 0x100da391, 0x20013)})
        for a, v in p['regs'].items():
            self.assertEqual(v, m.word(a))
        self.assertIn('CLR 0x04281058 bit 24', R.text(result))
        pd(m, 0x10000, 0, rnd, lr=0x1011752b)
        self.assertIn('CLR 0x0428105c bit 0', R.text(R.decode(m.ring())))
        for n in range(5):                                      # same RAM_PD request: 3 kept in all
            pd(m, 29, 1, rnd, lr=0x100e45d5)
        h = m.header()
        self.assertEqual((h[40], h[45]), (5, 2))
        for hook_id in (6, 7, 8, 9):                            # 6 runs up to its call of 0x103697ca
            m.call(hook_id, args(rnd), until=0x103697ca if hook_id == 6 else None)
            self.assertTrue({a for _, a in m.reads} >= DWC, f'hook {hook_id} DWC snapshot')
        h = m.header()
        self.assertEqual((h[1], h[7]), (19, 19 + 16))
        for n in range(30):
            m.call(4 + n % 2, [0, 100 + n] + args(rnd)[2:])
        h = m.header()
        self.assertEqual((h[1], h[9]), (35, 14))
        pd(m, 29, 0, rnd, lr=0x100e45df)                        # RAM_PD goes on after the main stop
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        self.assertEqual(result['pd'][-1]['r0'], 29)
        self.assertEqual(result['pd'][-1]['main_stored'], 35)
        numbers = [r['number'] for r in result['records']]
        self.assertEqual(numbers, sorted(numbers))
        self.assertEqual([r['id'] for r in result['records'] if r['dwc']], [6, 7, 8, 9])
        self.assertTrue(R.text(result).startswith('USBTRACE3'))
        # collector freeze: nothing stored, counted
        ring = bytearray(m.ring())
        struct.pack_into('<I', ring, 24, 1)
        m.u.mem_write(RING, bytes(ring))
        before = m.header()
        pd(m, 30, 0, rnd)
        m.call(2, [0, 0x77] + args(rnd)[2:])
        after = m.header()
        self.assertEqual((after[1], after[40], after[9]), (before[1], before[40], before[9] + 2))
        # next power-on resets everything
        m.call(1, args(rnd))
        h = m.header()
        self.assertEqual((h[1], h[6], h[7], h[8], h[9], h[10], h[15], h[40], h[45]), (1, 0, 0, 0, 0, 2, 1, 0, 0))

    def test_wraparound(self):
        m = Machine(IMAGE, 3)
        rnd = random.Random(2)
        m.call(1, args(rnd))
        for n in range(300):
            m.call(2, [0, n] + args(rnd)[2:])
        for n in range(100):
            pd(m, n % 32 | (n // 32) << 16, n & 1, rnd)
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        seqs = [r['seq'] for r in result['records']]
        self.assertEqual(len(seqs), CAP)
        self.assertEqual(seqs[:FIRST], list(range(1, FIRST + 1)))
        self.assertEqual(seqs[FIRST:], list(range(302 - (CAP - FIRST), 302)))
        self.assertEqual(m.header()[12], 300 + 100 - 256)        # signature table full: still stored
        pds = [p['pd_seq'] for p in result['pd']]
        self.assertEqual(pds, list(range(1, PD_FIRST + 1)) + list(range(101 - (PD_CAP - PD_FIRST), 101)))

    def test_periodic_toggle(self):
        """QEMU boot: two clocks toggled ~230/s alternately must not flood the ring."""
        m = Machine(IMAGE, 5)
        rnd = random.Random(4)
        m.call(1, args(rnd))
        for n in range(500):
            m.call(2 + n % 2, [0, 0x11 if n % 4 < 2 else 0x2002000d] + args(rnd)[2:])
        h = m.header()
        self.assertEqual((h[1], h[8], h[15]), (1 + 4 * 3, 500 - 12, 501))
        m.call(4, [0, 8] + args(rnd)[2:])                       # a new request after the flood is stored
        self.assertEqual(m.header()[1], 14)
        self.assertEqual(R.decode(m.ring())['records'][-1]['id'], 4)


class Static(unittest.TestCase):
    def test_manifest(self):
        self.assertTrue(MANIFEST['exclusive_free'])
        self.assertEqual(len(IMAGE) - len(SOURCE), MANIFEST['appended_bytes'])
        changed = [i for i in range(len(SOURCE) - 2) if SOURCE[i] != IMAGE[i]]
        self.assertEqual([hex(BASE + i) for i in changed], MANIFEST['changed_offsets'])
        built = (ROOT / 'out' / 'EG1630XW.BIN').read_bytes()
        self.assertEqual(built, IMAGE)
        windows = [(site - BASE, size) for site, size in HOOK.values()]
        self.assertTrue(all(any(at <= i < at + n for at, n in windows) for i in changed))
        self.assertEqual(sorted(HOOK), list(range(1, 11)))
        self.assertEqual(HOOK[10], (0x101d95d2, 10))

    def test_layout(self):
        self.assertEqual(B.CAPACITY, 46)
        self.assertEqual(256 + 256 * 12 + B.PD_CAP * 128 + B.CAPACITY * 192 <= 0x5000, True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
