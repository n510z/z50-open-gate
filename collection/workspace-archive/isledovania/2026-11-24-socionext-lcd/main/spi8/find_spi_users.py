#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Кто в прошивке EG обращается к SPI-каналам 0x2C0A08xx (канал 8) и 0x2C0A09xx (канал 9, панель).

Методы: (1) слова-литералы в пулах (точные адреса и базовые адреса блоков 0x2C0A0800/0x2C0A0900),
        (2) пары Thumb MOVW/MOVT, (3) пары ARM MOVW/MOVT.
Запуск: python -I -X utf8 find_spi_users.py   (результат — на экран)
"""
import struct
import sys

IMG = r"Z:/proshivka/emulator/firmware/extracted/eg1630_026000.bi"
BASE = 0x10020000
TARGETS = {8: (0x2C0A0800, 0x2C0A08FF), 9: (0x2C0A0900, 0x2C0A09FF)}


def thumb_movw(w1, w2):
    if (w1 & 0xFBF0) != 0xF240:
        return None
    imm4 = w1 & 0xF
    i = (w1 >> 10) & 1
    imm3 = (w2 >> 12) & 0x7
    imm8 = w2 & 0xFF
    return (imm4 << 12) | (i << 11) | (imm3 << 8) | imm8, w2 & 0xF


def thumb_movt(w1, w2):
    if (w1 & 0xFBF0) != 0xF2C0:
        return None
    imm4 = w1 & 0xF
    i = (w1 >> 10) & 1
    imm3 = (w2 >> 12) & 0x7
    imm8 = w2 & 0xFF
    return (imm4 << 12) | (i << 11) | (imm3 << 8) | imm8, w2 & 0xF


def main():
    data = open(IMG, "rb").read()
    n = len(data) // 4
    w = struct.unpack_from("<%dI" % n, data, 0)
    for ch, (lo, hi) in TARGETS.items():
        print(f"=== SPI channel {ch}: 0x{lo:08X}-0x{hi:08X} ===")
        lit = {}
        for i in range(n):
            v = w[i]
            if lo <= v <= hi:
                lit.setdefault(v, []).append(BASE + i * 4)
        print("  literal-pool words:")
        for v in sorted(lit):
            locs = lit[v]
            print(f"    0x{v:08X} x{len(locs):3d} @ " + " ".join(f"0x{a:08X}" for a in locs[:12]) + (" ..." if len(locs) > 12 else ""))
        pairs = {}
        for i in range(n - 1):
            r = thumb_movw(w[i], w[i + 1])
            if not r:
                continue
            lo16, rd = r
            for j in range(i + 2, min(i + 18, n - 1)):
                t = thumb_movt(w[j], w[j + 1])
                if not t or t[1] != rd:
                    continue
                addr = (t[0] << 16) | lo16
                if lo <= addr <= hi:
                    pairs.setdefault(addr, []).append(BASE + i * 4)
                break
        print("  Thumb MOVW/MOVT pairs:")
        for a in sorted(pairs):
            locs = pairs[a]
            print(f"    0x{a:08X} x{len(locs):3d} @ " + " ".join(f"0x{x:08X}" for x in locs[:12]) + (" ..." if len(locs) > 12 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
