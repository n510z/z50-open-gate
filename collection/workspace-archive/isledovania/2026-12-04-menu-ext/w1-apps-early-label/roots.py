# -*- coding: utf-8 -*-
"""List menu pages that open other pages (rows with handler 0x1041ce21): the menu roots.
Usage: roots.py IMAGE"""
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')
BASE = 0x10020000
ARRAY = 0x11d87f74
data = open(sys.argv[1], 'rb').read()
def w(at, n=1):
    return [struct.unpack_from('<I', data, at - BASE + 4 * i)[0] for i in range(n)]
def ok(p):
    return BASE <= p < BASE + len(data) and not p & 1
for pid in range(1024):
    m = w(ARRAY + pid * 24, 6)
    count = m[5] & 0xffff
    if not 0x1000 <= m[0] < 0x1100 or not ok(m[3]) or not ok(m[4]) or not 1 <= count <= 128:
        continue
    opens = []
    for i in range(count):
        ev = w(m[4] + 4 * i)[0]
        if not ok(ev):
            continue
        rec = w(ev + 12 * 16, 4)
        if rec[1] & ~1 == 0x1041ce20 and 0 < rec[3] < 0x400:
            opens.append((i, rec[3]))
    if len(opens) >= 6:
        print('page %#x type %#x rows %d: opens %d pages via 0x1041ce21: %s' % (
            pid, m[0], count, len(opens), ' '.join('%d->%#x' % (i, t) for i, t in opens)))
