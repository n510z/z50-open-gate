#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_image.py - B6: сверка адресов и байтов хуков LUTLAB v28 с образом eg1630_026000.bi.
Только чтение. База 0x10020000.

python -I -B -X utf8 verify_image.py <eg.bin>
"""
import array
import struct
import sys

BASE = 0x10020000
FN_IMP_CONFIG = 0x100E19F2
SITE_G = 0x100E1C9C          # ldr r1,[r5,#0x54]; mov r0,r4; bl 0x100e279a
SITE_S = 0x100E1CA4          # ldr r1,[r5,#0x5c]; bl 0x100e271e
FN_CURVES = 0x100E271E
FN_COLOR = 0x100E279A
FN_APPLIER = 0x100E281A
FN_APPLIER_LOW = 0x101111C2
WRAP_10_11 = 0x100E18DC
WRAP_19 = 0x100E26BC
LOAD_22 = 0x10112B68
LOAD_129 = 0x10112BAC
PC_SET = 0x1041E66E
PC_SET_CURVE = 0x101ED302
PC_TABLE = 0xC292E418
PC_RECORDS = 0x11384C1C

WATCH = {
    FN_COLOR: '0x100e279a (цвет G)',
    FN_CURVES: '0x100e271e (кривые S)',
    FN_APPLIER: '0x100e281a (imp_applier)',
    WRAP_10_11: '0x100e18dc (обёртка P[0x10/11])',
    WRAP_19: '0x100e26bc (обёртка P[0x19])',
    LOAD_22: '0x10112b68 (загрузчик P[0x22])',
    LOAD_129: '0x10112bac (загрузчик P[0x23..27])',
    PC_SET: '0x1041e66e (PC_SET имя/настройки)',
    PC_SET_CURVE: '0x101ed302 (PC_SET_CURVE)',
}


def off(va):
    return va - BASE


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    buf = open(sys.argv[1], 'rb').read()
    print('образ: %d байт, покрытие %#x..%#x' % (len(buf), BASE, BASE + len(buf)))

    def bytes_at(va, n):
        return buf[off(va):off(va) + n]

    print()
    print('== байты функций перехвата ==')
    print('0x100e271e[10]:', bytes_at(FN_CURVES, 10).hex(' '), '(сток 2.8: 70 b5 0c 00 05 46 38 d0 23 68)')
    print('0x100e279a[10]:', bytes_at(FN_COLOR, 10).hex(' '), '(сток 2.8: 70 b5 0c 00 05 46 3a d0 30 f0)')
    print('imp_config 0x100e19f2[12]:', bytes_at(FN_IMP_CONFIG, 12).hex(' '), '(B3: 2d e9 f0 41 0d 46 04 46 4f f0 00 07)')
    print('сайт 0x100e1c9c[8]:', bytes_at(SITE_G, 8).hex(' '), '(B3: 69 6d 20 46 00 f0 7d fd)')
    print('сайт 0x100e1ca4[8]:', bytes_at(SITE_S, 8).hex(' '), '(B3: ldr r1,[r5,#0x5c]; bl 0x100e271e)')

    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    md.skipdata = True

    print()
    print('== дизасм imp_config: порядок вызовов ==')
    code = buf[off(FN_IMP_CONFIG):off(FN_IMP_CONFIG) + 0x1000]
    calls = []
    for ins in md.disasm(code, FN_IMP_CONFIG):
        if ins.mnemonic in ('bl', 'blx') and ins.op_str.startswith('#'):
            try:
                t = int(ins.op_str.lstrip('#'), 16)
            except ValueError:
                continue
            if t in WATCH:
                calls.append((ins.address, t))
    for a, t in calls:
        print('  %#010x  bl %#010x  %s' % (a, t, WATCH[t]))
    order = [t for _, t in calls]
    print('порядок: ' + ' -> '.join('%x' % t for t in order))

    print()
    print('== дизасм imp_applier 0x100e281a (целиком, до 0x600 байт) ==')
    code = buf[off(FN_APPLIER):off(FN_APPLIER) + 0x600]
    for ins in md.disasm(code, FN_APPLIER):
        if ins.mnemonic in ('pop.w', 'pop') and ('pc' in ins.op_str):
            print('  %#010x  %s %s   (выход функции)' % (ins.address, ins.mnemonic, ins.op_str))
            break
    for ins in md.disasm(code, FN_APPLIER):
        if ins.mnemonic in ('bl', 'blx'):
            print('  %#010x  %s %s' % (ins.address, ins.mnemonic, ins.op_str))

    print()
    print('== записи Picture Control 0x11384c1c ==')
    for i in range(12):
        rec = bytes_at(PC_RECORDS + i * 0xB0, 0x20)
        name = rec[3:0x17].split(b'\0')[0].decode('ascii', 'replace')
        print('  rec+%#04x id=%#04x sub=%#04x класс=%#04x имя=%r' % (i * 0xB0, rec[0], rec[1], rec[2], name))
    copy = bytes_at(0x11385F5C, 0x20)
    print('  копия 0x11385f5c: id=%#04x класс=%#04x имя=%r' % (copy[0], copy[2], copy[3:0x17].split(b'\0')[0]))

    print()
    print('== xref: BL на PC_SET 0x1041e66e и PC_SET_CURVE 0x101ed302 ==')
    a16 = array.array('H')
    a16.frombytes(buf[:len(buf) & ~1])
    n = len(a16)
    hits = {t: [] for t in (PC_SET, PC_SET_CURVE)}
    for i in range(n - 1):
        h1 = a16[i]
        if (h1 & 0xF800) != 0xF000:
            continue
        h2 = a16[i + 1]
        if (h2 & 0xF800) != 0xD000:
            continue
        off11 = ((h1 & 0x7FF) << 11) | (h2 & 0x7FF)
        if off11 & 0x200000:
            off11 -= 0x400000
        target = (BASE + i * 2 + 4 + off11 * 2) & 0xFFFFFFFF
        if target in hits:
            hits[target].append(BASE + i * 2)
    for t, lst in hits.items():
        print('  %#010x: %d вызовов' % (t, len(lst)))
        for a in lst[:12]:
            print('    %#010x' % a)

    print()
    print('== xref: литералы PC_TABLE 0xc292e418 ==')
    lit = []
    needle = struct.pack('<I', PC_TABLE)
    for o in range(0, len(buf) - 3, 4):
        if buf[o:o + 4] == needle:
            lit.append(BASE + o)
    print('  %d литералов' % len(lit))
    for a in lit[:12]:
        print('    %#010x' % a)


if __name__ == '__main__':
    main()
