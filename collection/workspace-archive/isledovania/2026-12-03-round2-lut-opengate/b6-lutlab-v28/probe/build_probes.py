#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_probes.py: собирает probe28.nka и probe_v28.nka (диагностические копии с записью курсора)."""
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r'Z:/proshivka/emulator/tools')
import build_nka
from pathlib import Path
HERE = Path(__file__).resolve().parent
build_nka.CFLAGS = build_nka.CFLAGS + ['-I' + str(HERE)]

HERE = Path(__file__).resolve().parent
build_nka.APPS['lutlab_probe28'] = ([HERE / 'lutlab_probe28.c'], 'lutlab_main', 'LUTLAB')
build_nka.APPS['lutlab_probe_v28'] = ([HERE / 'lutlab_probe_v28.c'], 'lutlab_main', 'LUTLAB')
for name in ('lutlab_probe28', 'lutlab_probe_v28'):
    data, info = build_nka.build_app(name)
    out = HERE / (name + '.nka')
    out.write_bytes(data)
    print(name, len(data), 'bytes, image', info['image'], 'bss', info['bss'], 'reloc', info['relocations'])
