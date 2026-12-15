"""Thumb BL/BLX/B.W callers and literal pointers for the USBTRACE1 hook functions (WI image)."""
import struct, sys
from pathlib import Path
src = Path(r'Z:\proshivka\линукс\usbtrace\reference\EG1630WI.BIN').read_bytes()
BASE = 0x10020000
TARGETS = {0x10053884: 'boot_clocks', 0x101d9250: 'clr_req', 0x101d9288: 'set_req', 0x101d95d2: 'rampd',
           0x103697ca: 'usb_phy_reset', 0x10369884: 'usb_evt_fn?'}
end = 0x10560000 - BASE
hits = {t: [] for t in TARGETS}
hw = struct.unpack_from(f'<{end // 2}H', src, 0)
for i in range(len(hw) - 1):
    a, b = hw[i], hw[i + 1]
    if (a & 0xF800) != 0xF000:
        continue
    kind = b & 0xD000
    if kind not in (0xD000, 0xC000, 0x9000):
        continue
    s = (a >> 10) & 1
    imm10 = a & 0x3FF
    j1 = (b >> 13) & 1; j2 = (b >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm11 = b & 0x7FF
    off = (s << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | (imm11 << 1)
    if s:
        off -= 1 << 25
    pc = BASE + 2 * i + 4
    t = pc + off
    if kind == 0xC000:
        t &= ~3
    if t in hits:
        hits[t].append((hex(BASE + 2 * i), {0xD000: 'bl', 0xC000: 'blx', 0x9000: 'b.w'}[kind]))
for t, name in TARGETS.items():
    lits = [hex(BASE + o) for o in range(0, len(src) - 4, 4) if struct.unpack_from('<I', src, o)[0] in (t | 1, t)]
    print(name, hex(t), 'calls:', len(hits[t]), hits[t][:25], 'literals:', lits[:10])
