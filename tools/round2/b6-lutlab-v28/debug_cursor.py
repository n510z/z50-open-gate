#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_cursor.py v2: полный прогон main() с печатью курсора приложения на границах сессий."""
import struct, sys
from pathlib import Path
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = Path(r'Z:\proshivka\mv10\apps\lutlab')
sys.path.insert(0, str(HERE))
import importlib.util
spec = importlib.util.spec_from_file_location('dv', HERE / 'test_lutlab2_v28.py')
t28 = importlib.util.module_from_spec(spec)
sys.argv = ['dv']
spec.loader.exec_module(t28)

state = {'cur': None}
_orig_init = t28.Bench.__init__

def dbg_init(self, *a, **kw):
    _orig_init(self, *a, **kw)
    def on_cur(mu, access, address, size, value, ud):
        state['cur'] = value & 0xffffffff
    self.mu.hook_add(UC_HOOK_MEM_WRITE, on_cur, begin=0xC7000900, end=0xC7000903)

t28.Bench.__init__ = dbg_init
_orig_session = t28.Bench.session

def dbg_session(self, script, stop_at_end=False):
    r = _orig_session(self, script, stop_at_end)
    print('  [cursor after session] = %s' % (state['cur'],))
    return r

t28.Bench.session = dbg_session

# запускаем полный main() — печать проверок идёт как обычно; нас интересуют [cursor after session]
t28.main()
