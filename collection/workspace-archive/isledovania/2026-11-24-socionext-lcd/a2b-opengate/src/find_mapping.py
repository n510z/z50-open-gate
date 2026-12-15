# -*- coding: utf-8 -*-
"""find_mapping.py - поиск таблицы «индекс размера/частоты -> (код размера, код частоты)»
и писателей в поля +0x66/+0x67/+0x68 объекта записи (Z50/Z30). Только чтение.
python -I find_mapping.py <eg.bin>"""
import array, struct, sys
BASE = 0x10020000
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
buf = open(sys.argv[1], 'rb').read()
# кандидаты: (размер, частота) для 4K30, 4K25, 4K24, FHD60, FHD50, FHD30, FHD25, FHD24
pats = {
    'size,rate 8 пар': bytes([0, 2, 0, 3, 0, 4, 1, 0, 1, 1, 1, 2, 1, 3, 1, 4]),
    'rate,size 8 пар': bytes([2, 0, 3, 0, 4, 0, 0, 1, 1, 1, 2, 1, 3, 1, 4, 1]),
    'size x8 + rate x8': bytes([0, 0, 0, 1, 1, 1, 1, 1]) + bytes([2, 3, 4, 0, 1, 2, 3, 4]),
    'size,rate + 720p60/50': bytes([0, 2, 0, 3, 0, 4, 1, 0, 1, 1, 1, 2, 1, 3, 1, 4, 2, 0, 2, 1]),
}
for name, p in pats.items():
    pos = []
    i = buf.find(p)
    while i >= 0 and len(pos) < 20:
        pos.append('%#010x' % (BASE + i)); i = buf.find(p, i + 1)
    print('%-24s: %s' % (name, ', '.join(pos) or 'нет'))
# strb.w Rt,[Rn,#0x66/0x67/0x68]: F800 Rn | Rt<<12 | 0x66..0x68 ; strb (T2): F880 Rn for 8-bit imm? 
# STRB (immediate, T3): 1111 1000 0000 Rn Rt imm12 -> hw1 = 0xF800|Rn, hw2 = (Rt<<12)|imm12
a16 = array.array('H'); a16.frombytes(buf[:len(buf) & ~1])
print('--- strb.w Rt,[Rn,#0x66..0x68] (T3, 12-битное смещение):')
n = 0
for i in range(len(a16) - 1):
    hw1 = a16[i]
    if (hw1 & 0xFFF0) != 0xF800:
        continue
    hw2 = a16[i + 1]
    if (hw2 & 0xF000) != 0 or (hw2 & 0xFFF) not in (0x66, 0x67, 0x68):
        continue
    print('  %#010x: strb.w r%d, [r%d, #0x%x]' % (BASE + i * 2, (hw2 >> 12) & 0xF, hw1 & 0xF, hw2 & 0xFFF))
    n += 1
    if n >= 60:
        print('  ... (ограничено 60)'); break
print('всего показано: %d' % n)
