#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_final_edits5.py - пятая разовая правка notes/OPEN-GATE-PLAN-RU.md: в §10.3 снимает
слишком сильную формулировку «оба стенда запускаются» (сам стенд контрактов я не запускал,
только свою адаптацию).
Запуск: python -I apply_final_edits5.py <путь к OPEN-GATE-PLAN-RU.md>"""
import sys

path = sys.argv[1]
t = open(path, encoding='utf-8').read()
old = (r"""Оба стенда существуют и запускаются: `Z:\proshivka\mv10\apps\live\og_geometry.py` и
`Z:\proshivka\emulator\emulator\downstream_contract_lab.py`.
""")
new = (r"""Оба файла существуют: `Z:\proshivka\mv10\apps\live\og_geometry.py` и
`Z:\proshivka\emulator\emulator\downstream_contract_lab.py`. Запускал я первый целиком и свою
адаптацию второго, `src\contract_tall.py`: сам стенд при запуске компилирует C-модель в
`emulator\.local`, а эта ветка в чужие папки не пишет.
""")
n = t.count(old)
if n != 1:
    raise SystemExit('Старый текст встречается %d раз (нужен 1)' % n)
t = t.replace(old, new)

old2 = "`apply_final_edits.py`, `apply_final_edits2.py`, `apply_final_edits3.py`, `apply_final_edits4.py` —\n"
new2 = ("`apply_final_edits.py`, `apply_final_edits2.py`, `apply_final_edits3.py`, `apply_final_edits4.py`,\n"
        "  `apply_final_edits5.py` —\n")
n = t.count(old2)
if n != 1:
    raise SystemExit('Старый текст 2 встречается %d раз (нужен 1)' % n)
t = t.replace(old2, new2)
open(path, 'w', encoding='utf-8', newline='\n').write(t)
print('Записано, байт:', len(t.encode('utf-8')))
