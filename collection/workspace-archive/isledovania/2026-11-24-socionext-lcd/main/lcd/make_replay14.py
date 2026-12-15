#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""replay-14 v3 — команды для USB-консоли Linux Z50: разделяющая схема A3 + правки A5 (24.11.2026, вечер).

Симптом в Linux: DCORE.INTF (0x20145214) всегда 0 — тайминг-генератор дисплея не считает (в стоке флаг кадра VF,
бит 16, стоит постоянно). Критерий успеха: после старта DCORE `peek 0x20145214` даёт 00010000 или больше.

Что установлено статически (a3-lcd-power\\INTERIM-RU.md v4, a5-lcd-controller):
 - SAPP-загрузчик при загрузке сам делает строб домена 8 (DOM8_ASM = FUN_1024d00c) и шлёт блоку 0x04287000
   boot-команды 0, 1, 3 (MBOX_ASM); в Linux остров «группа 3» (захват сенсора) выключен (статус 0x34, в стоке 0x3C).
 - Сток при первом старте ЖК включает группу 3 ДО строба: FUN_1024e022 → FUN_100e4498(4) → FUN_1024d00c(0).
 - replay-10 строкой `poke 0x04281240 0x000b000f` включал биты 0-3, 16, 17, 19 банка 2, запаркованные в живом стоке.
 - «Пробуждение блока» (0x04281044 биты 1,3 + CLKSTOP3 бит 14) — такты движка 0x20070000, к дисплею не относится.

Файлы (рядом со скриптом; каждая строка проверена синтаксисом):
  u0-state-before.txt            снимок «до»
  t1-lcdclk-strobe.txt           T: стоп слоёв → очистка INTF → строб 0x04281030 → старт DCORE → INTF
  b-island3-then-strobe.txt      остров 3 вкл (boot-вариант без IRQ) → T
  c-restore-bank2-then-strobe.txt вернуть банк 2 к состоянию загрузки (0xDD9B090F) → T
  d-clksel-then-strobe.txt       CLKSEL как в стоке → T (0x0428100C — отдельным последним шагом: на камере не выполнялся)
  u1-powergroup3-on.txt          только остров 3, запросным путём стока (бит 8 + бит 4 + +8), с двумя чтениями статуса
  t4-pwm-backlight.txt           12 каналов таймера + стоковые значения канала 0 + одна гипотеза такта (A5)
  t3-evf-xga.txt                 XGA-тайминг на выводах ЖК, селектор 4 (не вывод на видоискатель)
Запуск: python -I -X utf8 make_replay14.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"Z:/proshivka/линукс/usbtrace/runs/lcd-probe-20261123/replay-10-noise-start.txt"


def read_src():
    with open(SRC, encoding="utf-8-sig") as f:
        lines = [l.rstrip("\r\n") for l in f]
    assert lines and all(l.strip() for l in lines), "пустые строки в исходном replay"
    return lines


def write(name, lines):
    assert all(l.isascii() for l in lines), name
    assert not any(l.strip().startswith(("poke 0x04281240 ", "poke 0x2c01112c ")) for l in lines), "запрещённая строка: " + name
    path = os.path.join(HERE, name)
    data = "\n".join(lines) + "\n"
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(data)
    h = hashlib.sha256(data.encode("ascii")).hexdigest()[:16]
    print(f"{name:34s} {len(lines):5d} команд  sha256:{h}")


INTF = "0x20145214"
STOP = ["poke 0x20144100 0x2", "poke 0x20146100 0x2", "poke 0x20145200 0x2"]   # сток всегда начинает со стопа (трасса 3990)
CLEAR = [f"poke {INTF} 0x0011f1f1", f"peek {INTF} 1"]                        # W1C: только определённые флаги (набор INTE)
VF = [f"peek {INTF} 1", f"peek {INTF} 1", "peek 0x20145200 12", "peek 0x0426a000 4"]


def strobe(sel):
    # домен 8: бит 1, затем бит 0; запись конфига (то же значение); снять бит 0, затем бит 1; селектор уже на месте
    s = "09" if sel == 9 else "04"
    return [f"poke 0x04281030 0x{s}032c02", f"poke 0x04281030 0x{s}032c03", f"poke 0x04281030 0x{s}032c03",
            f"poke 0x04281030 0x{s}032c02", f"poke 0x04281030 0x{s}032c00"]


# T — разделяющий тест: строб домена 8 + старт DCORE, критерий INTF ≠ 0
T = [*STOP, "peek 0x20145200 12", *CLEAR, *strobe(9), "poke 0x20145200 0x11",
     f"peek {INTF} 1", f"peek {INTF} 1", "poke 0x20144100 0x1", "poke 0x20146100 0x1", f"peek {INTF} 1", "cat /proc/uptime"]

ISLAND3_BOOT = [  # как FUN_1005392e: [+0] = 3<<12 | 1<<8 (включить остров), [+0x10] = 0xA1, ждать, подтвердить
    "peek 0x04287000 8",
    "poke 0x04287000 0x00003100", "poke 0x04287010 0x000000a1",
    "peek 0x04287004 1", "peek 0x04287004 1", "poke 0x04287004 0x00000001",
    "peek 0x04287000 8",
]


def main():
    lines = read_src()
    last_spi = max(i for i, l in enumerate(lines) if l.strip().startswith("poke 0x2c0a09"))
    j = last_spi + 1
    while lines[j].strip().startswith("poke 0x04282010"):
        j += 1
    assert lines[150].strip() == "poke 0x20145200 0x00000011"

    write("u0-state-before.txt", [
        "peek 0x04281000 16", "peek 0x04281030 4", "peek 0x04287000 8", "peek 0x04280070 8", "peek 0x0426a000 4",
        "peek 0x20145200 12", f"peek {INTF} 1", "peek 0x04281040 6",
        "peek 0x2c011000 4", "peek 0x2c011100 16", "peek 0x2c011200 16", "cat /proc/uptime",
    ])

    # A: только T на состоянии после replay-10; если 0x04281030 не 09032c00 — не продолжать
    write("t1-lcdclk-strobe.txt", ["peek 0x04281030 1", "peek 0x0426a000 4", "peek 0x04287000 8", "peek 0x04281040 1",
                                  *T, "peek 0x04281030 1", "cat /proc/uptime"])

    # B: остров захвата (группа 3) включить, затем T
    write("b-island3-then-strobe.txt", [*ISLAND3_BOOT, f"peek {INTF} 1", *T])

    # C: вернуть банк 2 к состоянию загрузки 0xDD9B090F (окно +0x100 = запарковать биты 0-3, 16, 17, 19), затем T
    write("c-restore-bank2-then-strobe.txt", [
        "peek 0x04281040 1", "poke 0x04281140 0x000b000f", "peek 0x04281040 1", f"peek {INTF} 1", *T,
    ])

    # D: CLKSEL как в стоке (запросы EG; чтения после них — как в стоке), затем T; последним — никогда не выполнявшееся 0x0428100C
    clksel = ["peek 0x04281000 6",
              "poke 0x04281000 0x00508880", "poke 0x04281008 0x80300000", "poke 0x04281010 0xba000000",
              "peek 0x04281000 6"]
    write("d-clksel-then-strobe.txt", [*clksel, *T, "peek 0x0428100c 1", "poke 0x0428100c 0x00040000", "peek 0x0428100c 1",
                                       *T, "cat /proc/uptime"])

    # u1: запросный путь стока FUN_10117b02 (бит 8 = ON, бит 4, +8 = 1); критерий 0x0428700C бит 3 = 1
    write("u1-powergroup3-on.txt", [
        "peek 0x04287000 8",
        "poke 0x04287000 0x00003110", "poke 0x04287008 0x00000001", "poke 0x04287010 0x000000a1",
        "peek 0x04287004 1", "peek 0x04287004 1", "poke 0x04287004 0x00000001",
        "peek 0x04287000 8", "peek 0x0428700c 1", f"peek {INTF} 1", "cat /proc/uptime",
    ])

    evf_off = ["poke 0x20145208 0x00000000", "poke 0x2014520c 0x00000000", "poke 0x20145210 0x00000000",
               "poke 0x20145220 0x00000000"]
    evf_timing = ["poke 0x20145308 0x03390339", "poke 0x2014530c 0x00000444", "poke 0x20145310 0x00010006",
                  "poke 0x20145314 0x00000010", "poke 0x20145318 0x00002626", "poke 0x2014531c 0x00000030",
                  "poke 0x20145328 0x00000300", "poke 0x2014532c 0x00000400"]
    evf_cfg = ["poke 0x20145208 0x00000100", "poke 0x2014520c 0x00000003", "poke 0x20145220 0x00000001",
               *evf_timing, "poke 0x20145400 0x00000041"]
    evf_layer = ["poke 0x20146200 0x00030006", "poke 0x20146204 0x03000400", "poke 0x20146208 0x00000000",
                 "poke 0x20146210 0x02000301", "poke 0x20146218 0x00000001", "poke 0x20146440 0xa0008000",
                 "poke 0x20146400 0x03000400", "poke 0x201464c0 0xdfd00000", "poke 0x20146500 0x00000800",
                 "poke 0x20146540 0x00000400", "poke 0x20146580 0x00000000", "poke 0x20146100 0x00000001"]
    write("t3-evf-xga.txt", [
        "peek 0x04281030 1", f"peek {INTF} 1", *STOP,
        *evf_off, *evf_timing, "poke 0x20145400 0x00000000",
        "poke 0x20146200 0x00000000", "poke 0x20146204 0x00000000", "poke 0x20146210 0x03020100", "poke 0x20146218 0x00000000",
        *evf_cfg,
        "poke 0x2c0a0908 0x00000013", "poke 0x2c0a090c 0x0000003b", "poke 0x2c0a0934 0x00003fc0", "poke 0x2c0a094c 0x00000808",
        *CLEAR, *strobe(4), "poke 0x20145200 0x00000011",
        *VF, "peek 0x04281030 1",
        *evf_layer, "poke 0x20144100 0x1", "poke 0x20145210 0x0011f1f1", f"peek {INTF} 1", "cat /proc/uptime",
    ])

    # t4: ШИМ подсветки. По финалу A5: очистить флаги банка 0 (сток 0x11), стоковые значения канала, пуск
    # (импульс +0x00), затем перебор селектора такта 0x31/0x30/0x32 (источник селектора 0x00 вне CLKSTOP — лакуна).
    # 0x2C011130: сток 0x12, Linux 0x78 (в LCDSNAP +0x2C = 0x378 — сверить по логу u0/t4).
    write("t4-pwm-backlight.txt", [
        "peek 0x2c011000 4", "peek 0x2c011100 16", "peek 0x2c011200 16", "peek 0x2c011300 16",
        "peek 0x2c011500 16", "peek 0x2c011600 16", "peek 0x2c011b00 16",
        "poke 0x2c010110 0x00000011",
        "poke 0x2c011130 0x00000378", "poke 0x2c011124 0x00000001",
        "poke 0x2c011100 0x00000001", "poke 0x2c011100 0x00000000",
        "peek 0x2c01110c 1", "peek 0x2c01110c 1", "peek 0x2c01110c 1",
        "poke 0x2c011104 0x00000031", "poke 0x2c011100 0x00000001", "poke 0x2c011100 0x00000000",
        "peek 0x2c01110c 1", "peek 0x2c01110c 1", "peek 0x2c01110c 1",
        "poke 0x2c011104 0x00000030", "poke 0x2c011100 0x00000001", "poke 0x2c011100 0x00000000",
        "peek 0x2c01110c 1", "peek 0x2c01110c 1",
        "poke 0x2c011104 0x00000032", "poke 0x2c011100 0x00000001", "poke 0x2c011100 0x00000000",
        "peek 0x2c01110c 1", "peek 0x2c01110c 1",
        "poke 0x04282224 0x12",
        "cat /proc/uptime",
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
