#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools.py - B7: утилиты: найти функцию INDEX.csv по адресу, xref-ы литералов, дизасм.
python -I tools.py func <addr>            - функция по адресу
python -I tools.py litrefs <addr>         - сырые слова == addr (литеральные ссылки)
python -I tools.py dis <addr> <n>         - дизасм Thumb с addr, n инструкций
python -I tools.py dump <addr> <nbytes>   - шестнадцатеричный дамп
"""
import csv
import struct
import sys

BASE = 0x10020000
IMG = r'C:\tmp\z50-r2\work\b7\eg1630_026000.bi'
IDX = r'Z:\proshivka\firewere\firmware\INDEX.csv'


def load():
    return open(IMG, 'rb').read()


def func_of(addr):
    rows = []
    with open(IDX, newline='', encoding='utf-8', errors='replace') as f:
        for r in csv.DictReader(f):
            try:
                a = int(r['addr'], 16)
                s = int(r['size'] or 0, 16)
            except ValueError:
                continue
            if a <= addr < a + s:
                rows.append((a, s, r['module'], r['file'], r['name']))
    return rows


def litrefs(addr, buf=None):
    if buf is None:
        buf = load()
    out = []
    pat = struct.pack('<I', addr)
    i = 0
    while True:
        i = buf.find(pat, i)
        if i < 0:
            break
        if (i & 3) == 0:
            out.append(BASE + i)
        i += 1
    return out


def disasm(addr, n, buf=None):
    if buf is None:
        buf = load()
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    off = addr - BASE
    code = buf[off:off + n * 4 + 32]
    out = []
    for ins in md.disasm(code, addr):
        out.append('%#010x: %-14s %s %s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
        if len(out) >= n:
            break
    return out


def dump(addr, nbytes, buf=None):
    if buf is None:
        buf = load()
    off = addr - BASE
    data = buf[off:off + nbytes]
    lines = []
    for i in range(0, len(data), 16):
        row = data[i:i + 16]
        words = ' '.join('%08x' % struct.unpack_from('<I', row, j)[0]
                         for j in range(0, len(row) - 3, 4))
        lines.append('%#010x: %s' % (addr + i, words))
    return lines


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    cmd = sys.argv[1]
    buf = load()
    if cmd == 'func':
        for a, s, m, f, n in func_of(int(sys.argv[2], 16)):
            print('%#x size=%#x %s %s %s' % (a, s, m, n, f))
    elif cmd == 'litrefs':
        for x in litrefs(int(sys.argv[2], 16), buf):
            print('%#x' % x)
    elif cmd == 'dis':
        for line in disasm(int(sys.argv[2], 16), int(sys.argv[3])):
            print(line)
    elif cmd == 'dump':
        for line in dump(int(sys.argv[2], 16), int(sys.argv[3], 0)):
            print(line)


if __name__ == '__main__':
    main()
