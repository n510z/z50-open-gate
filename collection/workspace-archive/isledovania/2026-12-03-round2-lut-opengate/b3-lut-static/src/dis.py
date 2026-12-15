#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dis.py - B3: дизасемблирование участка EG-образа. Thumb. База 0x10020000.
python -I dis.py <eg.bin> <addr> <size>
"""
import sys

BASE = 0x10020000


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    path, addr, size = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0)
    buf = open(path, 'rb').read()
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    code = buf[addr - BASE: addr - BASE + size]
    for ins in md.disasm(code, addr):
        print('%#010x: %-10s %s' % (ins.address, ins.mnemonic, ins.op_str))


if __name__ == '__main__':
    main()
