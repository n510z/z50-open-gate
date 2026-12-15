# -*- coding: utf-8 -*-
"""Find literal references to 0x04264xxx in EG image and DSC bootloader dump,
disassemble context around each hit (both ARM and Thumb disasm for context).
Usage: python disasm_pll.py
"""
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

EG_PATH = r"Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin"
EG_BASE = 0x10020000
BL_PATH = r"Z:\proshivka\mv10\evidence\camera\HWBOOT-4-2026-11-14.BIN"
BL_BASE = 0x10000000
BL_LIMIT = 0x20000  # first 0x20000 = DSC BootLoader

TARGETS = [0x04264000, 0x0426425C, 0x0426465C, 0x04264660, 0x04264F96,
           0x04266000, 0x0426A000]

def load(path):
    with open(path, 'rb') as f:
        return f.read()

def find_literals(data, base, targets, limit=None):
    hits = []
    n = len(data) if limit is None else min(len(data), limit)
    tgt = set(targets)
    for off in range(0, n - 3, 4):
        w = struct.unpack_from('<I', data, off)[0]
        if w in tgt:
            hits.append((base + off, off, w))
    return hits

def disas(data, base, va, length, thumb=False, back=0x40):
    start_off = va - base - back
    if start_off < 0:
        start_off = 0
    size = (va - base - start_off) + length
    code = data[start_off:start_off + size]
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    md.skipdata = True
    out = []
    for insn in md.disasm(code, base + start_off):
        out.append("%08x  %-8s %s" % (insn.address, insn.mnemonic, insn.op_str))
    return "\n".join(out)

def main():
    print("=== EG literal scan (ARM words) ===")
    eg = load(EG_PATH)
    for va, off, w in find_literals(eg, EG_BASE, TARGETS):
        print("EG lit @ VA %08x (off %08x): %08x" % (va, off, w))

    print("\n=== Bootloader literal scan (first 0x20000) ===")
    bl = load(BL_PATH)
    for va, off, w in find_literals(bl, BL_BASE, TARGETS, BL_LIMIT):
        print("BL lit @ VA %08x (off %08x): %08x" % (va, off, w))

    print("\n=== EG: disassembly around 0x1002BD00..0x1002BE80 (ARM) ===")
    print(disas(eg, EG_BASE, 0x1002BE80, 0x180, thumb=False, back=0x180))

if __name__ == '__main__':
    main()
