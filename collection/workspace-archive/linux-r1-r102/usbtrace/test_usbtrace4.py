# SPDX-License-Identifier: GPL-3.0-or-later
"""USBTRACE4 (EG1630XX) in Unicorn: every hooked window, original WI bytes vs patched image, and the journal.

Covers: registers r0-r11/sp/lr and NZCVQ flags after the window, stack frame and MMIO writes identical on all 15
hooks while the write test is off; with the write test on, the only extra MMIO writes are GEVNTADR <- PATTERN then
GEVNTADR <- old value (none while the reset block is not 0x101 or DCTL.RUN_STOP is set), and the logger reads only
the listed words; the test starts only GUARD calls after both the gate hook and the USB power-up hook; every result
change is recorded (unknown/dead/alive/running/in reset) with the 4 clock requests before it, and the DWC3 value
is the same before and after; BMU area first 28 kept + circular; main ring and RAM_PD area as USBTRACE3.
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
import build_usbtrace4 as B         # noqa: E402
import read_usbtrace4 as R          # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ  # noqa: E402
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,  # noqa: E402
                               UC_ARM_REG_CPSR, UC_ARM_REG_R12, UC_CPU_ARM_CORTEX_A15)

BASE = 0x10020000
SOURCE = B.SOURCE.read_bytes()
IMAGE, MANIFEST = B.build(SOURCE)
RING, RING_END = B.RING, B.RING + B.RING_BYTES
STACK_TOP = 0xd1008000
PAGES = [(0x0426a000, 0x1000), (0x04280000, 0x2000), (0x04287000, 0x1000), (0x2aa0c000, 0x1000),
         (0x2aa20000, 0x1000), (0x2aa31000, 0x1000), (0x2b000000, 0x1000), (0x2b100000, 0x1000)]
GEVNTADR, DCTL, RST = 0x2aa0c400, 0x2aa0c704, 0x2b100000
SYS, DWC, PDW = set(R.SYS), set(R.DWC), set(R.PDW)
BMW, EXW = set(R.BMW), set(R.EXW)
HOOK = {i: (site, w) for (i, site, _, _), w in zip(B.HOOKS, [h['window'] for h in MANIFEST['hooks'].values()])}
REGS = [UC_ARM_REG_R0 + i for i in range(12)]
CAP, BMU_CAP, BMU_FIRST = B.CAPACITY, B.BMU_CAP, B.BMU_FIRST


class Dwc:
    """MMIO model of the DWC3 page: GEVNTADR holds a write only while `alive`."""
    def __init__(self, rnd):
        self.mem = {o: rnd.getrandbits(32) for o in range(0, 0x1000, 4)}
        self.mem[DCTL - 0x2aa0c000] = 0x00f00000
        self.mem[GEVNTADR - 0x2aa0c000] = 0
        self.alive = False
        self.log = []

    def read(self, uc, offset, size, data):
        return self.mem.get(offset & ~3, 0)

    def write(self, uc, offset, size, value, data):
        self.log.append((0x2aa0c000 + offset, value))
        if offset == GEVNTADR - 0x2aa0c000 and not self.alive:
            return
        self.mem[offset & ~3] = value


class Machine:
    def __init__(self, image, seed=0, ring=None, stub=False, dwc=None):
        self.u = u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15)
        u.mem_map(0x10000000, 0x2000000)
        u.mem_write(BASE, image)
        if stub:
            u.mem_write(0x103697ca, b'\x70\x47')      # callee of hook 6 stubbed (bx lr) in both images
        rnd = random.Random(seed)
        self.dwc = dwc
        for at, n in PAGES:
            if dwc is not None and at == 0x2aa0c000:
                u.mmio_map(at, n, dwc.read, None, dwc.write, None)
                continue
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
        u.emu_start(site | 1, until, count=200000)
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

    def poke(self, a, v):
        self.u.mem_write(a, struct.pack('<I', v))


def args(rnd):
    return [rnd.getrandbits(32) for _ in range(12)]


def armed_ring(seed):
    """A journal after boot with the gate and power-up hooks long past: the write test is on."""
    ring = bytearray(Machine(IMAGE, seed, bytes(0x5000)).ring())
    m = Machine(IMAGE, seed, bytes(0x5000))
    m.call(1, args(random.Random(seed)))
    ring = bytearray(m.ring())
    struct.pack_into('<I', ring, 4 * 15, 1000)       # global call number
    struct.pack_into('<2I', ring, 4 * 32, 10, 20)    # gate, power-up call numbers
    return bytes(ring)


def outside(w):
    return [x for x in w if not RING <= x[0] < RING_END and not STACK_TOP - 0x8000 <= x[0] < STACK_TOP]


class Equivalence(unittest.TestCase):
    def test_windows(self):
        """Write test off (random / zero / frozen journal): identical behaviour, no DWC3 access outside 6..9."""
        cases = 0
        for hook_id in HOOK:
            for k in range(9):
                rnd = random.Random(hook_id * 100 + k)
                regs, flags = args(rnd), rnd.getrandbits(5) << 27
                if hook_id == 10:
                    regs[0] = rnd.choice((0, 0x10000)) | rnd.getrandbits(5)
                    regs[1] = k & 1
                ring = None if k % 3 == 0 else bytes(0x5000)
                if k % 3 == 1:
                    ring = bytearray(armed_ring(k))
                    struct.pack_into('<I', ring, 24, 1)          # frozen by the collector
                    ring = bytes(ring)
                old, new = Machine(SOURCE, k, ring, hook_id == 6), Machine(IMAGE, k, ring, hook_id == 6)
                a, b = old.call(hook_id, regs, flags), new.call(hook_id, regs, flags)
                self.assertEqual(a[0], b[0], f'hook {hook_id} r0-r11')
                self.assertEqual(a[1], b[1], f'hook {hook_id} sp')
                self.assertEqual(a[3], b[3], f'hook {hook_id} flags')
                if hook_id != 6:
                    self.assertEqual(a[2], b[2], f'hook {hook_id} lr')
                sp = a[1]
                self.assertEqual(bytes(old.u.mem_read(sp, STACK_TOP - sp)), bytes(new.u.mem_read(sp, STACK_TOP - sp)))
                self.assertEqual(outside(old.writes), outside(new.writes), f'hook {hook_id} writes')
                extra = {addr for _, addr in new.reads if any(p <= addr < p + n for p, n in PAGES)} - \
                    {addr for _, addr in old.reads}
                allowed = (PDW if hook_id == 10 else SYS) | (DWC if 6 <= hook_id <= 9 else set())
                self.assertFalse(extra - allowed, f'hook {hook_id} reads {sorted(map(hex, extra - allowed))}')
                cases += 1
        print('equivalence cases (test off)', cases)

    def test_windows_armed(self):
        """Write test on: the only extra writes are GEVNTADR <- PATTERN, GEVNTADR <- old; none in reset/running."""
        cases = 0
        for hook_id in HOOK:
            if hook_id == 1:
                continue
            for k in range(6):
                rnd = random.Random(7000 + hook_id * 100 + k)
                regs, flags = args(rnd), rnd.getrandbits(5) << 27
                if hook_id == 10:
                    regs[0] = rnd.choice((0, 0x10000)) | rnd.getrandbits(5)
                    regs[1] = k & 1
                ring = armed_ring(k)
                old, new = Machine(SOURCE, k, ring, hook_id == 6), Machine(IMAGE, k, ring, hook_id == 6)
                rst = 0x101 if k % 3 else rnd.getrandbits(32) & ~1
                dctl = rnd.getrandbits(32) | 0x80000000 if k == 2 else rnd.getrandbits(31)
                before = rnd.getrandbits(32)
                for m in (old, new):
                    m.poke(RST, rst)
                    m.poke(DCTL, dctl)
                    m.poke(GEVNTADR, before)
                a, b = old.call(hook_id, regs, flags), new.call(hook_id, regs, flags)
                self.assertEqual((a[0], a[1], a[3]), (b[0], b[1], b[3]), f'hook {hook_id} registers')
                if hook_id != 6:
                    self.assertEqual(a[2], b[2], f'hook {hook_id} lr')
                sp = a[1]
                self.assertEqual(bytes(old.u.mem_read(sp, STACK_TOP - sp)), bytes(new.u.mem_read(sp, STACK_TOP - sp)))
                ow, nw = outside(old.writes), outside(new.writes)
                tested = rst == 0x101 and not dctl & 0x80000000
                probe = [(GEVNTADR, 4, B.PATTERN), (GEVNTADR, 4, before)] if tested else []
                self.assertEqual(nw[:len(probe)], probe, f'hook {hook_id} k {k}: probe writes')
                self.assertEqual(nw[len(probe):], ow, f'hook {hook_id} k {k}: stock writes')
                self.assertEqual(old.word(GEVNTADR), new.word(GEVNTADR))
                extra = {addr for _, addr in new.reads if any(p <= addr < p + n for p, n in PAGES)} - \
                    {addr for _, addr in old.reads}
                allowed = SYS | PDW | BMW | EXW | {GEVNTADR} | (DWC if 6 <= hook_id <= 9 else set())
                self.assertFalse(extra - allowed, f'hook {hook_id} reads {sorted(map(hex, extra - allowed))}')
                if not rst == 0x101:
                    dwc_reads = {addr for _, addr in new.reads if 0x2aa00000 <= addr < 0x2ab00000} - \
                        {addr for _, addr in old.reads} - (DWC if 6 <= hook_id <= 9 else set())   # 6..9: as XW
                    self.assertFalse(dwc_reads, f'hook {hook_id}: DWC3 read while in reset {sorted(map(hex, dwc_reads))}')
                cases += 1
        print('equivalence cases (test on)', cases)


def clk(m, rnd, n, hook_id=3, lr=None):
    m.call(hook_id, [0, (n << 16) | 3] + args(rnd)[2:], lr=lr or (0x100da301 + 8 * n))


class Journal(unittest.TestCase):
    def machine(self, seed):
        rnd = random.Random(seed)
        dwc = Dwc(rnd)
        m = Machine(IMAGE, seed, dwc=dwc)
        m.poke(RST, 0)
        return m, dwc, rnd

    def test_sequence(self):
        m, dwc, rnd = self.machine(11)
        m.call(1, args(rnd))                                    # power-on: ring reset
        h = m.header()
        self.assertEqual((h[0], h[2], h[3], h[11], h[36], h[37], h[38], h[39]),
                         (B.MAGIC, CAP, 48, 5, BMU_CAP, 48, BMU_FIRST, B.PATTERN))
        for n in range(5):
            clk(m, rnd, n)
        m.call(12, args(rnd))                                   # USB power-up (call 7)
        m.poke(RST, 0x101)
        m.call(11, args(rnd))                                   # gate (call 8)
        self.assertEqual(m.header()[32:34], (8, 7))
        dwc.log.clear()
        for n in range(8):                                      # calls 9..16: inside the guard
            clk(m, rnd, 10 + n)
        self.assertEqual((m.header()[60], dwc.log), (0, []))
        clk(m, rnd, 30)                                         # call 17: first test -> unknown -> dead
        h = m.header()
        self.assertEqual((h[60], h[61], h[62], h[63], h[34]), (1, 0, 1, 1, 1))
        self.assertEqual(dwc.log, [(GEVNTADR, B.PATTERN), (GEVNTADR, 0)])
        for n in range(6):                                      # still dead: counted, not recorded
            clk(m, rnd, 40 + n, lr=0x10111101 + 8 * n)
        self.assertEqual(m.header()[34], 1)
        dwc.alive = True                                        # something turned the RAM on
        dwc.mem[GEVNTADR - 0x2aa0c000] = 0x58f21678
        m.call(4, [0, 8] + args(rnd)[2:], lr=0x1024d04b)        # domain on: test holds -> dead -> alive
        self.assertEqual(dwc.mem[GEVNTADR - 0x2aa0c000], 0x58f21678)
        dwc.mem[DCTL - 0x2aa0c000] = 0x80f00000                 # controller running: not tested
        clk(m, rnd, 50)
        dwc.mem[DCTL - 0x2aa0c000] = 0x00f00000
        m.call(10, [29, 1] + args(rnd)[2:], lr=0x1011af2b)      # RAM_PD hook: alive again
        m.poke(RST, 0x100)
        m.call(13, args(rnd))                                   # in reset (interrupt handler)
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        b = result['bmu']
        self.assertEqual([(x['prev'], x['state']) for x in b], [(0, 1), (1, 2), (2, 4), (4, 2), (2, 3)])
        self.assertEqual([x['id'] for x in b], [3, 4, 3, 10, 13])
        alive = b[1]
        self.assertEqual((alive['old'], alive['readback'], alive['lr'], alive['r1']), (0x58f21678, B.PATTERN, 0x1024d04b, 8))
        self.assertEqual([c['number'] for c in alive['recent']], [alive['number'] - k for k in range(1, 5)])
        self.assertEqual({c['lr'] for c in alive['recent']}, {0x10111101 + 8 * n for n in range(2, 6)})
        self.assertEqual((b[0]['old'], b[0]['readback']), (0, 0))
        self.assertEqual(b[4]['dwc'][RST], 0)                  # in reset: DWC3 words not read
        text = R.text(result)
        self.assertIn('DEAD -> ALIVE', text)
        self.assertIn('domain ON 8', text)
        self.assertTrue(text.startswith('USBTRACE4'))
        # collector freeze: no test, nothing stored
        ring = bytearray(m.ring())
        struct.pack_into('<I', ring, 24, 1)
        m.u.mem_write(RING, bytes(ring))
        m.poke(RST, 0x101)
        dwc.log.clear()
        clk(m, rnd, 60)
        self.assertEqual(dwc.log, [])
        # next power-on: everything reset, test off until the hooks come again
        m.call(1, args(rnd))
        h = m.header()
        self.assertEqual((h[32], h[33], h[34], h[60], h[62], h[10]), (0, 0, 0, 0, 0, 2))
        clk(m, rnd, 61)
        self.assertEqual(dwc.log, [])

    def test_bmu_wraparound(self):
        m, dwc, rnd = self.machine(12)
        m.call(1, args(rnd))
        m.call(12, args(rnd))
        m.call(11, args(rnd))
        m.poke(RST, 0x101)
        for n in range(9):                                      # the last one is the first test: unknown -> dead
            clk(m, rnd, n)
        for n in range(100):                                    # flapping: every other call a change
            dwc.alive = bool(n % 2)
            clk(m, rnd, 100 + n % 7)
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        seqs = [x['bmu_seq'] for x in result['bmu']]
        total = m.header()[34]
        self.assertEqual(total, 1 + 99)
        self.assertEqual(seqs, list(range(1, BMU_FIRST + 1)) + list(range(total - (BMU_CAP - BMU_FIRST) + 1, total + 1)))

    def test_main_ring_and_pd(self):
        m, dwc, rnd = self.machine(13)
        m.call(1, args(rnd))
        for n in range(200):
            clk(m, rnd, n, hook_id=2 + n % 2)
        for n in range(40):
            m.call(10, [n % 32, n & 1] + args(rnd)[2:], lr=0x100da397 + 8 * n)
        result = R.decode(m.ring())
        self.assertEqual(result['invalid_slots'], [])
        self.assertEqual(len(result['records']), CAP)
        self.assertEqual([r['seq'] for r in result['records']][:B.FIRST], list(range(1, B.FIRST + 1)))
        self.assertEqual(len(result['pd']), B.PD_CAP)
        self.assertEqual(result['bmu'], [])                     # no gate/power-up hooks: never tested


class Static(unittest.TestCase):
    def test_manifest(self):
        self.assertTrue(MANIFEST['exclusive_free'])
        self.assertEqual(len(IMAGE) - len(SOURCE), MANIFEST['appended_bytes'])
        changed = [i for i in range(len(SOURCE) - 2) if SOURCE[i] != IMAGE[i]]
        self.assertEqual([hex(BASE + i) for i in changed], MANIFEST['changed_offsets'])
        built = (ROOT / 'out' / 'EG1630XX.BIN').read_bytes()
        self.assertEqual(built, IMAGE)
        windows = [(site - BASE, size) for site, size in HOOK.values()]
        self.assertTrue(all(any(at <= i < at + n for at, n in windows) for i in changed))
        self.assertEqual(sorted(HOOK), list(range(1, 16)))

    def test_layout(self):
        self.assertEqual(B.CAPACITY, 28)
        self.assertTrue(256 + 256 * 12 + B.PD_CAP * 128 + B.BMU_CAP * 192 + B.CAPACITY * 192 <= 0x5000)
        self.assertGreaterEqual(B.PATTERN, 0x40000000)
        self.assertLess(B.PATTERN, 0x80000000)                  # not DDR


if __name__ == '__main__':
    unittest.main(verbosity=2)
