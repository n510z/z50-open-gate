#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Файлы команд для USB-консоли Linux Z50: настоящие различия «сток с живой картинкой» против Linux.

Эталон стока — снимок живого вида stock-lcdsnap/LCDSNAP.TXT (NOT the PC-mode dump used by 52-diff.txt).
Источник replay (только чтение): линукс/usbtrace/runs/lcd-probe-20261123/replay-10-noise-start.txt
Результаты пишутся рядом с этим скриптом:
  q1-pwm-stock.txt          — ШИМ подсветки как в стоке (0x2C011000=0x35, 0x2C01100C=0xCC2), проверка счётчика
  q2-spi8-stock.txt         — SPI канал 8 (0x2C0A0800) настроить как в стоке, только чтение до/после
  q3-restart-only.txt       — перезапуск блоков дисплея без слов панели (после q2 или отдельно)
  replay-12-exstop.txt     — запросы EXSTOP/CHIPTOP как в стоке, затем полный replay-10
  replay-13-spi8.txt        — SPI ch8 как в стоке, затем полный replay-10
Запуск: python -I -X utf8 make_lcd_tests.py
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
    print(f"{name:26s} {len(lines):5d} команд  sha256:{h}")


def main():
    lines = read_src()
    last_spi = max(i for i, l in enumerate(lines) if l.strip().startswith("poke 0x2c0a09"))
    j = last_spi + 1
    while lines[j].strip().startswith("poke 0x04282010"):
        j += 1
    head = lines[:151]      # до сброса панели: блоки дисплея остановлены/сброшены/инициализированы, DCORE запущен
    tail = lines[j:]        # слои на буфер «шума», старт, подсветка
    assert lines[150].strip() == "poke 0x20145200 0x00000011"
    assert lines[153].strip() == "poke 0x04282004 0x00400040"
    assert not any(l.strip().startswith(("poke 0x04282004 0x00400000", "poke 0x0428211c", "poke 0x2c0a09")) for l in head + tail)

    # --- q1: ШИМ подсветки -------------------------------------------------------------
    q1 = [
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
    write("q1-pwm-stock.txt", q1)

    # --- q2: SPI канал 8 как в стоке ----------------------------------------------------
    spi8 = [
        "peek 0x2c0a0800 26",
        "poke 0x04281010 0xb0100010",
        "peek 0x04281010 1",
        "poke 0x04281010 0xba000000",
        "peek 0x04281010 1",
        "poke 0x2c0a0808 0x00000001",
        "poke 0x2c0a080c 0x0000003b",
        "poke 0x2c0a0810 0x00000700",
        "poke 0x2c0a0834 0x00000708",
        "poke 0x2c0a0848 0x00000018",
        "poke 0x2c0a084c 0x00000c0c",
        "poke 0x2c0a0860 0x00000001",
        "peek 0x2c0a0800 26",
        "cat /proc/uptime",
    ]
    write("q2-spi8-stock.txt", spi8)
    write("q3-restart-only.txt", head + tail + ["peek 0x04281000 6", "cat /proc/uptime"])

    # --- replay-12: запросы EXSTOP/CHIPTOP как в стоке, затем полный replay ---------------
    exstop = [
        "peek 0x04281000 6",
        "poke 0x04281000 0x00508880",
        "poke 0x04281004 0x80808888",
        "poke 0x04281008 0x80300000",
        "poke 0x0428100c 0x00008008",
        "poke 0x04281010 0xb0100010",
        "poke 0x04281014 0x00980009",
        "poke 0x04281008 0x00300000",
        "poke 0x04281010 0xba000000",
        "poke 0x04281000 0x00508880",
        "peek 0x04281000 6",
        "poke 0x04280074 0x000000c8",
        "peek 0x04280074 1",
        "cat /proc/uptime",
    ]
    write("replay-12-exstop.txt", exstop + lines + ["peek 0x04281000 6", "cat /proc/uptime"])

    # --- replay-13: SPI ch8 как в стоке, затем полный replay -----------------------------
    write("replay-13-spi8.txt", spi8[:-1] + lines + ["peek 0x2c0a0800 26", "cat /proc/uptime"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
