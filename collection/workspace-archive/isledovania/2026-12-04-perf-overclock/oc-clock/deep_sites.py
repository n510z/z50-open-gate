# -*- coding: utf-8 -*-
"""Deep look at 0x04264xxx literal sites: dump words around site, wider search for users,
including movw/movt pairs building 0x04264xxx addresses."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

EG_PATH = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
EG_BASE = 0x10020000

SITES = [
    (0x106f878c, 0x0426425C),
    (0x106f8798, 0x0426465C),
    (0x105bad04, 0x04264F96),
    (0x119f56b4, 0x04264660),
    (0x119fdda4, 0x04264660),
    (0x119fe9d4, 0x04264660),
]

def words(data, base, va, before, after):
    off = va - base
    out = []
    for i in range(-before, after + 1, 4):
        o = off + i
        if 0 <= o <= len(data) - 4:
            w = struct.unpack_from('<I', data, o)[0]
            out.append("%08x: %08x" % (va + i, w))
    return "\n".join(out)

def find_user(data, base, va, win, mode_name):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if mode_name == 'Thumb' else CS_MODE_ARM)
    md.skipdata = True
    start = va - base - win
    if start < 0:
        return None
    insns = list(md.disasm(data[start:start + 2 * win + 8], base + start))
    hits = []
    for i, insn in enumerate(insns):
        eff = None
        if insn.mnemonic in ('ldr', 'ldrb') and 'pc' in insn.op_str:
            try:
                imm = int(insn.op_str.split('#')[1].rstrip(']'), 0)
            except Exception:
                continue
            pcbase = insn.address + 8 if mode_name == 'ARM' else (insn.address + 4) & ~3
            eff = pcbase + imm
        elif insn.mnemonic == 'adr':
            try:
                imm = int(insn.op_str.split('#')[1], 0)
                eff = ((insn.address + 4) & ~3) + imm
            except Exception:
                pass
        if eff == va:
            hits.append(i)
    return insns, hits

def show(insns, hits, label):
    for h in hits:
        print("-- %s user at %08x:" % (label, insns[h].address))
        for j in range(max(0, h - 8), min(len(insns), h + 12)):
            k = insns[j]
            mark = ' <<<' if j == h else ''
            print("   %08x  %-8s %s%s" % (k.address, k.mnemonic, k.op_str, mark))

def main():
    data = open(EG_PATH, 'rb').read()
    for va, w in SITES:
        print("=" * 70)
        print("SITE VA %08x (%08x)" % (va, w))
        print(words(data, EG_BASE, va, 0x20, 0x20))
        for win in (0x400, 0x1200):
            r = find_user(data, EG_BASE, va, win, 'Thumb')
            if r:
                insns, hits = r
                if hits:
                    show(insns, hits, 'Thumb win=%x' % win)
                    break
            r = find_user(data, EG_BASE, va, win, 'ARM')
            if r:
                insns, hits = r
                if hits:
                    show(insns, hits, 'ARM win=%x' % win)
                    break

if __name__ == '__main__':
    main()
