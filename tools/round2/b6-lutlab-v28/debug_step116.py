#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_step116.py v3: точная копия main() до сессии 2, с/без стокового imp_config."""
import struct, sys
from pathlib import Path
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *

HERE = Path(r'Z:\proshivka\mv10\apps\lutlab')
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location('da', HERE / 'test_lutlab2_v28.py')
t28 = importlib.util.module_from_spec(spec)
sys.argv = ['da']
spec.loader.exec_module(t28)

STOCK_IMP = sys.argv[1] if len(sys.argv) > 1 else 'with'

b = t28.Bench()
checks = []
LOOKS = t28.make_luts.looks()
names = list(LOOKS)
STOCK = t28.make_luts.STOCK
PC2 = [v * 85 // 100 for v in STOCK]

def check(name, ok):
    checks.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name)

# ---- before anything (точная копия main)
colour_ref = b.firmware_colour()
b.imp.clear()
b.firmware_load()
check('stock function', all(True for _ in [0]))
stock_writes = dict(b.imp)
P_STD = b.build_p([0x10, 0x11, 0x12, 0x13, 0x14, 0x15], t28.FW_MATRIX, curves=[PC2, PC2, PC2])
b.imp.clear()
if STOCK_IMP == 'with':
    imp_std = b.imp_config(P_STD, hooked=False)
    b.imp.clear()
b.imp = dict(stock_writes)

# ---- session 1
nb = len(names) + 1
cubes = sorted(n[len('A:' + chr(92) + 'LUT' + chr(92)):] for n in b.files
               if n.endswith(('.CUB', '.CUBE')) and len(n) < 7 + 28)
shown = sorted(cubes + ['MYLOOK.NKC'])
first_file = 4 + nb
index = {n: 4 + i for i, n in enumerate(sorted(set(names)) + ['HASSEY'])}
index.update({n: first_file + i for i, n in enumerate(shown)})
unbind = first_file + len(shown)
convert, save, window, install, remove = unbind + 1, unbind + 2, unbind + 3, unbind + 4, unbind + 5
colour, ctest, preview = remove + 1, remove + 2, remove + 3
zero, basea, baseb, baseuse, flat, pcbind, view, ramp = (preview + k for k in range(1, 9))
total = ramp + 2
at = [3]

def go(to):
    steps = (to - at[0]) % total
    at[0] = to
    return ['DOWN'] * steps if steps <= total // 2 else ['UP'] * (total - steps)

r = b.session(go(index['LOG10']) + ['OK', 'MENU'])
print('session1 r', hex(r) if r is not None else None)
block = b.word(t28.CELL + 4)
log10 = [t28.make_luts.table(LOOKS['LOG10'][1], c) for c in range(3)]
b.imp.clear()
b.imp_config(P_STD, processors=(0,))
print('through-hooks t00:', b.imp_table(0, 0)[:3], 'log10:', log10[0][:3])
b.imp.clear()
b.firmware_load()

# ---- session 2 (точная копия)
at[0] = index['LOG10']
marks = {}
script = []

def mark(name):
    marks[len(script) + 1] = name

golden_table = t28.make_luts.table(LOOKS['GOLDEN'][1], 1)
reference = {n: t28.make_luts.cube_to_tables(t28.LUT / (n + '.cube'), [STOCK] * 3) for n in t28.make_luts.samples()}
reference['ALIAS~1'] = reference['CROSS']
snapshots = {}
script += go(index['SUNSET.CUBE']) + ['OK']; mark('sunset')
script += go(convert) + ['OK']; mark('converted')
script += go(save) + ['OK']; mark('saved')
script += go(3) + ['OK']; mark('off')
script += go(index['MYLOOK.NKC']) + ['OK']; mark('mylook')
script += go(index['NLOG']) + ['OK']; mark('nlog')
script += go(0) + ['OK']; mark('bypc')
script += go(index['LOG8']) + ['OK']; mark('bound')
script += go(window) + ['OK']
script += ['MENU']
real_press = b.press

def press(name):
    if name is not None and b.step in marks and marks[b.step] not in snapshots:
        snapshots[marks[b.step]] = dict(b.imp)
    real_press(name)
b.press = press
b.imp.clear()
r = b.session(script)
b.press = real_press
print('session2 r', hex(r) if r is not None else None, 'problems', b.problems[:3])
print('snapshots keys', sorted(snapshots))
print('sunset tables t0[:3]', (snapshots.get('sunset', {}) and [b.imp_table(0, 0, )] if False else None))
# посмотрим фактические таблицы в снимках через imp_table-подобное чтение
def snap_tables(name):
    keep, b.imp = b.imp, snapshots.get(name, {})
    try:
        return b.imp_table(0, 0)[:3]
    finally:
        b.imp = keep
for k in ('sunset', 'converted', 'saved', 'off', 'mylook', 'nlog', 'bypc', 'bound'):
    print(k, snap_tables(k))
PYEOF