#!/usr/bin/env python3
"""Find every code reference to an MMIO range in the EG image: PC-relative literal loads and movw/movt pairs.
Usage: python -I mmioscan.py LO HI [LO HI ...]      (hex, inclusive)
Prints: site, kind, register, owning decompiled function (if any), next 8 instructions."""
import sys, struct, re
sys.path.insert(0, r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a3-lcd-power')
import relib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

src, base = relib.load('eg')
END = base + len(src)
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


def ranges():
    out = []
    a = [int(x, 16) for x in sys.argv[1:]]
    for i in range(0, len(a) - 1, 2):
        out.append((a[i], a[i + 1]))
    return out


def ctx(off, n=9):
    pc = base + off
    ins = list(md.disasm(src[off:off + 4 * n + 8], pc))
    return ' ; '.join(f'{i.mnemonic} {i.op_str}' for i in ins[:n])


def main():
    rg = ranges()
    n = (len(src) - 8) // 2
    hw = struct.unpack_from(f'<{len(src) // 2}H', src, 0)
    hits = {}
    # literal words in range
    for k in range(len(src) // 4):
        v = struct.unpack_from('<I', src, 4 * k)[0]
        if any(lo <= v <= hi for lo, hi in rg):
            la = base + 4 * k
            hits.setdefault(('LIT', la), set()).add(v)
    # code loading such literals
    for o in range(0, len(src) - 8, 2):
        h = hw[o // 2]
        pc = base + o
        la = None
        if (h & 0xF800) == 0x4800:
            la = ((pc + 4) & ~3) + (h & 0xFF) * 4
            rt = (h >> 8) & 7
        elif h == 0xF8DF:
            h2 = hw[o // 2 + 1]
            la = ((pc + 4) & ~3) + (h2 & 0xFFF)
            rt = h2 >> 12
        elif (h & 0xFBF0) == 0xF240:        # movw rt, #imm16
            h2 = hw[o // 2 + 1]
            imm = ((h >> 0) & 0xF) << 12 | (h2 & 0xF000) | (h2 & 0xFF)
            rt = h & 0xF
            if any(lo <= imm <= hi for lo, hi in rg):
                p = relib.deco_path(pc)
                print(f'{pc:#x} MOVW r{rt},#{imm:#x} [{p.name if p else "?"}] | {ctx(o)}')
            continue
        elif (h & 0xFBF0) == 0xF2C0:        # movt rt, #imm16
            h2 = hw[o // 2 + 1]
            imm = ((h >> 0) & 0xF) << 12 | (h2 & 0xF000) | (h2 & 0xFF)
            rt = h & 0xF
            if any(lo <= imm <= hi for lo, hi in rg):
                p = relib.deco_path(pc)
                print(f'{pc:#x} MOVT r{rt},#{imm:#x} [{p.name if p else "?"}] | {ctx(o)}')
            continue
        else:
            continue
        if ('LIT', la) in hits:
            v = struct.unpack_from('<I', src, la - base)[0]
            if any(lo <= v <= hi for lo, hi in rg):
                p = relib.deco_path(pc)
                print(f'{pc:#x} LDR  r{rt},={v:#x} (lit@{la:#x}) [{p.name if p else "?"}] | {ctx(o)}')


if __name__ == '__main__':
    main()
