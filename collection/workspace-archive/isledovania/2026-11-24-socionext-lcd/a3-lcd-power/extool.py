#!/usr/bin/env python3
"""EX MCU (ex1630, Cortex-M4 Thumb, flash 0x08000000) helpers.
Usage: python -I extool.py refs VA [VA ...]     all B/Bcc/BL/BLX + literal pointers (word == va or va|1)
       python -I extool.py words VA N           dump N u32 words
       python -I extool.py callersof FN         BL/BLX/B.W callers with 6 preceding instructions
"""
import sys, struct
sys.path.insert(0, r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a3-lcd-power')
import relib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

src, base = relib.load('ex')
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


def short_refs(targets):
    n = len(src) // 2
    hw = struct.unpack_from(f'<{n}H', src, 0)
    out = []
    for i in range(n - 1):
        h = hw[i]
        pc = base + 2 * i
        t = kind = None
        if (h & 0xF800) == 0xE000:
            off = h & 0x7FF
            off -= 0x800 if off & 0x400 else 0
            t, kind = pc + 4 + 2 * off, 'b'
        elif (h & 0xF000) == 0xD000:
            off = h & 0xFF
            off -= 0x100 if off & 0x80 else 0
            t, kind = pc + 4 + 2 * off, 'bcc'
        elif (h & 0xF800) == 0x4700:
            continue
        if t is not None and t in targets:
            out.append((t, pc, kind))
    return out


def refs():
    tg = {int(a, 16) & ~1: a for a in sys.argv[2:]}
    out = []
    for s, k, t in relib.branch_targets('ex'):
        if (t & ~1) in tg:
            out.append((t & ~1, s, k))
    out += short_refs(set(tg))
    for t in sorted(tg):
        hs = sorted({(s, k) for tt, s, k in out if tt == t})
        lits = [base + 4 * i for i in range(len(src) // 4) if struct.unpack_from('<I', src, 4 * i)[0] in (t, t | 1)]
        print(f'{t:#x}: {len(hs)} branch refs: ' + '  '.join(f'{s:#x}:{k}' for s, k in hs[:30])
              + f'   literals({len(lits)}): ' + ' '.join(f'{x:#x}' for x in lits[:12]))


def words():
    a, n = int(sys.argv[2], 16), int(sys.argv[3], 0)
    w = struct.unpack_from(f'<{n}I', src, a - base)
    for i in range(0, n, 4):
        print(f'{a + 4 * i:#010x}: ' + ' '.join(f'{x:08x}' for x in w[i:i + 4]))


def callersof():
    fn = int(sys.argv[2], 16) & ~1
    sites = sorted({s for s, k, t in relib.branch_targets('ex') if (t & ~1) == fn})
    for s in sites:
        ins = list(md.disasm(src[s - 18 - base:s - base], s - 18))
        print(f'--- call at {s:#x}: ' + ' ; '.join(f'{i.mnemonic} {i.op_str}' for i in ins))


if __name__ == '__main__':
    {'refs': refs, 'words': words, 'callersof': callersof}[sys.argv[1]]()
