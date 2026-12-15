#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Сборка файлов команд для USB-консоли Linux Z50 из лучшего прогона replay-10.

Источник (только чтение): линукс/usbtrace/runs/lcd-probe-20261123/replay-10-noise-start.txt
Результат (перезаписывается здесь же, в isledovania):
  p1-clkstop-probe.txt        — быстрая проба (~8 с) в сеансе, где replay-10 уже выполнен
  p2-restart-disp-clk.txt     — включить такты DISP + перезапустить блоки дисплея без слов панели
  replay-11a-clk.txt          — включить такты DISP, затем полный replay-10 (с нуля)
  replay-11b-clk-stock.txt    — стоковые слова CLKSTOP2+CLKSTOP3, затем полный replay-10
Запуск: python -I -X utf8 make_replay11.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"Z:/proshivka/линукс/usbtrace/runs/lcd-probe-20261123/replay-10-noise-start.txt"

CLK = [
    # такты дисплея: младший бит поля = «стоп», старший = маска записи (im_disp.h: *_ON = 0x2 << n)
    "peek 0x04280080 1",
    "poke 0x04280080 0x00020000",   # DISPAH  = 10b: AHB дисплея — идёт
    "peek 0x04280080 1",
    "poke 0x04280080 0x00080000",   # DISPAX  = 10b: AXI дисплея (выборка кадров) — идёт
    "peek 0x04280080 1",
]
CLK_STOCK = [
    "peek 0x0428007c 1",
    "poke 0x0428007c 0x00b1c1f8",   # стоковое слово CLKSTOP2 (RCK, UHS, NF, eMMC, EXSAX, SLIM ...)
    "peek 0x0428007c 1",
    "poke 0x04280080 0x00f0c1c0",   # стоковое слово CLKSTOP3 (DISPAH/DISPAX/LCDCK/IIP ... как в стоке)
    "peek 0x04280080 1",
]
STATUS = [
    "peek 0x2014c000 1",
    "peek 0x2014c0b0 1",
    "peek 0x2014c800 1",
]


def read_src():
    with open(SRC, encoding="utf-8-sig") as f:
        lines = [l.rstrip("\r\n") for l in f]
    assert lines and all(l.strip() for l in lines), "пустые строки в исходном replay"
    return lines


def tail_start(lines):
    """Индекс (с 0) первого блока периферии после последнего слова панели (CS + SPI9)."""
    last_spi = max(i for i, l in enumerate(lines) if l.strip().startswith("poke 0x2c0a09"))
    j = last_spi + 1
    while j < len(lines) and lines[j].strip().startswith("poke 0x04282010"):
        j += 1
    return j, last_spi


def write(name, lines):
    path = os.path.join(HERE, name)
    data = "\n".join(lines) + "\n"
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(data)
    h = hashlib.sha256(data.encode("ascii")).hexdigest()[:16]
    print(f"{name:28s} {len(lines):5d} команд  sha256:{h}")
    return path


def main():
    lines = read_src()
    j, last_spi = tail_start(lines)
    # строки 1..151 (индексы 0..150): всё до сброса панели — блоки дисплея остановлены, сброшены, инициализированы, DCORE запущен;
    # строки 152..154 (p7 b13, сброс панели p1 b6) НЕ включаем: без слов панели за сбросом экран остался бы пустым
    head = lines[:151]
    tail = lines[j:]
    assert lines[150].strip() == "poke 0x20145200 0x00000011", lines[150]
    assert lines[151].strip() == "poke 0x0428211c 0x79fd", lines[151]
    assert lines[153].strip() == "poke 0x04282004 0x00400040", lines[153]
    assert not any(l.strip().startswith("poke 0x04282004 0x00400000") for l in head + tail), "сброс панели попал в p2"
    assert not any(l.strip().startswith("poke 0x0428211c") for l in head + tail), "p7 b13 попал в p2"
    assert not any(l.strip().startswith("poke 0x2c0a09") for l in tail), "хвост содержит слова панели"
    assert tail[0].strip() == "poke 0x20146880 0x00000000", tail[0]
    n_words = sum(1 for l in lines if l.strip().startswith("poke 0x2c0a09"))
    print(f"исходный replay-10: {len(lines)} команд, обращений к SPI9 {n_words}, хвост с индекса {j} ({len(tail)} команд)")

    p1 = ["peek 0x04280078 5", "peek 0x2c011004 1", "peek 0x2c011004 1"] + STATUS + CLK + STATUS + [
        "peek 0x2c011004 1",
        "poke 0x0428007c 0x00000002",   # RCK = 10b: опорный такт ШИМ — идёт
        "peek 0x0428007c 1",
        "peek 0x2c011004 1",
        "peek 0x2c011004 1",
        "peek 0x2c011004 1",
        "peek 0x2c011004 1",
        "cat /proc/uptime",
    ]
    write("p1-clkstop-probe.txt", p1)

    p2 = CLK + head + tail + ["peek 0x04280080 1", "peek 0x2014c000 1", "cat /proc/uptime"]
    write("p2-restart-disp-clk.txt", p2)

    write("replay-11a-clk.txt", CLK + lines + ["peek 0x04280080 1", "peek 0x2014c000 1", "cat /proc/uptime"])
    write("replay-11b-clk-stock.txt", CLK_STOCK + lines + ["peek 0x04280080 1", "peek 0x2014c000 1", "cat /proc/uptime"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
