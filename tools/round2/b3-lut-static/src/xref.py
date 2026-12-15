#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xref.py - B3: ссылки на адрес/диапазон в EG-образе Z50 C2.60 (литералы u32,
Thumb LDR-литерал, MOVW+MOVT) и прямые вызовы BL/BLX на функцию.
Только чтение. База образа 0x10020000.

python -I xref.py <eg.bin> <lo> <hi> [--max 60]
"""
import array
import struct
import sys

BASE = 0x10020000
_MD = None


def _md():
    global _MD
    if _MD is None:
        import capstone
        _MD = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return _MD


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    path, lo, hi = sys.argv[1], int(sys.argv[2], 0) & ~1, int(sys.argv[3], 0) & ~1
    limit = 60
    if '--max' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--max') + 1], 0)
    buf = open(path, 'rb').read()
    lit_hits = []
    for off in range(0, len(buf) - 3, 4):
        v = struct.unpack_from('<I', buf, off)[0]
        if lo <= (v & ~1) < hi:
            lit_hits.append((BASE + off, v & ~1))
    print('литералов u32 в [%#x..%#x): %d' % (lo, hi, len(lit_hits)))
    for site, t in lit_hits[:limit]:
        print('  lit %#010x -> %#010x' % (site, t))
    if len(lit_hits) > limit:
        print('  ... всего %d' % len(lit_hits))

    a16 = array.array('H')
    a16.frombytes(buf[:len(buf) & ~1])
    n = len(a16)
    # Thumb LDR-литерал (0x48xx) и BL/BLX
    bl_hits = []
    ldr_hits = []
    i = 0
    hw = a16[i]
    for i in range(n - 1):
        hw = a16[i]
        site = BASE + i * 2
        if (hw & 0xF800) == 0x4800:
            t = ((site + 4) & ~3) + (hw & 0xFF) * 4
            if lo <= t < hi:
                ldr_hits.append((site, t))
        if (hw & 0xF800) == 0xF000:
            hw2 = a16[i + 1]
            if (hw2 & 0xD000) == 0xD000:  # кандидат BL/BLX - точная цель через capstone
                md = _md()
                for ins in md.disasm(buf[i * 2:i * 2 + 4], site):
                    if ins.mnemonic in ('bl', 'blx') and ins.op_str.startswith('#'):
                        try:
                            t = int(ins.op_str[1:], 16)
                        except ValueError:
                            continue
                        if lo <= (t & ~1) < hi:
                            bl_hits.append((site, t & ~1))
                    break
    print('LDR-литеральных ссылок: %d' % len(ldr_hits))
    for site, t in ldr_hits[:limit]:
        print('  ldr %#010x -> %#010x' % (site, t))
    print('BL/BLX на диапазон: %d' % len(bl_hits))
    for site, t in bl_hits[:limit]:
        print('  bl  %#010x -> %#010x' % (site, t))
    if len(bl_hits) > limit:
        print('  ... всего %d' % len(bl_hits))


if __name__ == '__main__':
    main()
