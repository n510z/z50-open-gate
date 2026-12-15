# -*- coding: utf-8 -*-
"""atlas_lookup.py - поиск функций в атласе firewere (INDEX.csv) по адресу и по имени.
Только чтение копии CSV. python -I atlas_lookup.py <INDEX.csv> [--addr a,b,c] [--name шаблон] [--max N]"""
import csv, sys, re, argparse
sys.stdout.reconfigure(encoding='utf-8')
ap = argparse.ArgumentParser()
ap.add_argument('index')
ap.add_argument('--addr', default='')
ap.add_argument('--name', default='')
ap.add_argument('--max', type=int, default=40)
a = ap.parse_args()
rows = []
with open(a.index, encoding='utf-8', errors='replace', newline='') as f:
    for r in csv.DictReader(f):
        try:
            r['_a'] = int(r['addr'], 16); r['_s'] = int(r['size'] or 0)
        except Exception:
            continue
        rows.append(r)
print('строк атласа: %d' % len(rows))
origins = {}
for r in rows:
    origins[r['origin']] = origins.get(r['origin'], 0) + 1
print('origin:', ', '.join('%s=%d' % kv for kv in sorted(origins.items(), key=lambda kv: -kv[1])[:8]))
named = [r for r in rows if not r['name'].startswith(('FUN_', 'LAB_', 'thunk_'))]
print('именованных функций: %d' % len(named))
if a.addr:
    print('--- по адресу:')
    for t in a.addr.split(','):
        v = int(t, 16)
        hit = [r for r in rows if r['_a'] <= v < r['_a'] + max(r['_s'], 1)]
        if not hit:
            hit = [r for r in rows if abs(r['_a'] - v) <= 0x10]
        for r in hit[:2]:
            print('  %#010x: %s | %s | origin=%s | size=%d | callers=%s | status=%s | %s' % (
                v, r['name'], r['module'], r['origin'], r['_s'], r['callers'], r['status'], r['signature'][:110]))
        if not hit:
            print('  %#010x: в атласе нет' % v)
if a.name:
    print('--- по имени /%s/:' % a.name)
    rx = re.compile(a.name, re.I)
    n = 0
    for r in rows:
        if rx.search(r['name']) or rx.search(r['signature']):
            print('  %s %s | %s | origin=%s | %s' % (r['addr'], r['name'], r['module'], r['origin'], r['signature'][:100]))
            n += 1
            if n >= a.max:
                print('  ... (ограничено %d)' % a.max); break
    if n == 0:
        print('  ничего')
