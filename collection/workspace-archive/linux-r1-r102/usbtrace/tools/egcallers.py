"""Thumb BL/BLX/B.W callers + literal pointers of targets in EG1630WI.BIN. Usage: egcallers.py addr ..."""
import struct, sys
from pathlib import Path
src = Path('Z:/proshivka/\u043b\u0438\u043d\u0443\u043a\u0441/usbtrace/reference/EG1630WI.BIN').read_bytes()
BASE = 0x10020000
targets = [int(a, 16) for a in sys.argv[1:]]
hits = {t: [] for t in targets}
end = min(len(src), 0x10700000 - BASE)
hw = struct.unpack_from(f'<{end // 2}H', src, 0)
for i in range(len(hw) - 1):
    a, b = hw[i], hw[i + 1]
    if (a & 0xF800) != 0xF000:
        continue
    kind = b & 0xD000
    if kind not in (0xD000, 0xC000, 0x9000):
        continue
    s = (a >> 10) & 1
    j1 = (b >> 13) & 1; j2 = (b >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    off = (s << 24) | (i1 << 23) | (i2 << 22) | ((a & 0x3FF) << 12) | ((b & 0x7FF) << 1)
    if s:
        off -= 1 << 25
    t = BASE + 2 * i + 4 + off
    if kind == 0xC000:
        t &= ~3
    if t in hits:
        hits[t].append(f'{BASE + 2 * i:#x}:{ {0xD000: "bl", 0xC000: "blx", 0x9000: "b.w"}[kind]}')
words = struct.unpack_from(f'<{len(src) // 4}I', src, 0)
for t in targets:
    lits = [hex(BASE + 4 * k) for k, w in enumerate(words) if w in (t, t | 1)]
    print(f'{t:#x} calls {len(hits[t])}: {" ".join(hits[t][:40])}  literals: {" ".join(lits[:12])}')
