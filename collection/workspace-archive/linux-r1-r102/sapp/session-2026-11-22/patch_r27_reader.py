"""read_z50_card.py: print the linux-r27 power-up readbacks (BOOTLOG report words 16..23)."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\read_z50_card.py')
src = P.read_text(encoding='utf-8')
anchor = "    out.append(f'  SCTLR=0x{w[2]:08x} CNTFRQ={w[3]} Гц CPSR=0x{w[4]:08x} CBAR=0x{w[5]:08x} счётчик=0x{w[14]:08x}')\n"
assert src.count(anchor) == 1 and 'r27' not in src
add = anchor + '''    x = struct.unpack_from('<8I', data, 64)
    if any(x):
        lim = ' (ЛИМИТ 1 с)' if x[2] >> 31 else ''
        out.append(f'  r27 включение EG: 0x04281028 0x{x[0]:08x} -> 0x{x[1]:08x}, ожидание {x[2] & 0x7fffffff:#x} тиков{lim}, '
                   f'0x04281030 0x{x[3]:08x}; клоки 0x04280084 = 0x{x[4]:08x}; 0x04281044 = 0x{x[5]:08x}; '
                   f'мейлбокс ответил на команды (биты 0,1,3) {x[6]:#x}; 0x0426A000 = {x[7]:#x}')
'''
src = src.replace(anchor, add)
src = src.replace("    0x93: ", "    0xa1: 'r27: PLL выставлен как в EG.', 0xa2: 'r27: set-регистры 0x04281138-14C записаны.',\n"
                  "    0xa3: 'r27: домен 0x04281028 включён (питание, ожидание, изоляция).', 0xa4: 'r27: клоки 0x04280078-88 включены.',\n"
                  "    0xa5: 'r27: мейлбокс 0x04287000, команды 0/1/3 отправлены.',\n    0x93: ", 1)
P.write_text(src, encoding='utf-8')
print('ok')
