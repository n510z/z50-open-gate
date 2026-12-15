#!/usr/bin/env python3
"""Static RE helpers for Nikon Z50 EG (SoC, Thumb-2, base 0x10020000) and EX MCU (Cortex-M4, flash 0x08000000).

Usage (python -I relib.py CMD ...):
  dis   eg|ex lo:hi [lo:hi ...]      Thumb disassembly, PC-relative literals resolved
  disa  eg lo:hi                      ARM disassembly
  callers eg|ex addr [addr ...]       BL/BLX/B.W callers + literal pointers (u32 == addr or addr|1)
  lits  eg lo hi                      code sites loading a literal in [lo,hi]
  w32   eg value [value...]           every 4-aligned word equal to value (data refs)
  deco addr                           locate Ghidra decompiled file for function containing addr
"""
import sys, struct, re, bisect
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

EG_PATH = Path(r'Z:\proshivka\emulator\firmware\extracted\eg1630_026000.bi')
EX_PATH = Path(r'Z:\proshivka\emulator\firmware\extracted\ex1630_021000.bi')
EG_BASE, EX_BASE = 0x10020000, 0x08000000
DECO = Path(r'Z:\proshivka\firewere\firmware\auto')

_cache = {}


def load(which):
    if which not in _cache:
        if which == 'eg':
            _cache[which] = (EG_PATH.read_bytes(), EG_BASE)
        elif which == 'ex':
            _cache[which] = (EX_PATH.read_bytes(), EX_BASE)
        else:
            raise SystemExit('bad image ' + which)
    return _cache[which]


def u32(which, addr):
    src, base = load(which)
    return struct.unpack_from('<I', src, addr - base)[0]


def dis(which, lo, hi, arm=False, out=None):
    src, base = load(which)
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM if arm else CS_MODE_THUMB)
    lines = []
    for i in md.disasm(src[lo - base:hi - base], lo):
        extra = ''
        m = re.search(r'\[pc, #(-?0x[0-9a-f]+|-?\d+)\]', i.op_str)
        if i.mnemonic.startswith('ldr') and m:
            a = ((i.address + 4) & ~3) + int(m.group(1), 0)
            if base <= a < base + len(src) - 3:
                extra = f'   ; ={u32(which, a):#010x}'
        lines.append(f'{i.address:#x}: {i.bytes.hex():<10} {i.mnemonic} {i.op_str}{extra}')
    txt = '\n'.join(lines)
    if out:
        out.write(f'==== {which} {lo:#x}..{hi:#x}\n' + txt + '\n')
    else:
        print(f'==== {which} {lo:#x}..{hi:#x}')
        print(txt)
    return lines


def branch_targets(which, lo=None, hi=None):
    """Yield (site, kind, target) for all Thumb BL/BLX/B.W in the code range."""
    src, base = load(which)
    lo = base if lo is None else lo
    hi = base + len(src) if hi is None else hi
    n = (hi - lo) // 2
    hw = struct.unpack_from(f'<{n}H', src, lo - base)
    for i in range(n - 1):
        a, b = hw[i], hw[i + 1]
        if (a & 0xF800) != 0xF000:
            continue
        kind = b & 0xD000
        if kind not in (0xD000, 0xC000, 0x9000):
            continue
        s = (a >> 10) & 1
        j1, j2 = (b >> 13) & 1, (b >> 11) & 1
        off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((a & 0x3FF) << 12) | ((b & 0x7FF) << 1)
        off -= s << 25
        site = lo + 2 * i
        t = site + 4 + off
        if kind == 0xC000:
            t &= ~3
        yield site, {0xD000: 'bl', 0xC000: 'blx', 0x9000: 'b.w'}[kind], t


def callers(which, addr):
    hits = [(s, k, t) for s, k, t in branch_targets(which) if t == addr or t == (addr & ~1)]
    src, base = load(which)
    lits = [base + 4 * k for k in range(len(src) // 4)
            if struct.unpack_from('<I', src, 4 * k)[0] in (addr, addr | 1)]
    return hits, lits


_deco_index = None


def deco_index():
    global _deco_index
    if _deco_index is None:
        idx = []
        for p in DECO.rglob('*.c'):
            m = re.match(r'([0-9a-f]{8})_', p.name)
            if m:
                idx.append((int(m.group(1), 16), p))
        idx.sort()
        _deco_index = idx
    return _deco_index


def deco_path(addr):
    idx = deco_index()
    keys = [a for a, _ in idx]
    i = bisect.bisect_right(keys, addr) - 1
    if i < 0:
        return None
    a, p = idx[i]
    return p if addr - a < 0x4000 else None


def main():
    cmd = sys.argv[1]
    a = sys.argv[2:]
    if cmd == 'dis':
        which = a[0]
        for spec in a[1:]:
            lo, hi = (int(x, 16) for x in spec.split(':'))
            dis(which, lo, hi)
    elif cmd == 'disa':
        for spec in a[1:]:
            lo, hi = (int(x, 16) for x in spec.split(':'))
            dis(a[0], lo, hi, arm=True)
    elif cmd == 'callers':
        which = a[0]
        for s in a[1:]:
            t = int(s, 16)
            hits, lits = callers(which, t)
            print(f'{t:#x} ({which}) calls {len(hits)}: ' + ' '.join(f'{s:#x}:{k}' for s, k, _ in hits[:60])
                  + f'  literals({len(lits)}): ' + ' '.join(f'{x:#x}' for x in lits[:30]))
    elif cmd == 'lits':
        which = a[0]
        lo, hi = int(a[1], 16), int(a[2], 16)
        src, base = load(which)
        end = base + len(src)
        addr_set = {base + o for o in range(0, len(src) - 4, 4) if lo <= struct.unpack_from('<I', src, o)[0] <= hi}
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
        for o in range(0, len(src) - 8, 2):
            hw = struct.unpack_from('<H', src, o)[0]
            pc = base + o
            if (hw & 0xF800) == 0x4800:
                la = ((pc + 4) & ~3) + (hw & 0xFF) * 4
                rt = (hw >> 8) & 7
            elif hw == 0xF8DF:
                hw2 = struct.unpack_from('<H', src, o + 2)[0]
                la = ((pc + 4) & ~3) + (hw2 & 0xFFF)
                rt = hw2 >> 12
            else:
                continue
            if la in addr_set:
                v = struct.unpack_from('<I', src, la - base)[0]
                nxt = ' ; '.join(f'{i.mnemonic} {i.op_str}' for i in list(md.disasm(src[o:o + 28], pc))[1:7])
                p = deco_path(pc)
                fn = p.name if p else '?'
                print(f'{pc:#x} r{rt}={v:#x} [{fn}] | {nxt}')
    elif cmd == 'w32':
        which = a[0]
        src, base = load(which)
        for s in a[1:]:
            v = int(s, 16)
            hits = [base + 4 * k for k in range(len(src) // 4) if struct.unpack_from('<I', src, 4 * k)[0] == v]
            print(f'{v:#010x}: {len(hits)} hits: ' + ' '.join(f'{x:#x}' for x in hits[:80]))
    elif cmd == 'deco':
        for s in a:
            print(s, deco_path(int(s, 16)))
    elif cmd == 'range':
        # callers with site restricted to [lo,hi]
        which = a[0]
        lo, hi = int(a[1], 16), int(a[2], 16)
        for s, k, t in branch_targets(which, lo, hi):
            p = deco_path(s)
            print(f'{s:#x} {k} -> {t:#x} [{p.name if p else "?"}]')


if __name__ == '__main__':
    main()
