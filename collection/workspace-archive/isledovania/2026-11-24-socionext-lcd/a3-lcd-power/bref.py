#!/usr/bin/env python3
"""All short (16-bit) B/Bcc/BL/BLX and long branch references to targets in the EG image.
Usage: python -I bref.py TARGET [TARGET ...]   (hex VA; matches target and target|1)
Prints site, kind, owning decompiled file. Complements relib.callers (long branches only)."""
import sys, struct
sys.path.insert(0, r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a3-lcd-power')
import relib

src, base = relib.load('eg')
targets = {int(a, 16) & ~1 for a in sys.argv[1:]}
n = len(src) // 2
hw = struct.unpack_from(f'<{n}H', src, 0)
hits = []
for i in range(n - 1):
    h = hw[i]
    pc = base + 2 * i
    t = None
    kind = None
    if (h & 0xF800) == 0xE000:            # B T2
        off = h & 0x7FF
        if off & 0x400:
            off -= 0x800
        t, kind = pc + 4 + 2 * off, 'b'
    elif (h & 0xF000) == 0xD000:          # B T1 cond
        off = h & 0xFF
        if off & 0x80:
            off -= 0x100
        t, kind = pc + 4 + 2 * off, 'bcc'
    elif (h & 0xF800) == 0xF000 and (hw[i + 1] & 0xD000) == 0xD000:   # BL
        t, kind = None, None
        for s, k, tt in ((pc, 'bl', 0),):
            pass
        # decode BL
        s_ = (h >> 10) & 1
        j1 = (hw[i + 1] >> 13) & 1
        j2 = (hw[i + 1] >> 11) & 1
        off = (s_ << 24) | ((1 - (j1 ^ s_)) << 23) | ((1 - (j2 ^ s_)) << 22) | ((h & 0x3FF) << 12) | ((hw[i + 1] & 0x7FF) << 1)
        off -= s_ << 25
        t, kind = pc + 4 + off, 'bl'
    elif (h & 0xF800) == 0xF000 and (hw[i + 1] & 0xD000) == 0xC000:   # BLX
        s_ = (h >> 10) & 1
        j1 = (hw[i + 1] >> 13) & 1
        j2 = (hw[i + 1] >> 11) & 1
        off = (s_ << 24) | ((1 - (j1 ^ s_)) << 23) | ((1 - (j2 ^ s_)) << 22) | ((h & 0x3FF) << 12) | ((hw[i + 1] & 0x7FF) << 2)
        off -= s_ << 25
        t, kind = (pc + 4 + off) & ~3, 'blx'
    elif (h & 0xF800) == 0xF000 and (hw[i + 1] & 0xD000) == 0x9000:   # B.W / Bcc.W
        s_ = (h >> 10) & 1
        j1 = (hw[i + 1] >> 13) & 1
        j2 = (hw[i + 1] >> 11) & 1
        off = (s_ << 24) | ((1 - (j1 ^ s_)) << 23) | ((1 - (j2 ^ s_)) << 22) | ((h & 0x3FF) << 12) | ((hw[i + 1] & 0x7FF) << 1)
        off -= s_ << 25
        t, kind = pc + 4 + off, ('b.w' if (hw[i + 1] & 0x8000) else 'bcc.w')
    if t is not None and t in targets:
        p = relib.deco_path(pc)
        hits.append((t, pc, kind, p.name if p else '?'))
for t in sorted(targets):
    hs = [x for x in hits if x[0] == t]
    print(f'{t:#x}: {len(hs)} refs: ' + '  '.join(f'{pc:#x}:{k}[{f}]' for _, pc, k, f in hs[:40]))
