# -*- coding: utf-8 -*-
"""Disassemble context before/after each literal site in EG image.
Tries ARM and Thumb around each site to find the instruction that loads the literal."""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

EG_PATH = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
EG_BASE = 0x10020000

SITES = [
    (0x106f878c, "0x0426425C"),
    (0x106f8798, "0x0426465C"),
    (0x105bad04, "0x04264F96"),
    (0x11e0f5ac, "0x04264000 (2nd)"),
    (0x119f56b4, "0x04264660 (ARM926)"),
    (0x119fdda4, "0x04264660 (ARM926)"),
    (0x119fe9d4, "0x04264660 (ARM926)"),
]

def main():
    data = open(EG_PATH, 'rb').read()
    for va, name in SITES:
        print("=" * 70)
        print("SITE VA %08x  literal %s" % (va, name))
        # find ldr rX, [pc, #imm] referencing this literal: scan disassembly window before
        for mode, cn in ((CS_MODE_ARM, 'ARM'), (CS_MODE_THUMB, 'Thumb')):
            md = Cs(CS_ARCH_ARM, mode)
            md.skipdata = True
            start = va - EG_BASE - 0x100
            if start < 0:
                continue
            found = None
            insns = list(md.disasm(data[start:start + 0x100 + 8], EG_BASE + start))
            for i, insn in enumerate(insns):
                if insn.mnemonic == 'ldr' and 'pc' in insn.op_str:
                    # compute effective literal address
                    try:
                        imm = int(insn.op_str.split('#')[1].rstrip(']'), 0)
                    except Exception:
                        continue
                    pcbase = insn.address + 8 if cn == 'ARM' else (insn.address + 4) & ~3
                    eff = pcbase + imm
                    if eff == va:
                        found = insn
                        ctx_start = max(0, i - 6)
                        print("-- %s code using literal (insn at %08x):" % (cn, insn.address))
                        for j in range(ctx_start, min(len(insns), i + 14)):
                            k = insns[j]
                            mark = ' <<<' if j == i else ''
                            print("   %08x  %-8s %s%s" % (k.address, k.mnemonic, k.op_str, mark))
                        break
            if found:
                break
        else:
            print("   no ldr-pc user found in preceding 0x100 bytes (may be data/table)")

if __name__ == '__main__':
    main()
