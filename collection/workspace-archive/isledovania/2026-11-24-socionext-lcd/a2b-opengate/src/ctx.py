# -*- coding: utf-8 -*-
"""ctx.py - контекст байтов вокруг вхождений строки или адреса (только чтение).
python -I ctx.py <bin> <hex_va> <before> <after>      -> дамп байтов/ASCII вокруг адреса
python -I ctx.py <bin> --find <ascii>                 -> все вхождения строки с контекстом
python -I ctx.py <bin> --u32 <value>                  -- все позиции u32 (hex или dec) с контекстом"""
import sys, struct, re
BASE = 0x10020000
buf = open(sys.argv[1], 'rb').read()
def show(va, before, after):
    o = va - BASE
    a = max(0, o - before); b = min(len(buf), o + after)
    print('%08X:' % va)
    for p in range(a, b, 16):
        chunk = buf[p:p + 16]
        print('  %08X  %-48s |%s|' % (BASE + p, ' '.join('%02x' % c for c in chunk),
              ''.join(chr(c) if 32 <= c < 127 else '.' for c in chunk)))
if sys.argv[2] == '--find':
    s = sys.argv[3].encode('latin1')
    before = int(sys.argv[4], 0) if len(sys.argv) > 4 else 24
    after = int(sys.argv[5], 0) if len(sys.argv) > 5 else 32
    p = 0; n = 0
    while True:
        p = buf.find(s, p)
        if p < 0: break
        show(BASE + p, before, after); n += 1
        p += 1
    print('всего: %d' % n)
elif sys.argv[2] == '--u32':
    v = int(sys.argv[3], 0)
    before = int(sys.argv[4], 0) if len(sys.argv) > 4 else 24
    after = int(sys.argv[5], 0) if len(sys.argv) > 5 else 24
    needle = struct.pack('<I', v); p = 0; n = 0
    while True:
        p = buf.find(needle, p)
        if p < 0: break
        if p % 4 == 0:
            show(BASE + p, before, after); n += 1
        p += 1
    print('всего (по выравненанию 4): %d' % n)
else:
    show(int(sys.argv[2], 16), int(sys.argv[3], 0), int(sys.argv[4], 0))
