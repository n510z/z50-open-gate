"""Dump u32 words of EG1630WI.BIN. Usage: egwords.py addr[:count] ..."""
import sys, struct
from pathlib import Path
src = Path('Z:/proshivka/\u043b\u0438\u043d\u0443\u043a\u0441/usbtrace/reference/EG1630WI.BIN').read_bytes()
BASE = 0x10020000
for spec in sys.argv[1:]:
    a, _, n = spec.partition(':')
    a = int(a, 16); n = int(n or '8', 0)
    w = struct.unpack_from(f'<{n}I', src, a - BASE)
    for i in range(0, n, 8):
        print(f'{a + 4 * i:#010x}: ' + ' '.join(f'{x:08x}' for x in w[i:i + 8]))
