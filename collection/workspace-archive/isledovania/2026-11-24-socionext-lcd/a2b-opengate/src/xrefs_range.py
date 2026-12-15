#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xrefs_range.py - кто ссылается на диапазон адресов данных в EG (Z50/Z30). Только чтение.
Ищет: литеральные указатели (u32 в диапазоне), Thumb LDR Rd,[PC,#imm] и ADR (ADD Rd,PC),
MOVW+MOVT, ARM LDR Rd,[PC,#imm]. Capstone даёт листинг вокруг найденного места.

python -I xrefs_range.py <eg.bin> <hex_lo> <hex_hi> [--before 0x20] [--after 0x14] [--max 40]
"""
import array
import struct
import sys

BASE = 0x10020000
try:
    import capstone
except Exception:
    capstone = None


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    args = list(sys.argv[1:])
    before, after, limit = 0x20, 0x14, 40
    for k in ('--before', '--after', '--max'):
        if k in args:
            i = args.index(k)
            v = int(args[i + 1], 0)
            del args[i:i + 2]
            if k == '--before':
                before = v
            elif k == '--after':
                after = v
            else:
                limit = v
    path = args[0]
    lo = int(args[1], 16) & ~1
    hi = int(args[2], 16) & ~1
    buf = open(path, 'rb').read()
    a16 = array.array('H')
    a16.frombytes(buf[:len(buf) & ~1])
    hits = []   # (site, target, kind)
    for off in range(0, len(buf) - 3, 4):
        v = struct.unpack_from('<I', buf, off)[0]
        if lo <= (v & ~1) < hi:
            hits.append((BASE + off, v & ~1, 'литерал'))
    pending = {}
    for i in range(len(a16) - 1):
        hw = a16[i]
        site = BASE + i * 2
        kind = None
        if (hw & 0xF800) == 0x4800:
            kind = 'LDR-литерал'
        elif (hw & 0xF800) == 0xA000 and ((hw >> 8) & 7) != 7:
            kind = 'ADR'
        if kind:
            t = ((site + 4) & ~3) + (hw & 0xFF) * 4
            if lo <= t < hi:
                hits.append((site, t, kind))
        if (hw & 0xFBF0) == 0xF240:
            hw2 = a16[i + 1]
            if (hw2 & 0x8000) == 0:
                imm = (((hw & 0xF) << 12) | (((hw >> 10) & 1) << 11) | (((hw2 >> 12) & 0x7) << 8) | (hw2 & 0xFF))
                pending[(hw2 >> 8) & 0xF] = (i, imm)
        elif (hw & 0xFBF0) == 0xF2C0:
            hw2 = a16[i + 1]
            if hw2 & 0x8000:
                continue
            hi16 = (((hw & 0xF) << 12) | (((hw >> 10) & 1) << 11) | (((hw2 >> 12) & 0x7) << 8) | (hw2 & 0xFF))
            rd = (hw2 >> 8) & 0xF
            if rd in pending and 0 < i - pending[rd][0] <= 16:
                full = (hi16 << 16) | pending[rd][1]
                if lo <= full < hi:
                    hits.append((BASE + pending[rd][0] * 2, full, 'MOVW+MOVT'))
    hits.sort()
    print('Диапазон %#010x..%#010x: ссылок %d' % (lo, hi, len(hits)))
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB) if capstone else None
    for site, target, kind in hits[:limit]:
        print('  %#010x -> %#010x  %s' % (site, target, kind))
        if md is not None and kind != 'литерал':
            code = buf[site - before - BASE: site + after - BASE]
            for ins in md.disasm(code, site - before):
                mark = '>>' if ins.address == site else '  '
                print('    %s %#010x: %-8s %s' % (mark, ins.address, ins.mnemonic, ins.op_str))
    if len(hits) > limit:
        print('  ... (показано %d из %d)' % (limit, len(hits)))


if __name__ == '__main__':
    main()
