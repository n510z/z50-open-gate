# -*- coding: utf-8 -*-
"""Scan EG image for movw/movt pairs building 0x0426xxxx / 0x0428xxxx / 0x0427xxxx addresses.
Thumb: movt Rd,#imm16 hi; word pair (0xF6C0|..., ...). ARM: 0xE340/0xE341... with imm12 low.
We detect the ARM movt byte pattern (26/28/27 04 4x E3) and Thumb halfword pairs (0xF6Cx, 0x0N26/27/28),
then disassemble around each hit to recover movw low half."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

EG_PATH = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
EG_BASE = 0x10020000
REGIONS = [
    (0x10020000, 0x10660000, "EG main code"),
    (0x119ec030, 0x11c32ef0, "ARM926 firmware"),
    (0x11d00000, 0x11e20000, "EG append"),
]

def thumb_hits(data, base, lo, hi):
    out = []
    off_lo = lo - base
    off_hi = hi - base
    for o in range(off_lo, off_hi - 4, 2):
        h1 = struct.unpack_from('<H', data, o)[0]
        if 0xF6C0 <= h1 <= 0xF6CF:
            h2 = struct.unpack_from('<H', data, o + 2)[0]
            if (h2 & 0x0700) == 0 and (h2 & 0xFF) in (0x26, 0x27, 0x28):
                out.append((base + o, 'Thumb', h2 & 0xFF))
    return out

def arm_hits(data, base, lo, hi):
    out = []
    off_lo = lo - base
    off_hi = hi - base
    for o in range(off_lo, off_hi - 4, 4):
        w = struct.unpack_from('<I', data, o)[0]
        if 0xE3400000 <= w < 0xE34D0000 and (w & 0xFFF) in (0x426, 0x427, 0x428):
            out.append((base + o, 'ARM', w & 0xFFF))
    return out

def ctx(data, va, mode_name, forward=10, back=6):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if mode_name == 'Thumb' else CS_MODE_ARM)
    md.skipdata = True
    start = va - EG_BASE
    insns = list(md.disasm(data[start:start + 4 * (forward + back)], va - 4 * back))
    for i, ins in enumerate(insns):
        if ins.address == va:
            lo_idx = max(0, i - back)
            return insns[lo_idx:i + forward]
    return []

def main():
    data = open(EG_PATH, 'rb').read()
    for lo, hi, name in REGIONS:
        print("=" * 70)
        print("REGION %s (%08x-%08x)" % (name, lo, hi))
        hits = thumb_hits(data, EG_BASE, lo, hi) + arm_hits(data, EG_BASE, lo, hi)
        hits.sort()
        print("movt #0x0426/27/28 hits: %d" % len(hits))
        shown = 0
        for va, mode, imm in hits:
            if shown > 60:
                print("  ... (truncated)")
                break
            print("-- %08x %s movt imm12=%03x" % (va, mode, imm))
            for ins in ctx(data, va, mode):
                mark = ' <<<' if ins.address == va else ''
                print("     %08x  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
            shown += 1

if __name__ == '__main__':
    main()
