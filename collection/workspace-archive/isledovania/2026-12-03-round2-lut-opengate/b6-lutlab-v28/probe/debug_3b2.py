#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_3b2.py: как debug_3b, плюс хук курсора (0xC7000900) на каждое нажатие и дамп CFG-строк."""
import sys, io, struct, contextlib
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)

RUNS = (('28', 'test_lutlab2.py', HERE / 'lutlab_probe28.nka', '3b2_28.txt'),
        ('v28', 'test_lutlab2_v28.py', HERE / 'lutlab_probe_v28.nka', '3b2_v28.txt'))

for tag, test_name, nka, out_name in RUNS:
    box = {'b': None, 'cur': None, 'trace': []}
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent))
    import importlib.util
    spec = importlib.util.spec_from_file_location('d3b2_' + tag, 'Z:\\proshivka\\mv10\\apps\\lutlab\\' + test_name)
    mod = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    sys.argv = ['d3b2_' + tag]
    buf = io.StringIO()

    class Stop3b(io.StringIO):
        def write(self, s):
            buf.write(s)
            if 'session 3b' in s:
                raise SystemExit(0)
            return len(s)

    try:
        with contextlib.redirect_stdout(Stop3b()):
            spec.loader.exec_module(mod)
            _orig_init = mod.Bench.__init__

            def _capt(self, *a, _o=_orig_init, _b=box, **kw):
                _o(self, *a, **kw)
                _b['b'] = self
                mu = self.mu

                def on_cur(_mu, access, address, size, value, ud):
                    _b['cur'] = value & 0xffffffff
                mu.hook_add(UC_HOOK_MEM_WRITE, on_cur, begin=0xC7000900, end=0xC7000903)
                mu.ctl_flush_tb()

            mod.Bench.__init__ = _capt
            _orig_press = mod.Bench.press

            def _press(self, item, *a, _o=_orig_press, _b=box, **kw):
                r = _o(self, item, *a, **kw)
                _b['trace'].append('%s cur=%s' % (item, _b['cur']))
                return r

            mod.Bench.press = _press
            mod.NKA_PATH = str(nka)
            try:
                mod.main()
            except SystemExit:
                pass
    finally:
        sys.argv = old_argv
    b = box['b']
    with open(OUT / out_name, 'w', encoding='utf-8') as f:
        f.write('=== cursor trace (per press; the tail) ===\n')
        f.write('\n'.join(box['trace'][-90:]) + '\n')
        if b is not None:
            cfg = b.files.get('A:\\LUT\\LUTLAB.CFG', b'')
            f.write('=== CFG %d bytes: printable strings ===\n' % len(cfg))
            cur = bytearray()
            for byte in cfg:
                if 0x20 <= byte < 0x7f:
                    cur.append(byte)
                else:
                    if len(cur) >= 3:
                        f.write(cur.decode() + '\n')
                    cur = bytearray()
            jrn = b.files.get('A:\\LUTLAB.TXT', b'')
            f.write('=== journal tail ===\n')
            f.write(jrn.decode('latin-1')[-6000:])
    print(tag, ': done, trace rows', len(box['trace']))
