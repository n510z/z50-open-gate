#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dump_rows.py - полная распечатка таблицы видеорежимов 0x106459CC (30 строк по 0x1C)
и сравнение полей: PAL против NTSC внутри одного размера, свободные строки 20-23.

Запуск: python -I dump_rows.py <image.bi> [--out json]
"""
import argparse
import json
import struct
import sys
from pathlib import Path

BASE = 0x10020000
TABLE = 0x106459CC
REC = 0x1C
NROWS = 30

NAMES = {
    0: '4K 29.97p High', 1: '4K 29.97p Normal', 2: '4K 25p High', 3: '4K 25p Normal',
    4: '4K 23.976p High', 5: '4K 23.976p Normal', 6: '1080 59.94p High', 7: '1080 59.94p Normal',
    8: '1080 50p High', 9: '1080 50p Normal', 10: '1080 29.97p High', 11: '1080 29.97p Normal',
    12: '1080 25p High', 13: '1080 25p Normal', 14: '1080 23.976p High', 15: '1080 23.976p Normal',
    16: '1080 23.98 (?) High', 17: '1080 23.98 (?) Normal', 18: '1080 (?) High', 19: '1080 (?) Normal',
    20: '720p 59.94p High (сток) / свободная', 21: '720p 59.94p Normal (сток) / свободная',
    22: '720p 50p High (сток) / свободная', 23: '720p 50p Normal (сток) / свободная',
    24: '1080 119.88p High', 25: '1080 119.88p Normal', 26: '1080 100p High', 27: '1080 100p Normal',
    28: '1080 (?) High', 29: '1080 (?) Normal',
}


def decode(buf, n):
    o = n * REC
    w, h = struct.unpack_from('<2H', buf, o)
    tb, dur, zero, gop, mx, avg = struct.unpack_from('<6I', buf, o + 4)
    return dict(row=n, name=NAMES.get(n, ''), w=w, h=h, timebase=tb, duration=dur,
                zero=zero, gop_m=gop & 0xFFFF, gop_n=gop >> 16,
                max_bps=mx, avg_bps=avg, fps=(tb / dur) if dur else 0)


def fmt(r):
    return ('%2d %-28s %4dx%-4d tb=%-6d dur=%-5d fps=%7.3f ноль=%d GOP M=%d N=%-3d max=%4.0f avg=%4.0f Мбит/с'
            % (r['row'], r['name'], r['w'], r['h'], r['timebase'], r['duration'], r['fps'],
               r['zero'], r['gop_m'], r['gop_n'], r['max_bps'] / 1e6, r['avg_bps'] / 1e6))


def compare(a, b, what):
    keys = ('w', 'h', 'zero', 'gop_m', 'gop_n', 'max_bps', 'avg_bps')
    diff = {k: (a[k], b[k]) for k in keys if a[k] != b[k]}
    same = 'ИДЕНТИЧНЫ (кроме tb/dur)' if not diff else 'ОТЛИЧАЮТСЯ: %s' % diff
    print('%s: %s' % (what, same))
    return diff


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    buf = a.image.read_bytes()[TABLE - BASE:TABLE - BASE + NROWS * REC]
    rows = [decode(buf, i) for i in range(NROWS)]
    for r in rows:
        print(fmt(r))
    print()
    diffs = {}
    diffs['4K 30p vs 25p'] = compare(rows[0], rows[2], '4K 29.97p (0) vs 4K 25p (2)')
    diffs['4K 25p vs 24p'] = compare(rows[2], rows[4], '4K 25p (2) vs 4K 23.976p (4)')
    diffs['1080 30p vs 25p'] = compare(rows[10], rows[12], '1080 29.97p (10) vs 1080 25p (12)')
    diffs['1080 25p vs 24p'] = compare(rows[12], rows[14], '1080 25p (12) vs 1080 23.976p (14)')
    diffs['1080 120p vs 100p'] = compare(rows[24], rows[26], '1080 119.88p (24) vs 1080 100p (26)')
    diffs['строка 4 vs 20'] = compare(rows[4], rows[20], '4K 23.976p High (4) vs строка 20 (сток 720p)')
    diffs['строка 14 vs 24'] = compare(rows[14], rows[24], '1080 23.976p High (14) vs 1080 119.88p High (24)')
    print()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(rows=rows, diffs={k: {kk: list(vv) for kk, vv in v.items()}
                                                     for k, v in diffs.items()}),
                                indent=1, ensure_ascii=False), encoding='utf-8')
    print('saved', a.out)


if __name__ == '__main__':
    main()
