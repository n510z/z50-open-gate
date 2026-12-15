#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_final_edits4.py - четвёртая разовая правка notes/OPEN-GATE-PLAN-RU.md: §8 (пункт про
эмулятор-рекордер) и §9 (список файлов) приводятся в соответствие с фактом.
Запуск: python -I apply_final_edits4.py <путь к OPEN-GATE-PLAN-RU.md>
Каждая замена проверяется: старый текст должен встречаться ровно один раз, иначе файл не пишется."""
import sys

path = sys.argv[1]
t = open(path, encoding='utf-8').read()


def rep(old, new):
    global t
    n = t.count(old)
    if n != 1:
        raise SystemExit('Старый текст встречается %d раз (нужен 1): %r' % (n, old[:80]))
    t = t.replace(old, new)


# §8, пункт 9
rep("""9. **Эмулятор-рекордер** (`main\\emu-video\\emurec.py`): установлено, что файл существует; сам он
   не запускался, требований к нему он не проверял.
""", """9. **Эмулятор-рекордер.** Отчёт агента эмулятора сверен с критериями §7 (§10.7): его MP4 — запись
   экрана 720×480, файл от прошивки не получен ни разу. Сам `main\\emu-video\\emurec.py` и QEMU я не
   запускал; вызов `mode_row_copy` в госте через gdbstub не делал.
""")

# §9, скрипты
rep("- `apply_final_edits.py` — этот разовый редактор заметки.\n",
    "- `apply_final_edits.py`, `apply_final_edits2.py`, `apply_final_edits3.py`, `apply_final_edits4.py` —\n"
    "  разовые редакторы этой заметки (заменяют текст с проверкой, что старый фрагмент единственный).\n")

# §9, выходы
rep("""- `callers-selector-z50.txt`, `mapping-z50.txt`, `mapping-reader-z50.txt`, `mapping-reader2-z50.txt`,
  `xrefs-11dcbf00-z50.txt`, `sensor-request-z50.txt`, `disasm-102074c0-z50.txt`,
  `disasm-102074f2-z50.txt`, `atlas-lookup*.txt` — промежуточные поиски.
""", """- `callers-selector-z50.txt`, `mapping-z50.txt`, `mapping-reader-z50.txt`, `mapping-reader2-z50.txt`,
  `xrefs-11dcbf00-z50.txt`, `sensor-request-z50.txt`, `disasm-102074c0-z50.txt`,
  `disasm-102074f2-z50.txt`, `atlas-lookup*.txt` — промежуточные поиски.
- `menu-page-stock.txt` — стоковая страница размера кадра: 13 строк, без скрытых.
- `selfcheck\\` — повторный перебор селектора после второго возобновления и сверка стока с патчем
  (`diff-stock-vs-patched.txt`).
- `og-rows\\selector-unicorn-og-rows.txt/.json` — тест на 176 входах для пропатченной копии.
""")

open(path, 'w', encoding='utf-8', newline='\n').write(t)
print('Записано, байт:', len(t.encode('utf-8')))
