#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_bind.py: хук записи на bind[]/name[] резидентного блока — кто пишет фантома."""
import struct, sys
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = Path(r'Z:\proshivka\mv10\apps\lutlab')
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location('df', HERE / 'test_lutlab2_v28.py')
t28 = importlib.util.module_from_spec(spec)
sys.argv = ['df']
spec.loader.exec_module(t28)
b = t28.Bench()
names = list(t28.make_luts.looks())
STOCK = t28.make_luts.STOCK
PC2 = [v * 85 // 100 for v in STOCK]
PC3 = [v * 70 // 100 for v in STOCK]
LUTP = 'A:' + chr(92) + 'LUT' + chr(92)

# session 1 (install) — блок появляется
b.firmware_colour(); b.imp.clear(); b.firmware_load()
b.session(['DOWN'] * 1 + ['OK', 'MENU'])
block = b.word(t28.CELL + 4)
BIND_LO, BIND_HI = block + 0x50, block + 0xb0          # bind[8] по 12 Б
NAME_LO, NAME_HI = block + 0xb0, block + 0x1ac         # name[9] по 28 Б
print('block %#x binds %#x..%#x names %#x..%#x' % (block, BIND_LO, BIND_HI, NAME_LO, NAME_HI))

log = []
def on_w(mu, access, address, size, value, ud):
    pc = mu.reg_read(UC_ARM_REG_PC) - t28.APP
    log.append((address - block, size, value & 0xffffffff, pc))
h = b.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=BIND_LO, end=NAME_HI)

def dump_binds(tag):
    out = []
    for i in range(8):
        sig = struct.unpack('<4H', b.read(block + 0x50 + i * 12, 8))
        used = b.word(block + 0x50 + i * 12 + 8)
        nm = b.read(block + 0xb0 + (i + 1) * 28, 28).split(b'\0')[0].decode('ascii', 'replace')
        if used or nm:
            out.append('bind%d[%s] name[%d]=%r' % (i + 1, ','.join('%x' % s for s in sig), i + 1, nm))
    print(tag, ' | '.join(out) if out else '(binds empty)')

# session 2
cubes = sorted(n[len(LUTP):] for n in b.files if n.endswith(('.CUB', '.CUBE')) and len(n) < 35)
nb = len(names) + 1
shown = sorted(cubes + ['MYLOOK.NKC'])
first_file = 4 + nb
index = {n: 4 + i for i, n in enumerate(sorted(set(names)) + ['HASSEY'])}
index.update({n: first_file + i for i, n in enumerate(shown)})
total = (first_file + len(shown) + 5 + 3) + 8 + 2
at = [3]
def go(to):
    steps = (to - at[0]) % total
    at[0] = to
    return ['DOWN'] * steps if steps <= total // 2 else ['UP'] * (total - steps)
convert = first_file + len(shown) + 1
save = convert + 1
window = save + 2
script = go(index['SUNSET.CUBE']) + ['OK'] + go(convert) + ['OK'] + go(save) + ['OK'] + go(3) + ['OK']
script += go(index['MYLOOK.NKC']) + ['OK'] + go(index['NLOG']) + ['OK'] + go(0) + ['OK']
script += go(index['LOG8']) + ['OK'] + go(window) + ['OK'] + ['MENU']
n0 = len(log)
r = b.session(script)
print('s2 r=%s new-writes=%d' % (hex(r) if r is not None else None, len(log) - n0))
dump_binds('after s2:')
for w in log[n0:]:
    print('  w %#05x sz=%d val=%#010x pc=%#x' % (w[0], w[1], w[2], w[3]))

# session 3
b.picture_control(PC2); b.firmware_load()
at[0] = 3
n0 = len(log)
r = b.session(go(index['NLOG']) + ['OK', 'MENU'])
print('s3 r=%s new-writes=%d' % (hex(r) if r is not None else None, len(log) - n0))
dump_binds('after s3:')
uses = [w for w in log[n0:] if w[0] < BIND_HI - block]
for w in uses[:16]:
    print('  %#05x sz=%d val=%#010x pc=%#x' % (w[0], w[1], w[2], w[3]))

# session 3b
b.picture_control(PC3); b.firmware_load()
at[0] = 3
n0 = len(log)
r = b.session(go(index['MYLOOK.NKC']) + ['OK', 'MENU'])
print('s3b r=%s new-writes=%d' % (hex(r) if r is not None else None, len(log) - n0))
dump_binds('after s3b:')
uses = [w for w in log[n0:] if w[0] < BIND_HI - block]
print('bind-struct writes:')
for w in uses[:32]:
    print('  %#05x sz=%d val=%#010x pc=%#x' % (w[0], w[1], w[2], w[3]))
nmw = [w for w in log[n0:] if NAME_LO - block <= w[0] < NAME_HI - block and w[2] != 0]
print('non-zero name writes (slot-off, pc):', [(hex(w[0] - (NAME_LO - block)), hex(w[3])) for w in nmw[:16]])
print('problems:', b.problems[:3])
