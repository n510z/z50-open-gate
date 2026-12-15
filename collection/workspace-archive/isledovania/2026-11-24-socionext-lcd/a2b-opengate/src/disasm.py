# -*- coding: utf-8 -*-
"""disasm.py - линейный листинг Thumb-кода образа (capstone) с переподгонкой после
неразбираемого места (литеральные пулы). Только чтение образа.
python -I disasm.py <eg.bin> <hex_va> <length_hex>"""
import sys, struct
BASE = 0x10020000
import capstone
sys.stdout.reconfigure(encoding='utf-8')
b = open(sys.argv[1], 'rb').read()
va = int(sys.argv[2], 16); n = int(sys.argv[3], 0)
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
pos = va
end = va + n
while pos < end:
    got = False
    for ins in md.disasm(b[pos - BASE: end - BASE], pos):
        got = True
        extra = ''
        if ins.mnemonic.startswith('ldr') and '[pc' in ins.op_str:
            try:
                imm = int(ins.op_str.split('#')[1].rstrip(']'), 0)
                t = ((ins.address + 4) & ~3) + imm
                w = struct.unpack_from('<I', b, t - BASE)[0]
                extra = '   ; [%#x] = %#x' % (t, w)
            except Exception:
                pass
        print('%#010x: %-8s %-28s%s' % (ins.address, ins.mnemonic, ins.op_str, extra))
        pos = ins.address + ins.size
    if not got:
        hw = struct.unpack_from('<H', b, pos - BASE)[0]
        print('%#010x: .hword  %#06x   (неразбираемо/данные)' % (pos, hw))
        pos += 2
