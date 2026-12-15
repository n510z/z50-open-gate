"""Code that loads a literal in [lo, hi] (Thumb ldr rX,[pc,#]) in the WI image; prints site, register, value and
the next 6 instructions. Usage: lit_users.py lo hi"""
import struct
import sys
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
src = Path(r'Z:\proshivka\линукс\usbtrace\reference\EG1630WI.BIN').read_bytes()
BASE, END = 0x10020000, 0x10560000
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
lits = {BASE + o for o in range(0, END - BASE, 4) if lo <= struct.unpack_from('<I', src, o)[0] <= hi}
for o in range(0, END - BASE - 4, 2):
    hw = struct.unpack_from('<H', src, o)[0]
    pc = BASE + o
    if (hw & 0xF800) == 0x4800:                       # ldr rt, [pc, #imm8*4]
        a = ((pc + 4) & ~3) + (hw & 0xFF) * 4
        rt = (hw >> 8) & 7
    elif hw == 0xF8DF:                                 # ldr.w rt, [pc, #imm12]
        hw2 = struct.unpack_from('<H', src, o + 2)[0]
        a = ((pc + 4) & ~3) + (hw2 & 0xFFF)
        rt = hw2 >> 12
    else:
        continue
    if a in lits:
        v = struct.unpack_from('<I', src, a - BASE)[0]
        nxt = ' ; '.join(f'{i.mnemonic} {i.op_str}' for i in list(cs.disasm(src[o:o + 28], pc))[1:7])
        print(f'{pc:#x} r{rt}={v:#x} | {nxt}')
