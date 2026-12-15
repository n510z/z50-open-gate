"""Device ids passed to 0x101bbfb4 / 0x101bbf9e (r0), with the calling site; filter by id or region."""
import struct
import sys
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
src = Path(r'Z:\proshivka\линукс\usbtrace\reference\EG1630WI.BIN').read_bytes()
BASE, END = 0x10020000, 0x10560000
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
want = {int(x, 16) for x in sys.argv[1:]}
hw = struct.unpack_from(f'<{(END - BASE) // 2}H', src, 0)
for i in range(len(hw) - 1):
    a, b = hw[i], hw[i + 1]
    if (a & 0xF800) != 0xF000 or (b & 0xD000) not in (0xD000, 0x9000):
        continue
    s = (a >> 10) & 1
    j1, j2 = (b >> 13) & 1, (b >> 11) & 1
    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((a & 0x3FF) << 12) | ((b & 0x7FF) << 1)
    off -= s << 25
    site = BASE + 2 * i
    t = site + 4 + off
    if t not in (0x101bbfb4, 0x101bbf9e):
        continue
    r0 = None
    for ins in cs.disasm(src[site - 12 - BASE:site - BASE], site - 12):
        if ins.op_str.startswith('r0, #') and ins.mnemonic in ('movs', 'movw', 'mov.w', 'mov'):
            r0 = int(ins.op_str.split('#')[1], 0)
    if r0 in want or (0x10360000 <= site < 0x10370000):
        print(f'{site:#x} {"get" if t == 0x101bbfb4 else "reg"} id={r0 if r0 is None else hex(r0)}')
