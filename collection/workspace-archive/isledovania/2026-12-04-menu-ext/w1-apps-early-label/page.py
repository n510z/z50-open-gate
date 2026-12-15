# -*- coding: utf-8 -*-
"""Dump a menu page of an EG image by page id (descriptor array 0x11d87f74 + id*24).
Usage: page.py IMAGE id [id ...]   (--brief prints rows only)"""
import struct
import sys

sys.stdout.reconfigure(encoding='utf-8')
BASE = 0x10020000
ARRAY = 0x11d87f74
data = open(sys.argv[1], 'rb').read()
brief = '--brief' in sys.argv
ids = [int(x, 0) for x in sys.argv[2:] if not x.startswith('--')]


def w(at, n=1):
    return [struct.unpack_from('<I', data, at - BASE + 4 * i)[0] for i in range(n)]


def ptr_ok(p):
    return BASE <= p < BASE + len(data) and not p & 1


for pid in ids:
    m = w(ARRAY + pid * 24, 6)
    count = m[5] & 0xffff
    print('page id %#x meta %#x: type %#x geom %#x layout %#x rows %#x ev %#x  subtype %#x rows %d' % (
        pid, ARRAY + pid * 24, m[0], m[1], m[2], m[3], m[4], m[5] >> 16, count))
    if not ptr_ok(m[3]) or not 0 < count <= 128:
        continue
    rows = w(m[3], 7 * count)
    for i in range(count):
        r = rows[7 * i:7 * i + 7]
        line = '  %2d slot=%4d w1=%5s w2=%5s w3=%x fl=%10s icon=%5s id=%6s' % (
            i, r[0], hex(r[1]), hex(r[2]), r[3], hex(r[4]), hex(r[5]), hex(r[6]))
        if not brief and ptr_ok(m[4]):
            ev = w(m[4] + 4 * i)[0]
            if ptr_ok(ev):
                rec = w(ev + 12 * 16, 4)
                rec6 = w(ev + 6 * 16, 4)
                line += '  ok=%s aux=%s p=%s | left=%s' % (hex(rec[1]), hex(rec[2]), hex(rec[3]), hex(rec6[1]))
        print(line)
