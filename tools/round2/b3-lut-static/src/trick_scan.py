#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trick_scan.py (v2) - B3: найти, где TARGET собирается как literal +- imm
после LDR-литерала (Thumb 0x48xx и ldr.w 0xF8DF). Якорь - LDR, не пул.
python -I trick_scan.py <eg.bin> <target1,target2> [--win 10]
"""
import struct
import sys

BASE = 0x10020000


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = sys.argv[1:]
    win = 10
    if '--win' in args:
        win = int(args[args.index('--win') + 1], 0)
    path = args[0]
    targets = [int(x, 0) for x in args[1].split(',')]
    buf = open(path, 'rb').read()
    a16 = struct.unpack('<%dH' % (len(buf) // 2), buf[:len(buf) & ~1])
    n = len(a16)
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    md.skipdata = True
    found = 0
    for i in range(n):
        hw = a16[i]
        site = BASE + i * 2
        val = None
        if (hw & 0xF800) == 0x4800:
            pool = ((site + 4) & ~3) + (hw & 0xFF) * 4
            if pool - BASE + 4 <= len(buf):
                val = struct.unpack_from('<I', buf, pool - BASE)[0]
            rd = (hw >> 8) & 7
        elif (hw & 0xFFFF) == 0xF8DF:
            hw2 = a16[i + 1]
            pool = ((site + 4) & ~3) + (hw2 & 0xFFF)
            if pool - BASE + 4 <= len(buf):
                val = struct.unpack_from('<I', buf, pool - BASE)[0]
            rd = (hw2 >> 12) & 0xF
        else:
            continue
        if val is None or abs(val - min(targets)) > 0x1000:
            # быстрый фильтр: цель рядом?
            if all(abs(val - t) > 0x1000 for t in targets):
                continue
        code = buf[i * 2: (i + 2 + 2 * win) * 2]
        insns = list(md.disasm(code, site))
        for k, ins in enumerate(insns):
            if ins.mnemonic in ('subs', 'adds', 'sub', 'add', 'sub.w', 'add.w') and '#' in ins.op_str:
                op = ins.op_str.split('#')
                if len(op) == 2 and op[1].isdigit():
                    imm = int(op[1], 0)
                    got = val - imm if ins.mnemonic == 'subs' else val + imm
                    if got in targets:
                        found += 1
                        print('%#010x: ldr=%#010x (%#010x) %s #%#x -> %#010x' % (
                            site, val, val, ins.mnemonic, imm, got))
                        for ins2 in insns[max(0, k - 4): k + 6]:
                            mark = '>>' if ins2.address == ins.address else '  '
                            print('    %s %#010x: %-8s %s' % (mark, ins2.address, ins2.mnemonic, ins2.op_str))
                        print()
                        break
    print('всего: %d' % found)


if __name__ == '__main__':
    main()
