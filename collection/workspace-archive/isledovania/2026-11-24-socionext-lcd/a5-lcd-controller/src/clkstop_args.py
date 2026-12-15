#!/usr/bin/env python -I
# List every call of FUN_1020681a (CLKSTOP gate helper) with the constants passed in r1 (id) and r2 (on/off),
# taken from the last "movs rX,#imm" before the BL. Read-only on the image.
import bisect, json, sys
sys.stdout.reconfigure(encoding="utf-8")
d = open("eg1630_026000.bi", "rb").read()
BASE = 0x10020000
funcs = {int(k, 16): v for k, v in json.load(open("callgraph4.json.funcs.json", encoding="utf-8")).items()}
starts = sorted(funcs)
def owner(a):
    i = bisect.bisect_right(starts, a) - 1
    return funcs[starts[i]] if i >= 0 else "?"
def bl(a):
    o = a - BASE
    hw1 = d[o] | (d[o+1] << 8); hw2 = d[o+2] | (d[o+3] << 8)
    if (hw1 & 0xF800) != 0xF000 or (hw2 & 0xD000) != 0xD000: return None
    s = (hw1 >> 10) & 1; j1 = (hw2 >> 13) & 1; j2 = (hw2 >> 11) & 1
    off = (s << 24) | ((1-(j1^s)) << 23) | ((1-(j2^s)) << 22) | ((hw1 & 0x3FF) << 12) | ((hw2 & 0x7FF) << 1)
    if s: off -= 1 << 25
    return (BASE + o + 4 + off) if (hw2 & 0x1000) else None
def last_imm(a, reg):
    """value of the last 'movs reg,#imm' (0x2000|reg<<8) before address a, scanning back up to 40 halfwords"""
    for k in range(2, 82, 2):
        o = a - BASE - k
        if o < 0: break
        hw = d[o] | (d[o+1] << 8)
        if (hw & 0xF800) == 0x2000 and ((hw >> 8) & 7) == reg:
            return hw & 0xFF
    return None
TARGET = 0x1020681a
sites = []
for o in range(0, len(d) - 3, 2):
    hw1 = d[o] | (d[o+1] << 8)
    if (hw1 & 0xF800) != 0xF000: continue
    a = BASE + o
    if bl(a) == TARGET:
        sites.append(a)
rows = {}
for a in sites:
    f = owner(a)
    rows.setdefault(f, []).append((last_imm(a, 1), last_imm(a, 2)))
for f in sorted(rows):
    print("%-22s %s" % (f, "  ".join("(id=%s,on=%s)" % (hex(i) if i is not None else "?", on) for i, on in rows[f])))
print("call sites:", len(sites))
