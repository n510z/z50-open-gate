#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""replay-14: динамические последовательности стока, которых нет ни в одном прежнем replay.

Источник (только чтение): трасса живого вида stock-lcdsnap/LCDSNAP.TXT (== TRACE) и
best static replay replay-10-noise-start.txt. Сток при КАЖДОМ переключении дисплея делает:
  1) импульс сброса ~4 мс: 0x04281044 := B03DB080 (биты 1,3 -> 0) и 0x04280080 := 01FF81FF (бит 7 -> 0),
     затем обратно B03DB08A / 01FFC1FF;
  2) остановка LCH/GRCH0/DCORE (TRG := 2), запись таймингов, SPI ch9 под целевую панель;
  3) «строб» клок-домена дисплея 0x04281030: -> 09032C03 -> 09032C02 -> 09032C00 (селектор 9 = ЖК)
     [для видоискателя: 04032C03 -> 04032C02 -> 04032C00, селектор 4];
  4) DCORE.TRG := 0x11 (старт); флаг кадра VF (0x20145214 бит 16) встаёт через 6-24 мс.
В Linux после replay-10: TRG читает 0x13, но INTF 0x20145214 == 0 всегда — тайминг-генератор не считает.
Признак успеха любого теста: 0x20145214 содержит 0x00010000 (VF) после старта.

Файлы (пишутся рядом со скриптом):
  t1-lcdclk-strobe.txt        — только строб 0x04281030 + перезапуск DCORE, чтение INTF (критерий VF)
  t2-reset-strobe-restart.txt — импульс сброса + строб + перезапуск блоков дисплея (без слов панели)
  t3-evf-xga.txt              — вариант «видоискатель»: тайминги XGA, селектор 4 (эксперимент, слова панели EVF неизвестны)
  t4-pwm-backlight.txt        — ШИМ подсветки как в стоке (0x2C011000=0x35, 0x2C01100C=0xCC2), проверка счётчика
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
    path = os.path.join(HERE, name)
    data = "\n".join(lines) + "\n"
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(data)
    h = hashlib.sha256(data.encode("ascii")).hexdigest()[:16]
    print(f"{name:30s} {len(lines):5d} команд  sha256:{h}")


VF = [
    "peek 0x20145214 1",
    "peek 0x20145214 1",
    "peek 0x20145200 1",
    "peek 0x20145208 4",
]


def main():
    lines = read_src()
    last_spi = max(i for i, l in enumerate(lines) if l.strip().startswith("poke 0x2c0a09"))
    j = last_spi + 1
    while lines[j].strip().startswith("poke 0x04282010"):
        j += 1
    head = lines[:151]
    tail = lines[j:]
    assert lines[150].strip() == "poke 0x20145200 0x00000011"
    assert not any(l.strip().startswith(("poke 0x04282004 0x00400000", "poke 0x0428211c", "poke 0x2c0a09")) for l in head + tail)

    strobe_lcd = ["poke 0x04281030 0x09032c03", "poke 0x04281030 0x09032c02", "poke 0x04281030 0x09032c00"]
    strobe_evf = ["poke 0x04281030 0x04032c03", "poke 0x04281030 0x04032c02", "poke 0x04281030 0x04032c00"]
    reset_pulse = [
        "poke 0x04280080 0x01ff81ff",   # бит 7 -> 0 (в стоке на 4 мс; здесь до следующей команды ~0.35 с)
        "poke 0x04281044 0xb03db080",   # биты 1,3 -> 0
        "poke 0x04281044 0xb03db08a",
        "poke 0x04280080 0x01ffc1ff",
    ]
    stop = ["poke 0x20144100 0x2", "poke 0x20146100 0x2", "poke 0x20145200 0x2"]

    # t1: только строб + перезапуск DCORE
    clear_flags = ["peek 0x20145214 1", "poke 0x20145214 0xffffffff", "peek 0x20145214 1"]   # INTF — W1C: очистить старые флаги
    t1 = (
        ["peek 0x04281030 1", "peek 0x20145214 1"]
        + stop
        + clear_flags
        + strobe_lcd
        + ["poke 0x20145200 0x11"]
        + VF
        + ["poke 0x20146100 0x1", "poke 0x20144100 0x1", "peek 0x04281030 1", "cat /proc/uptime"]
    )
    write("t1-lcdclk-strobe.txt", t1)

    # t2: импульс сброса + строб + полный перезапуск блоков дисплея (без слов панели)
    # порядок стока: сброс-импульс -> стоп блоков -> тайминги -> строб -> старт DCORE -> слои
    head_no_start = head[:]                      # голова replay-10 заканчивается стартом DCORE (0x11)
    assert head_no_start[-1].strip() == "poke 0x20145200 0x00000011"
    head_no_start = head_no_start[:-1]           # старт DCORE переносим после строба
    t2 = (
        ["peek 0x20145214 1"]
        + reset_pulse
        + head_no_start
        + strobe_lcd
        + ["poke 0x20145200 0x00000011"]
        + VF
        + tail
        + ["peek 0x20145214 1", "peek 0x04281030 1", "peek 0x04281044 1", "peek 0x04280080 1", "cat /proc/uptime"]
    )
    write("t2-reset-strobe-restart.txt", t2)

    # t3: видоискатель (XGA 1024x768, всего 1092x825) — значения из трассы стока t=3990 (конфиг EVF)
    evf_timing = [
        "poke 0x20145208 0x00000000",
        "poke 0x2014520c 0x00000000",
        "poke 0x20145210 0x00000000",
        "poke 0x20145220 0x00000000",
        "poke 0x20145308 0x03390339",
        "poke 0x2014530c 0x00000444",
        "poke 0x20145310 0x00010006",
        "poke 0x20145314 0x00000010",
        "poke 0x20145318 0x00002626",
        "poke 0x2014531c 0x00000030",
        "poke 0x20145328 0x00000300",
        "poke 0x2014532c 0x00000400",
        "poke 0x20145400 0x00000000",
        "poke 0x20146100 0x00000002",
        "poke 0x20146200 0x00000000",
        "poke 0x20146204 0x00000000",
        "poke 0x20146210 0x03020100",
        "poke 0x20146218 0x00000000",
    ]
    evf_cfg = [
        "poke 0x20145208 0x00000100",
        "poke 0x2014520c 0x00000003",
        "poke 0x20145220 0x00000001",
        "poke 0x20145308 0x03390339",
        "poke 0x2014530c 0x00000444",
        "poke 0x20145310 0x00010006",
        "poke 0x20145314 0x00000010",
        "poke 0x20145318 0x00002626",
        "poke 0x2014531c 0x00000030",
        "poke 0x20145328 0x00000300",
        "poke 0x2014532c 0x00000400",
        "poke 0x20145400 0x00000041",
    ]
    evf_layer = [
        "poke 0x20146200 0x00030006",
        "poke 0x20146204 0x03000400",
        "poke 0x20146208 0x00000000",
        "poke 0x20146210 0x02000301",
        "poke 0x20146218 0x00000001",
        "poke 0x20146440 0xa0008000",
        "poke 0x20146400 0x03000400",
        "poke 0x201464c0 0xdfd00000",
        "poke 0x20146500 0x00000800",
        "poke 0x20146540 0x00000400",
        "poke 0x20146100 0x00000001",
    ]
    t3 = (
        ["peek 0x20145214 1"]
        + reset_pulse
        + evf_timing
        + evf_cfg
        + ["poke 0x2c0a0908 0x00000013", "poke 0x2c0a090c 0x0000003b", "poke 0x2c0a0934 0x00003fc0"]   # SPI ch9 под видоискатель (из трассы)
        + strobe_evf
        + ["poke 0x20145200 0x00000011"]
        + VF
        + evf_layer
        + ["peek 0x20145214 1", "peek 0x04281030 1", "cat /proc/uptime"]
    )
    write("t3-evf-xga.txt", t3)

    # t4: ШИМ подсветки как в стоке
    t4 = [
        "peek 0x2c011000 4",
        "peek 0x2c011000 4",
        "peek 0x2c011100 16",
        "poke 0x2c01100c 0x00000cc2",
        "poke 0x2c011000 0x00000035",
        "peek 0x2c011000 4",
        "peek 0x2c011000 4",
        "peek 0x2c011000 4",
        "peek 0x2c011100 16",
        "cat /proc/uptime",
    ]
    write("t4-pwm-backlight.txt", t4)
    return 0


if __name__ == "__main__":
    sys.exit(main())
