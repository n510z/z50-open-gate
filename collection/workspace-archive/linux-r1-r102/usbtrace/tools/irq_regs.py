"""List calls of 0x101aeea6 (register IRQ handler?) with r0 = number and r1 = handler, WI image."""
import struct
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
src = Path(r'Z:\proshivka\линукс\usbtrace\reference\EG1630WI.BIN').read_bytes()
BASE = 0x10020000
END = 0x10560000
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
TARGETS = {0x101aeea6: 'irq_reg', 0x101ab994: 'irq_en', 0x101bbfb4: 'dev_get', 0x101bbf9e: 'dev_reg'}
hw = struct.unpack_from(f'<{(END - BASE) // 2}H', src, 0)
sites = []
for i in range(len(hw) - 1):
    a, b = hw[i], hw[i + 1]
    if (a & 0xF800) != 0xF000 or (b & 0xD000) not in (0xD000, 0x9000):
        continue
    s = (a >> 10) & 1
    j1, j2 = (b >> 13) & 1, (b >> 11) & 1
    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((a & 0x3FF) << 12) | ((b & 0x7FF) << 1)
    off -= s << 25
    t = BASE + 2 * i + 4 + off
    if t in TARGETS:
        sites.append((BASE + 2 * i, TARGETS[t]))
for site, name in sites:
    if name != 'irq_reg':
        continue
    r0 = r1 = None
    for ins in cs.disasm(src[site - 16 - BASE:site - BASE], site - 16):
        ops = ins.op_str
        if ops.startswith('r0, #') and ins.mnemonic in ('movs', 'movw', 'mov.w', 'mov'):
            r0 = int(ops.split('#')[1], 0)
        if ins.mnemonic.startswith('ldr') and ops.startswith('r1, [pc'):
            o = int(ops.split('#')[-1].rstrip(']'), 0)
            r1 = struct.unpack_from('<I', src, ((ins.address + 4) & ~3) + o - BASE)[0]
    print(f'{site:#x} irq={r0} handler={r1:#x}' if r1 else f'{site:#x} irq={r0} handler=?')
