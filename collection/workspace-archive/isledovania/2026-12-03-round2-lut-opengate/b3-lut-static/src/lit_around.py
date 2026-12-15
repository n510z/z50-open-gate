#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lit_around.py - B3: все u32-литералы в диапазоне значений + листинг вокруг каждого сайта.
python -I lit_around.py <eg.bin> <lo> <hi> [--pad 0x40] [--max 200]
"""
import struct
import sys

BASE = 0x10020000


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = sys.argv[1:]
    pad = 0x40
    limit = 200
    if '--pad' in args:
        pad = int(args[args.index('--pad') + 1], 0)
    if '--max' in args:
        limit = int(args[args.index('--max') + 1], 0)
    path, lo, hi = args[0], int(args[1], 0), int(args[2], 0)
    buf = open(path, 'rb').read()
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    hits = []
    for off in range(0, len(buf) - 3, 4):
        v = struct.unpack_from('<I', buf, off)[0]
        if lo <= v < hi:
            hits.append((BASE + off, v))
    print('литералов: %d' % len(hits))
    for site, v in hits[:limit]:
        print('=== lit %#010x = %#010x' % (site, v))
        start = max(0, site - pad - BASE)
        end = min(len(buf), site - BASE + 4)
        for ins in md.disasm(buf[start:end], BASE + start):
            print('   %#010x: %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    if len(hits) > limit:
        print('... обрезано, всего %d' % len(hits))


if __name__ == '__main__':
    main()
