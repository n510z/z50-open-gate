#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_s3b.py v3: ловим PC зависания сессии 3b через watchdog-хук."""
import struct, sys
from pathlib import Path
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *

HERE = Path(r'Z:\proshivka\mv10\apps\lutlab')
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location('d5', HERE / 'test_lutlab2_v28.py')
t28 = importlib.util.module_from_spec(spec)
sys.argv = ['d5']
spec.loader.exec_module(t28)
b = t28.Bench()
names = list(t28.make_luts.looks())
STOCK = t28.make_luts.STOCK
PC2 = [v * 85 // 100 for v in STOCK]
PC3 = [v * 70 // 100 for v in STOCK]
LUTP = 'A:' + chr(92) + 'LUT' + chr(92)
colour_ref = b.firmware_colour()
b.imp.clear(); b.firmware_load()
b.session(['DOWN'] * 1 + ['OK', 'MENU'])
cubes = sorted(n[len(LUTP):] for n in b.files if n.endswith(('.CUB', '.CUBE')) and len(n) < 35)
nb = len(names) + 1
shown = sorted(cubes + ['MYLOOK.NKC'])
first_file = 4 + nb
index = {n: 4 + i for i, n in enumerate(sorted(set(names)) + ['HASSEY'])}
index.update({n: first_file + i for i, n in enumerate(shown)})
total = (first_file + len(shown) + 5 + 3) + 8 + 2
at = [index['LOG10']]

def go(to):
    steps = (to - at[0]) % total
    at[0] = to
    return ['DOWN'] * steps if steps <= total // 2 else ['UP'] * (total - steps)

convert = first_file + len(shown) + 1
save = convert + 1
window = save + 2
script = go(index['SUNSET.CUBE']) + ['OK']
script += go(convert) + ['OK']
script += go(save) + ['OK']
script += go(3) + ['OK']
script += go(index['MYLOOK.NKC']) + ['OK']
script += go(index['NLOG']) + ['OK']
script += go(0) + ['OK']
script += go(index['LOG8']) + ['OK']
script += go(window) + ['OK']
script += ['MENU']
r = b.session(script)
print('session2 r=%s' % (hex(r) if r is not None else None))

b.picture_control(PC2); b.firmware_load()
at[0] = 3
r = b.session(go(index['NLOG']) + ['OK', 'MENU'])
print('s3 r=%s' % (hex(r) if r is not None else None))

# session 3b с watchdog: останов после 60M инструкций этой сессии
b.picture_control(PC3); b.firmware_load()
at[0] = 3
mu = b.mu
watch = {'n': 0, 'pc': 0, 'pcs': []}
real_session = b.session

def on_watch(mu_, addr, size, ud):
    watch['n'] += 1
    watch['pc'] = addr
    if len(watch['pcs']) < 40 or watch['n'] % 100000 == 0:
        watch['pcs'].append((addr - t28.APP, b.step))
    if len(watch['pcs']) > 40:
        watch['pcs'].pop(0)
    if watch['n'] >= 60_000_000:
        mu_.emu_stop()

script = go(index['MYLOOK.NKC']) + ['OK', 'MENU']
watch['n'] = 0
hh = mu.hook_add(UC_HOOK_CODE, on_watch)
r = real_session(script)
mu.hook_del(hh)
print('s3b r=%s instructions=%d last-pc=%#x step=%d/%d' % (hex(r) if r is not None else None, watch['n'], watch['pc'], b.step, len(script)))
print('sample pcs (app-off, step):', [(hex(a), st) for a, st in watch['pcs'][-16:]])
log = b.files.get('A:' + chr(92) + chr(92) + 'LUTLAB.TXT', b'').decode('ascii', 'replace')
tail = [l for l in log.splitlines() if 'MYLOOK' in l or 'SET ' in l]
print(chr(10).join(tail[-8:]) if tail else '(no MYLOOK/SET lines)')
for p in b.problems[:4]: print('PROBLEM', p)
