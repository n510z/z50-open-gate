#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_c1.py: полный прогон v28 с хуком записи на флаг/запись ячейки C-1 (0xc292f238, 0x58 байт):
кто (PC) ставит флаг, когда (номер сессии), значение. Плюс дамп записи до/после ADD LUTS."""
import sys, io, struct, contextlib
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)

C1 = 0xc292e418 + 0x1c * 0x58          # flag of the cell C-1
box = {'sessions': 0, 'writes': [], 'last': None}
lines = []

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import importlib.util
spec = importlib.util.spec_from_file_location('c1', 'Z:\\proshivka\\mv10\\apps\\lutlab\\test_lutlab2_v28.py')
mod = importlib.util.module_from_spec(spec)
old_argv = sys.argv
sys.argv = ['c1']
buf = io.StringIO()

class Tee(io.StringIO):
    def write(self, s):
        buf.write(s)
        lines.append(s)
        return len(s)

try:
    with contextlib.redirect_stdout(Tee()):
        spec.loader.exec_module(mod)
        _orig_init = mod.Bench.__init__

        def _capt(self, *a, _o=_orig_init, **kw):
            _o(self, *a, **kw)
            box['b'] = self
            mu = self.mu

            def on_c1(_mu, access, address, size, value, ud):
                pc = _mu.reg_read(UC_ARM_REG_PC)
                box['writes'].append('S%-3d pc=%#x size=%d value=%#x' %
                                     (box['sessions'], pc, size, value & 0xffffffff))
            mu.hook_add(UC_HOOK_MEM_WRITE, on_c1, begin=C1, end=C1 + 3)
            mu.ctl_flush_tb()

        mod.Bench.__init__ = _capt
        _orig_press = mod.Bench.press

        def _press(self, item, *a, _o=_orig_press, **kw):
            r = _o(self, item, *a, **kw)
            box['last'] = str(item)
            return r

        mod.Bench.press = _press
        _orig_session = mod.Bench.session

        def _sess(self, script, *a, _o=_orig_session, **kw):
            box['sessions'] += 1
            n = box['sessions']
            it = [str(x) for x in (script if isinstance(script, list) else [script])]
            head = it[0] if it else ''
            box['writes'].append('=== SESSION %d START (%d items, first=%s)' % (n, len(it), head))
            r = _o(self, script, *a, **kw)
            return r

        mod.Bench.session = _sess
        mod.NKA_PATH = str(HERE / 'lutlab_probe_v28.nka')
        mod.main()
finally:
    sys.argv = old_argv

b = box['b']
with open(OUT / 'c1_trace.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(box['writes']))
    if b is not None:
        f.write('\n=== C-1 entry after the run ===\n')
        e = b.read(0xc292e418 + 0x1c * 0x58, 0x58)
        f.write('flag=%d name=%r\n' % (struct.unpack_from('<I', e, 0)[0], e[4:24].rstrip(b'\0')))
n_pass = sum(1 for l in lines if l.startswith('PASS '))
n_fail = sum(1 for l in lines if l.startswith('FAIL '))
print('C1 writes', len(box['writes']), 'PASS', n_pass, 'FAIL', n_fail)
