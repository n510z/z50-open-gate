#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selector_diff.py - сравнение матриц двух прогонов test_selector_unicorn.py.

Читает два selector-unicorn-*.json и печатает входы (размер, частота, качество),
где отличается номер строки или запись. Ожидание для кандидатов B4a: отличаются
ровно 4 пары (размер, частота) x 2 качества = 8 входов: (2, rate_pal), (2, rate_ntsc),
(3, rate_pal), (3, rate_ntsc).
"""
import json
import sys

def load(a, b):
    ra = json.load(open(a, encoding='utf-8'))['matrix']
    rb = json.load(open(b, encoding='utf-8'))['matrix']
    ka = {(x['size'], x['rate'], x['quality']): x for x in ra}
    kb = {(x['size'], x['rate'], x['quality']): x for x in rb}
    assert ka.keys() == kb.keys(), 'разные наборы входов'
    diffs = []
    for k in ka:
        xa, xb = ka[k], kb[k]
        if xa['row'] != xb['row'] or xa.get('w') != xb.get('w') or xa.get('gop_n') != xb.get('gop_n') \
           or xa.get('max_bps') != xb.get('max_bps'):
            diffs.append((k, xa['row'], xb['row'],
                          (xa.get('w'), xa.get('h'), xa.get('gop_n'), xa.get('max_bps')),
                          (xb.get('w'), xb.get('h'), xb.get('gop_n'), xb.get('max_bps'))))
    pairs = sorted({(d[0][0], d[0][1]) for d in diffs})
    print('входов всего: %d; отличаются: %d; пар (размер,частота): %d %s'
          % (len(ka), len(diffs), len(pairs), pairs))
    for k, rowa, rowb, da, db in sorted(diffs):
        print('  %s: строка %s -> %s  %s -> %s' % (k, rowa, rowb, da, db))
    return diffs, pairs


if __name__ == '__main__':
    load(sys.argv[1], sys.argv[2])
