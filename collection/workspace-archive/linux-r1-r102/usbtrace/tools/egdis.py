"""Thumb disassembly of EG1630WI.BIN (base 0x10020000). Usage: dis.py lo:hi [lo:hi ...]"""
import sys, struct
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
src = Path('Z:/proshivka/\u043b\u0438\u043d\u0443\u043a\u0441/usbtrace/reference/EG1630WI.BIN').read_bytes()
BASE = 0x10020000
cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
for spec in sys.argv[1:]:
    lo, hi = (int(x, 16) for x in spec.split(':'))
    print(f'==== {lo:#x}..{hi:#x}')
    for i in cs.disasm(src[lo - BASE:hi - BASE], lo):
        extra = ''
        if i.mnemonic.startswith('ldr') and '[pc, #' in i.op_str:
            off = int(i.op_str.split('#')[-1].rstrip(']'), 0)
            a = ((i.address + 4) & ~3) + off
            extra = f'   ; ={struct.unpack_from("<I", src, a - BASE)[0]:#010x}'
        print(f'{i.address:#x}: {i.bytes.hex():<10} {i.mnemonic} {i.op_str}{extra}')
