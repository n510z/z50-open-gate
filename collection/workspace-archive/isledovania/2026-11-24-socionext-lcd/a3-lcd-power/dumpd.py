#!/usr/bin/env python3
"""Dump helper for stock snapshots (dump-1 *.bin) and eg_boot_mmio_trace.txt. Usage: dumpd.py COMMAND"""
import sys, struct, re, json
from pathlib import Path

D1 = Path(r'Z:\proshivka\линукс\out\debug-s70l\dump-1')


def dump_bin(name, base, lo=None, hi=None):
    b = (D1 / name).read_bytes()
    n = len(b) // 4
    w = struct.unpack_from(f'<{n}I', b, 0)
    for i in range(n):
        a = base + 4 * i
        if lo is not None and not (lo <= a <= hi):
            continue
        if w[i] == 0 and lo is None:
            continue
        print(f'{a:08x}: {w[i]:08x}')


def clksel_map():
    """Pretty-print CLKSEL/PLL registers of the stock 0x04281 full dump."""
    b = (D1 / 'gpio_04281_full.bin').read_bytes()
    w = struct.unpack_from('<1024I', b, 0)
    names = {0x00: 'CLKSEL0', 0x04: 'CLKSEL1', 0x08: 'CLKSEL2(HIFCLK disp)', 0x0C: 'CLKSEL3', 0x10: 'CLKSEL4',
             0x14: 'CLKSEL5(SPI)', 0x18: 'CLKSEL6', 0x1C: 'CLKSEL7(USB=0x11)', 0x20: 'CLKSEL8(DDR)', 0x24: 'CLKSEL9'}
    for off in range(0, 0x28, 4):
        v = w[off // 4]
        print(f'{names.get(off, hex(off)):24s} 0x042810{off:02x} = {v:08x}')
    for off in range(0x28, 0x60, 4):
        v = w[off // 4]
        print(f'reg+{off:#04x} 0x{0x04281000 + off:08x} = {v:08x}')
    for off in range(0x100, 0x1000, 4):
        v = w[off // 4]
        if v:
            print(f'reg+{off:#05x} 0x{0x04281000 + off:08x} = {v:08x}')


def trace():
    t = (D1 / 'eg_boot_mmio_trace.txt').read_text(encoding='utf-8', errors='replace').splitlines()
    print(len(t), 'lines')
    pat = re.compile(r'0*42(8[01])[0-9a-fA-F]{3}')
    shown = 0
    for ln in t:
        if pat.search(ln):
            print(ln)
            shown += 1
            if shown > int(sys.argv[2]) if len(sys.argv) > 2 else 400:
                break


def trace_ranges():
    """Histogram of MMIO addresses in the EG boot trace by 4K page."""
    t = (D1 / 'eg_boot_mmio_trace.txt').read_text(encoding='utf-8', errors='replace').splitlines()
    print(t[:12])
    import collections
    c = collections.Counter()
    for ln in t:
        for m in re.finditer(r'0x([0-9a-fA-F]{8})', ln):
            v = int(m.group(1), 16)
            if 0x04000000 <= v < 0x30000000:
                c[v & ~0xFFF] += 1
    for k, n in sorted(c.items()):
        print(f'{k:08x} {n}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'bin':
        dump_bin(sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16) if len(sys.argv) > 4 else None,
                 int(sys.argv[5], 16) if len(sys.argv) > 5 else None)
    elif cmd == 'clksel':
        clksel_map()
    elif cmd == 'trace':
        trace()
    elif cmd == 'ranges':
        trace_ranges()
