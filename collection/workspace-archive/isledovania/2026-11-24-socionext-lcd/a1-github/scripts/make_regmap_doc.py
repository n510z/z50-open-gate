#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Assemble the Z50 display register-map document (header + generated table + revision notes)."""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
A1 = r"Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a1-github"
head = open(os.path.join(A1, "notes", "regmap-header.md"), encoding="utf-8").read()
old = ("`HIFCK` (шина пиксельного выхода), `DISPAX` (AXI-мастера\nчтения буферов), `DISPAH`, `DISPAP`. У M-10V это `CLKSTOP3: LCDCK, HIFCK` и `CLKSTOP14: DISPAX/AH/AP`\n"
       "(`m10v_ca7_rtos\\...\\Top\\_chiptop.h`, `sc2000-clk.h`).")
new = ("`HIFCK` (тактирует высокоскоростный интерфейс вывода: у M-8M им питаются и DPI, и HDMI TX — `clocks = <&hifclk_gated>…`;\n"
       "это поправка к пометке «HIFCK (USB HIF!)» в `docs\\37` §10.2), `DISPAX` (AXI-мастера чтения буферов), `DISPAH`, `DISPAP`.\n"
       "У M-10V все они в `CLKSTOP3: LCDCK, HIFCK, DISP*` (`m10v_ca7_rtos\\...\\Top\\_chiptop.h`, `sc2000-clk.h`: bLCDCK, bDISPAP, bDISPAH, bDISPAX).")
if old in head:
    head = head.replace(old, new)
    open(os.path.join(A1, "notes", "regmap-header.md"), "w", encoding="utf-8").write(head)
    print("header fixed")
else:
    print("WARNING: clock paragraph not found in header; left as is")

tab = open(os.path.join(A1, "notes", "regmap-table.md"), encoding="utf-8").read()
tab = tab[:tab.find("\nM-10V (mlb_ipcu_fb.c) GR offsets:")]
lines = tab.split("\n")
ins = {"MAIN": "| MAIN | LRST | 0x000 | 0x20144000 | — | сброс: 1 = держать, 0 = работать |",
       "OUT": "| OUT | RESET | 0x000 | 0x20145000 | — | сброс: 1 = держать, 0 = работать |",
       "OSD0": "| OSD0 | GRRST | 0x000 | 0x20146000 | 0x20147000 | программный сброс GR: 1 → 0 |"}
out = []
done = set()
for ln in lines:
    m = re.match(r"\| (MAIN|OUT|OSD0) \|", ln)
    if m and m.group(1) not in done:
        blk = m.group(1)
        done.add(blk)
        out.append(ins[blk])
    out.append(ln)
tab = "\n".join(out)
gr = re.search(r"GR offsets: (.*)", open(os.path.join(A1, "notes", "regmap-table.md"), encoding="utf-8").read())
tail = """
Адреса в столбце «OSD1» — предположение о базе 0x20147000. Полосы ошибок: `AXISTS` описан только у OUT (0x218).

## 6. Отличия ревизий M-8M → M-10V (по `mlb_ipcu_fb.c`)

| Блок | M-8M (`disp8m-fb.h`) | M-10V (`mlb_ipcu_fb.c`) |
|---|---|---|
| OUT | `TOCTL` 0x204, `INTC` 0x208, `INTE` 0x210, `INTF` 0x214, `AXISTS` 0x218 | `TGKST` 0x204, `TOCTL` 0x208, `INTC` 0x20C, `INTE` 0x210, `INTF` 0x214 |
| OUT | `HBLK`; `YCTL` 0x49C, `YCAL` 0x4A0 … `CRCLIP` 0x4B4, `DOCTL0-2` 0x4C0–0x4C8, `TRSCODE0/1` 0x4D0/0x4D4 | `HBLB` (то же 0x31C); + `HABLK` 0x340; `YCAL` 0x4B0 … `CRCLIP` 0x4C8, `DOCT0-2` 0x4D0–0x4D8, `TRSCODE` 0x4E0/0x4E4 |
| OUT | сетка 0x500–0x520 (`GHDSTA…GDCTL`, `GDISPEN`); рамки AF 0x600–0x700 | сетка `GRID` 0x600, `GDISPEN` 0x620; рамки AF 0x800–0xC08 (`FACEPOS`, `FACESIZE`, `FACEWIDTH`, `FACEFCLR` по 41 записи, `FFDISPEN`, `FFDO`) |
| OSD | `GRSA0` 0x440, `GRSA` 0x480, `GRHGA` 0x4C0, `GRDSTA` 0x500, `GRAREN` 0x540, `GRHRSZ0/1` 0x610/0x614, `GRVRSZ` 0x618, `GRALP` 0x680 | `GRSA0` 0x440, `GRSA` 0x480, **`GRASA` 0x4C0 (адрес альфа-плоскости)**, `GRHGA` 0x500, **`GRAHGA` 0x540**, `GRDSTA` 0x580, `GRAREN` 0x5C0, `GRRSZ0-3` 0x810–0x81C |

Сырой список M-10V (из `mlb_ipcu_fb.c`): %s

**К какой ревизии ближе Z50.** UI-плоскость Z50 держит адрес цвета в +0x440 и адрес альфы в +0x4C0 — это M-10V (`GRASA`).
Для MAIN совпадение полное (`LYSA0`/`LCSA0`). Для OUT обе ревизии совпадают в `TRG`, `VCYC`, `HCYC`, `POLSEL`, `DOMD`,
`FDOEN/FODATA`, `CLB*`; расходятся `TOCTL`/`INTC` (0x204/0x208 против 0x208/0x20C) и вторая половина таблицы (после 0x340).
Различить можно по стоковому снимку `линукс\\usbtrace\\runs\\lcd-probe-20261123\\stock-lcdsnap\\LCDSNAP.TXT`: в стоке прерывания
разрешены, значит `INTC` ненулевой — где он стоит, та и ревизия.

## 7. Что это меняет для задачи «экран под Linux»

1. Есть **именованная карта** регистров 0x20144000–0x20147FFF и понимание, что 0x20145000 — это `OUT` (задатчик таймингов
   и выход), 0x20144000 — `MAIN` (видео), 0x20146000 — `OSD0` (графика).
2. Есть эталонный **порядок включения из Linux** (раздел 3): сбросы → выбор выхода → форматы → OUT → тени → запуск OSD → запуск OUT;
   VSYNC-прерывание снимает принудительный цвет. С ним можно сверить `replay-10-noise-start.txt` (1069 команд).
3. Появились два дешёвых **разделительных опыта**: принудительный цвет (`FDOEN`/`FODATA`) и чтение `INTF`/`AXISTS`.
4. Для AMP-варианта — готовый контракт «Linux → IPCU → RTOS программирует GR» и способ узнавать адреса буферов из общей памяти.

Ограничения: карта взята из открытого кода других поколений; блок 0x2014C000 (в стоке +0 = ASCII «*031») в ней не объяснён;
параллельный RGB-выход (DPI/videophy; у M-8M это 0x20000000) и его настройки для Z50 не найдены; инициализация панели по SPI
(док 46 §3.2) к этому контроллеру отношения не имеет. Всё выше — статический анализ, на камере не проверялось.
""" % (gr.group(1) if gr else "")
doc = head + tab + tail
path = os.path.join(A1, "LCD-JDS DISP-REGMAP-FOR-Z50-RU.md")
open(path, "w", encoding="utf-8").write(doc)
print("written", path, len(doc.split("\n")), "lines")
