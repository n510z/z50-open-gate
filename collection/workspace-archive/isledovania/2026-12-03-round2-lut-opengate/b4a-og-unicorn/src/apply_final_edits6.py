#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_final_edits6.py - шестая разовая правка notes/OPEN-GATE-PLAN-RU.md: оговорка о том,
что веб-сведения взяты из сводок поиска, а страницы я не открывал.
Запуск: python -I apply_final_edits6.py <путь к OPEN-GATE-PLAN-RU.md>"""
import sys
path = sys.argv[1]
t = open(path, encoding='utf-8').read()
old = "- Z30, Zfc: open gate нет. N-RAW есть только у Z6III, Z8, Z9, ZR. Open gate анонсирован для\n  прошивки ZR 2.00 (в разработке).\n"
new = ("- Z30, Zfc: open gate нет. N-RAW есть только у Z6III, Z8, Z9, ZR. Open gate анонсирован для\n"
       "  прошивки ZR 2.00 (в разработке) — это по сводке поиска, даты в ней не подтверждены.\n"
       "- Оговорка ко всему пункту: сведения взяты из сводок веб-поиска, сами страницы справочника\n"
       "  я не открывал.\n")
n = t.count(old)
if n != 1:
    raise SystemExit('Старый текст встречается %d раз (нужен 1)' % n)
t = t.replace(old, new)
old2 = "`apply_final_edits4.py`,\n  `apply_final_edits5.py` —\n"
new2 = "`apply_final_edits4.py`,\n  `apply_final_edits5.py`, `apply_final_edits6.py` —\n"
if t.count(old2) != 1:
    raise SystemExit('Старый текст 2 не найден')
t = t.replace(old2, new2)
open(path, 'w', encoding='utf-8', newline='\n').write(t)
print('Записано, байт:', len(t.encode('utf-8')))
