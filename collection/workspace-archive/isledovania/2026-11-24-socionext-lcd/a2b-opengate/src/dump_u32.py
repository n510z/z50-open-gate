# -*- coding: utf-8 -*-
"""dump_u32.py - печать u32-слов образа по адресу (только чтение).
python -I dump_u32.py <bin> <hex_va> <count_u32> [per_row]"""
import struct, sys
BASE = 0x10020000
buf = open(sys.argv[1], 'rb').read()
va = int(sys.argv[2], 16); n = int(sys.argv[3]); per = int(sys.argv[4]) if len(sys.argv) > 4 else 4
o = va - BASE
for i in range(0, n, per):
    vals = struct.unpack_from('<%dI' % min(per, n - i), buf, o + i * 4)
    print('%08X: %s' % (va + i * 4, ' '.join('%10d' % v for v in vals)))
