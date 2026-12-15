#!/usr/bin/env python3
"""Pin table of EG (record base 0xC180230C in RAM .data, 0x38 bytes per pin id):
  {id, pin, data_reg, dir_reg, func_reg(0 = pin cannot take a peripheral function), PUDER, PUDCR,
   pull_table, irq_enabled, ext_irq, event, handler}
Prints P<port>.<pin> for every id and flags the ids requested on the command line (hex)."""
import sys, struct
sys.path.insert(0, r'Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a3-lcd-power')
import relib

src, base = relib.load('eg')
BASE = 0xC180230C


def table(n=0xB0):
    out = {}
    for k in range(n):
        w = struct.unpack_from('<14I', src, BASE + k * 0x38 - 0xAFAF29EC - base)
        port = (w[2] - 0x04282000) // 4 if 0x04282000 <= w[2] < 0x04282040 else None
        func = (w[4] - 0x04282200) // 4 if 0x04282200 <= w[4] < 0x04282240 else None
        out[k] = dict(id=w[0], pin=w[1], port=port, func=func is not None, pud=w[5] != 0,
                      irq_en=w[8], ext_irq=w[9], ev=w[10], handler=w[11])
    return out


if __name__ == '__main__':
    t = table()
    assert all(t[k]['id'] == k for k in t), 'record base wrong'
    want = {int(a, 16) for a in sys.argv[1:]}
    for k, r in t.items():
        mark = '  <==' if k in want else ''
        if r['port'] is None:
            print(f"id={k:#04x} (no port) pin={r['pin']} {r}")
            continue
        print(f"id={k:#04x} P{r['port']}.{r['pin']:<2d} func_capable={int(r['func'])} pud={int(r['pud'])} "
              f"irq_en={r['irq_en']} ext_irq={r['ext_irq']} ev={r['ev']:#x} handler={r['handler']:#x}{mark}")
