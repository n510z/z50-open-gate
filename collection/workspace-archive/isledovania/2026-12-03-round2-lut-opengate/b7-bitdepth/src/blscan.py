#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""blscan.py - B7: все BL-вызовы на цель и BL-дерево функции.
python -I blscan.py <eg.bin> callers|callees <addr> [code_end_hex]
"""
import struct
import sys

BASE = 0x10020000
CODE_END = 0x10560000


def bl_targets(buf, lo=BASE, hi=CODE_END):
    """{target: [sites]} для всех BL в области кода."""
    n = (hi - lo) // 2
    a = struct.unpack('<%dH' % n, buf[lo - BASE: lo - BASE + n * 2])
    out = {}
    for i in range(n - 1):
        hw1, hw2 = a[i], a[i + 1]
        if (hw1 & 0xF800) == 0xF000 and (hw2 & 0xD000) == 0xD000:
            s = (hw1 >> 0) & 0x7FF
            s10 = (hw2 & 0x7FF) | ((hw2 >> 12) & 1) << 11
            # J1/J2 биты
            j1 = (hw2 >> 13) & 1
            j2 = (hw2 >> 14) & 1
            i1 = ~(j1 ^ ((hw1 >> 10) & 1)) & 1
            i2 = ~(j2 ^ ((hw1 >> 11) & 1)) & 1
            imm = (i1 << 23) | (i2 << 22) | (s10 << 12) | (s << 1)
            if (hw2 & 0x1000) == 0:  # BL (not BLX)
                sign = -1 if s else 1
                tgt = (hw1 & 0) + lo + i * 2 + 4 + sign * imm
                out.setdefault(tgt & ~1, []).append(lo + i * 2)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    buf = open(sys.argv[1], 'rb').read()
    cmd = sys.argv[2]
    addr = int(sys.argv[3], 16)
    t = bl_targets(buf)
    rev = {}
    for tgt, sites in t.items():
        for s in sites:
            rev.setdefault(s, tgt)
    if cmd == 'callers':
        for s in sorted(t.get(addr, [])):
            print('bl с %#x -> %#x' % (s, addr))
    elif cmd == 'callees':
        for s in sorted(rev):
            if addr <= s < addr + int(sys.argv[4], 16) if len(sys.argv) > 4 else False:
                pass
        # все BL из диапазона [addr, addr+size)
        size = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x200
        for s in sorted(rev):
            if addr <= s < addr + size:
                print('bl %#x -> %#x' % (s, rev[s]))


if __name__ == '__main__':
    main()
