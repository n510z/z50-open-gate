#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""debug_entries.py: полный прогон main() обоих стендов на пробниках с ENT-дампом.
Выход: out/entries_28.txt, out/entries_v28.txt (строки ENT по сессиям)."""
import sys, io, contextlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'out'
OUT.mkdir(exist_ok=True)

RUNS = (('28', 'test_lutlab2.py', HERE / 'lutlab_probe28.nka', 'entries_28.txt'),
        ('v28', 'test_lutlab2_v28.py', HERE / 'lutlab_probe_v28.nka', 'entries_v28.txt'))

for tag, test_name, nka, out_name in RUNS:
    bench_box = {}
    _orig_bench_init = None
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent))
    import importlib.util
    mod_path = str(HERE.parent.parent.parent.parent)  # unused
    import importlib
    spec = importlib.util.spec_from_file_location('ent_' + tag, 'Z:\\proshivka\\mv10\\apps\\lutlab\\' + test_name)
    mod = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    sys.argv = ['ent_' + tag]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            spec.loader.exec_module(mod)
            _orig_bench_init = mod.Bench.__init__

            def _capt_init(self, *a, _o=mod.Bench.__init__, _b=bench_box, **kw):
                _o(self, *a, **kw)
                _b['b'] = self

            mod.Bench.__init__ = _capt_init
            mod.NKA_PATH = str(nka)
            mod.main()
    finally:
        sys.argv = old_argv
    jrn = bench_box.get('b')
    if jrn is not None:
        data = jrn.files.get('A:\\LUTLAB.TXT', b'')
        (OUT / ('journal_' + out_name)).write_text(data.decode('latin-1'), encoding='utf-8')
        print(tag, ': journal', len(data), 'bytes')
    text = buf.getvalue()
    (OUT / out_name).write_text(text, encoding='utf-8')
    ents = [l for l in text.splitlines() if l.startswith('  ENT ') or 'ENT ' in l]
    with open(OUT / ('ent_only_' + out_name), 'w', encoding='utf-8') as f:
        f.write('\n'.join(ents))
    print(tag, ': log', len(text.splitlines()), 'lines, ENT rows', len(ents))
