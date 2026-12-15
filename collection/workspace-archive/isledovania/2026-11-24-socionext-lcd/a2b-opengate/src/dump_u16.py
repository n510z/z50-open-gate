# -*- coding: utf-8 -*-
"""dump_u16.py - печать u16-слов образа по адресу (только чтение).
python -I dump_u16.py <bin> <hex_va> <count_u16> [per_row]"""
import struct, sys
BASE = 0x10020000
buf = open(sys.argv[1], 'rb').read()
va = int(sys.argv[2], 16); n = int(sys.argv[3]); per = int(sys.argv[4]) if len(sys.argv) > 4 else 8
o = va - BASE
for i in range(0, n, per):
    vals = struct.unpack_from('<%dH' % min(per, n - i), buf, o + i * 2)
    print('%08X: %s' % (va + i * 2, ' '.join('%6d' % v for v in vals)))
