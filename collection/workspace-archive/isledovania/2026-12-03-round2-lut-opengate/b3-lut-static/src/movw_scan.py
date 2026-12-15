#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""movw_scan.py - B3: MOVW+MOVT, собирающие заданные 32-бит константы.
python -I movw_scan.py <eg.bin> <val1,val2>
"""
import struct
import sys

BASE = 0x10020000


def movw_imm(hw, hw2):
    # MOVW: 11110 i 10 0100 imm4 | 0 imm3 Rd imm8
    if (hw & 0xFBF0) != 0xF240:
        return None
    imm4 = hw & 0xF
    i = (hw >> 10) & 1
    imm3 = (hw2 >> 12) & 0x7
    rd = (hw2 >> 8) & 0xF
    imm8 = hw2 & 0xFF
    return rd, (i << 11) | (imm4 << 8) | (imm3 << 8) | imm8


def movt_imm(hw, hw2):
    if (hw & 0xFBF0) != 0xF2C0:
        return None
    imm4 = hw & 0xF
    i = (hw >> 10) & 1
    imm3 = (hw2 >> 12) & 0x7
    rd = (hw2 >> 8) & 0xF
    imm8 = hw2 & 0xFF
    return rd, (i << 11) | (imm4 << 8) | (imm3 << 8) | imm8


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    path = sys.argv[1]
    targets = [int(x, 0) for x in sys.argv[2].split(',')]
    buf = open(path, 'rb').read()
    n = len(buf) // 2
    a = struct.unpack('<%dH' % n, buf[:n * 2])
    pend = {}
    hits = 0
    for i in range(n - 1):
        hw = a[i]
        site = BASE + i * 2
        if (hw & 0xFBF0) == 0xF240:
            hw2 = a[i + 1]
            if (hw2 & 0x8000) == 0:
                r = movw_imm(hw, hw2)
                if r:
                    pend[r[0]] = (i, r[1], site)
        elif (hw & 0xFBF0) == 0xF2C0:
            hw2 = a[i + 1]
            if (hw2 & 0x8000) == 0:
                r = movt_imm(hw, hw2)
                if r and r[0] in pend and i - pend[r[0]][0] <= 12:
                    val = (r[1] << 16) | pend[r[0]][1]
                    if val in targets:
                        hits += 1
                        print('%#010x: movw/movt r%d = %#010x' % (pend[r[0]][2], r[0], val))
    print('всего: %d' % hits)


if __name__ == '__main__':
    main()
