#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scan_lit.py - B7: поиск ориентиров Z6 II в EG Z50.

python -I scan_lit.py <eg.bin>
Ищет: (1) сырые 32-бит слова; (2) пары MOVW/MOVT; (3) литеральные пулы
4095/2048 и 255/128 рядом; (4) строку "IIP".
"""
import struct
import sys

BASE = 0x10020000

WORDS = [
    0x09000201, 0x09010001, 0x09000001, 0x09010000,
    0x201009D0, 0x201009F0, 0x20100BB0,
    0x201009C0, 0x201009E0, 0x20100BA0,
    0x20100400, 0x20102040, 0x20100000,
]


def movw_imm(hw, hw2):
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
    buf = open(path, 'rb').read()

    print('== 1. Сырые слова ==')
    tw = set(WORDS)
    hits = {}
    for off in range(0, len(buf) - 3, 2):
        w = struct.unpack_from('<I', buf, off)[0]
        if w in tw:
            hits.setdefault(w, []).append(BASE + off)
    for w in WORDS:
        lst = hits.get(w, [])
        print('%#010x: %d%s' % (w, len(lst), ' ' + ' '.join('%#x' % x for x in lst[:24]) if lst else ''))

    print('== 2. MOVW/MOVT ==')
    n = len(buf) // 2
    a = struct.unpack('<%dH' % n, buf[:n * 2])
    pend = {}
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
                    if val in tw:
                        print('%#010x: movw/movt r%d = %#010x' % (pend[r[0]][2], r[0], val))

    print('== 3. Литпулы 4095/2048 и 255/128 рядом (окно 64 байта) ==')
    for hi, mid, lo1, lo2 in ((0xFFF, 0x800, 0xFF, 0x80),):
        pos_hi = []
        for off in range(0, len(buf) - 3, 4):
            if struct.unpack_from('<I', buf, off)[0] == hi:
                pos_hi.append(off)
        pairs = 0
        for off in pos_hi:
            found = False
            for d in range(-64, 65, 4):
                o2 = off + d
                if 0 <= o2 <= len(buf) - 4 and struct.unpack_from('<I', buf, o2)[0] == mid:
                    found = True
                    break
            if found:
                pairs += 1
                print('4095/2048: слова по %#x (4095), %#x (2048)' % (BASE + off, BASE + o2))
        print('всего пар 4095/2048: %d' % pairs)
        pos_lo = []
        for off in range(0, len(buf) - 3, 4):
            if struct.unpack_from('<I', buf, off)[0] == lo1:
                pos_lo.append(off)
        pairs = 0
        for off in pos_lo:
            found = False
            for d in range(-64, 65, 4):
                o2 = off + d
                if 0 <= o2 <= len(buf) - 4 and struct.unpack_from('<I', buf, o2)[0] == lo2:
                    found = True
                    break
            if found:
                pairs += 1
                if pairs <= 40:
                    print('255/128: слова по %#x (255), %#x (128)' % (BASE + off, BASE + o2))
        print('всего пар 255/128: %d' % pairs)

    print('== 4. Строка IIP ==')
    i = 0
    while True:
        i = buf.find(b'IIP\x00', i)
        if i < 0:
            break
        print('строка IIP по %#x' % (BASE + i))
        i += 1


if __name__ == '__main__':
    main()
