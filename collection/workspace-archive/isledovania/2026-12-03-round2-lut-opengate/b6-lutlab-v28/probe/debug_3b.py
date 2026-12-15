#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_3b.py: прогон main() каждого стенда до проверки session 3b, затем дамп журнала и карты."""
import sys, io, contextlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)

RUNS = (('28', 'test_lutlab2.py', HERE / 'lutlab_probe28.nka', '3b_28.txt'),
        ('v28', 'test_lutlab2_v28.py', HERE / 'lutlab_probe_v28.nka', '3b_v28.txt'))

for tag, test_name, nka, out_name in RUNS:
    box = {}
    lines = []
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent))
    import importlib.util
    spec = importlib.util.spec_from_file_location('d3b_' + tag, 'Z:\\proshivka\\mv10\\apps\\lutlab\\' + test_name)
    mod = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    sys.argv = ['d3b_' + tag]
    buf = io.StringIO()

    class Stop3b(io.StringIO):
        def write(self, s):
            buf.write(s)
            if 'session 3b' in s:
                lines.append(s.strip())
                raise SystemExit(0)
            return len(s)

    try:
        with contextlib.redirect_stdout(Stop3b()):
            spec.loader.exec_module(mod)
            _orig_init = mod.Bench.__init__

            def _capt(self, *a, _o=_orig_init, _b=box, **kw):
                _o(self, *a, **kw)
                _b['b'] = self

            mod.Bench.__init__ = _capt
            mod.NKA_PATH = str(nka)
            try:
                mod.main()
            except SystemExit:
                pass
    finally:
        sys.argv = old_argv
    b = box.get('b')
    with open(OUT / out_name, 'w', encoding='utf-8') as f:
        f.write('=== checks ===\n' + '\n'.join(lines) + '\n')
        if b is not None:
            f.write('=== card (sorted) ===\n')
            for k in sorted(b.files):
                f.write(k + ' ' + str(len(b.files[k])) + '\n')
            jrn = b.files.get('A:\\LUTLAB.TXT', b'')
            f.write('=== journal (A:\\LUTLAB.TXT, tail) ===\n')
            f.write(jrn.decode('latin-1')[-9000:])
    print(tag, ': done, checks', len(lines))
