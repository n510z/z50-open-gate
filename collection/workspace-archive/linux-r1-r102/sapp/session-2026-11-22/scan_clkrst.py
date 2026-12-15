"""Callers of EG gpio_power_bits (0x101D9250, alias word 1) / gpio_power_bits2 (0x101D9288, alias word 0).
desc = (register index << 16) | bit; registers 0x04281038 + 4*index; alias table RAM 0xC1806D14 from 0x11D14328."""
import importlib.util
import sys

spec = importlib.util.spec_from_file_location(
    'sc2', r'Z:\proshivka\mv10\tmp\usb43-fix-2026-11-21\clkmap\scan_callers2.py')
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)

HELP = {0x101D9250: 'bits(+0x200 alias)', 0x101D9288: 'bits2(+0x100 alias)'}
STOCK = [0x00860b00, 0x0f070052, 0xdd900900, 0xb03db08a, 0x00000080, 0x300bbbbb]
SAPP = [0, 0, 0x800, 0x00200000, 0, 0]
found = sc.find_callers(set(HELP))
rows = []
for t in sorted(found):
    for a, state in found[t]:
        r0, r1, r2 = sc.args_at(a, state)
        rows.append((r1 if r1 is not None else 1 << 40, a, t, r1, sc.module_of(a)))
for _, a, t, r1, mod in sorted(rows):
    if r1 is None or r1 >= 1 << 32:
        print(f'@{a:08x} {HELP[t]:20} desc=?        {mod}')
        continue
    idx, bit = (r1 & 0xfffff) >> 16, r1 & 0xff
    reg = 0x04281038 + 4 * idx
    s = 'stock=%d sapp=%d' % ((STOCK[idx] >> bit) & 1, (SAPP[idx] >> bit) & 1) if idx < 6 and bit < 32 else ''
    print(f'@{a:08x} {HELP[t]:20} desc=0x{r1:08x} -> 0x{reg:08x} bit{bit:<2} {s} {mod}')
