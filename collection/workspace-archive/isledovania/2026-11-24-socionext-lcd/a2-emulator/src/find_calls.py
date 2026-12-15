#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""find_calls.py — найти в образе EG (Thumb-2) все команды BL/BLX с заданной целью и показать контекст.

Зачем: для модели кодера 0x24070000 нужно знать протокол УПРАВЛЕНИЯ драйвера Z50 (какие смещения
регистров и с какими значениями пишет драйвер H.264, какие биты статуса опрашивает). Аксессоры
регистрового блока — 0x102bed04 (запись) и 0x102bed0a (чтение), база 0x24070000 из литерала
0x102bee28 (emulator/OPEN-GATE-REAL-RESOLUTION-RU.md:19-24; encoder_geometry_lab.py:18-26).

Как: чистая арифметика на numpy по всем полусловам образа (без дизассемблера всего образа),
затем capstone только для нескольких десятков строк контекста у каждого вызова. Ничего не пишет
в чужие папки.

  python -I find_calls.py --image <EG.bin> --base 0x10020000 --target 0x102bed04,0x102bed0a --before 16 --after 2
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def scan_bl(half, base):
    """Возвращает (индексы, цели) всех BL (Thumb-2) в массиве полуслов.

    BL: h1 = 11110 S imm10 ; h2 = 11 J1 1 J2 imm11 (bit 12 = 1 отличает BL от BLX).
    I1 = !(J1 ^ S), I2 = !(J2 ^ S); imm = S:I1:I2:imm10:imm11:0 (знаковое); цель = адрес(h1) + 4 + imm.
    """
    h1 = half[:-1].astype(np.int64)
    h2 = half[1:].astype(np.int64)
    sel = ((h1 & 0xF800) == 0xF000) & ((h2 & 0xD000) == 0xD000)   # BL; 0xC000 было бы BLX
    idx = np.nonzero(sel)[0]
    a1, a2 = h1[idx], h2[idx]
    s = (a1 >> 10) & 1
    j1 = (a2 >> 13) & 1
    j2 = (a2 >> 11) & 1
    i1 = 1 - (j1 ^ s)
    i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((a1 & 0x3FF) << 12) | ((a2 & 0x7FF) << 1)
    imm = np.where(imm & 0x1000000, imm - 0x2000000, imm)         # знаковое 25-битное
    targets = base + 2 * idx + 4 + imm
    return idx, targets


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--image', required=True)
    ap.add_argument('--base', type=lambda s: int(s, 0), default=0x10020000)
    ap.add_argument('--target', required=True, help='адреса через запятую (Thumb-бит = 1)')
    ap.add_argument('--before', type=int, default=16, help='полуслов контекста до вызова')
    ap.add_argument('--after', type=int, default=2)
    ap.add_argument('--limit', type=int, default=60)
    ap.add_argument('--lo', type=lambda s: int(s, 0), default=0x10020000, help='нижняя граница кода')
    ap.add_argument('--hi', type=lambda s: int(s, 0), default=0x10560000, help='верхняя граница кода')
    ap.add_argument('--disasm', action='store_true')
    a = ap.parse_args()

    data = Path(a.image).read_bytes()
    half = np.frombuffer(data[:len(data) // 2 * 2], dtype='<u2')
    idx, targets = scan_bl(half, a.base)
    want = [int(t, 0) for t in a.target.split(',')]
    want_set = set(want) | {t | 1 for t in want}
    lo_i = max(0, (a.lo - a.base) // 2)
    hi_i = min(len(half), (a.hi - a.base) // 2)
    hits = [(int(i), int(t)) for i, t in zip(idx, targets) if int(t) in want_set and lo_i <= i < hi_i]
    out = dict(image=str(Path(a.image)), base=hex(a.base), targets=[hex(t) for t in want], calls=len(hits), sites=[])
    md = None
    if a.disasm:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    for i, t in hits[:a.limit]:
        addr = a.base + 2 * i
        site = dict(call=hex(addr), target=hex(t))
        if md is not None:
            start = max(0, i - a.before) * 2
            code = data[start:(i + 1 + a.after) * 2]
            site['context'] = ['%08x  %s %s' % (ins.address, ins.mnemonic, ins.op_str)
                               for ins in md.disasm(code, a.base + start)]
        out['sites'].append(site)
    out['truncated'] = len(hits) > a.limit
    print(json.dumps(out, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
