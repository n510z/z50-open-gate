#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_r5.py: полный прогон v28 на пробнике с трассой курсора до/после каждого нажатия.
Выход: out/r5_trace.txt (трасса + проверки) и out/r5_full.txt (весь stdout)."""
import sys, io, contextlib
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)

box = {'cur': None, 'trace': [], 'sessions': 0}
lines = []

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import importlib.util
spec = importlib.util.spec_from_file_location('r5', 'Z:\\proshivka\\mv10\\apps\\lutlab\\test_lutlab2_v28.py')
mod = importlib.util.module_from_spec(spec)
old_argv = sys.argv
sys.argv = ['r5']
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

            def on_cur(_mu, access, address, size, value, ud):
                box['cur'] = value & 0xffffffff
            mu.hook_add(UC_HOOK_MEM_WRITE, on_cur, begin=0xC7000900, end=0xC7000903)
            mu.ctl_flush_tb()

        mod.Bench.__init__ = _capt
        _orig_press = mod.Bench.press

        def _press(self, item, *a, _o=_orig_press, **kw):
            pre = box['cur']
            r = _o(self, item, *a, **kw)
            box['trace'].append('%-14s pre=%-4s post=%s' % (str(item), pre, box['cur']))
            return r

        mod.Bench.press = _press
        _orig_session = mod.Bench.session

        def _sess(self, script, *a, _o=_orig_session, **kw):
            box['sessions'] += 1
            n = box['sessions']
            items = [str(x) for x in (script if isinstance(script, list) else [script])]
            box['trace'].append('=== SESSION %d START script[%d]: %s' % (n, len(items), ' '.join(items[:60])))
            r = _o(self, script, *a, **kw)
            box['trace'].append('=== SESSION %d END cur=%s r=%s' % (n, box['cur'], hex(r) if isinstance(r, int) else r))
            return r

        mod.Bench.session = _sess
        mod.NKA_PATH = str(HERE / 'lutlab_probe_v28.nka')
        mod.main()
finally:
    sys.argv = old_argv

(OUT / 'r5_trace.txt').write_text('\n'.join(box['trace']), encoding='utf-8')
(OUT / 'r5_full.txt').write_text(buf.getvalue(), encoding='utf-8')
n_pass = sum(1 for l in lines if l.startswith('PASS '))
n_fail = sum(1 for l in lines if l.startswith('FAIL '))
print('sessions', box['sessions'], 'PASS', n_pass, 'FAIL', n_fail)
