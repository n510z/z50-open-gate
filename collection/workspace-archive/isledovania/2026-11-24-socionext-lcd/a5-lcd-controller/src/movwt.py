#!/usr/bin/env python -I
# Find Thumb-2 movw/movt pairs (and pc-relative literal loads) producing a 32-bit constant.
import bisect, json, struct, sys
sys.stdout.reconfigure(encoding="utf-8")
d = open("eg1630_026000.bi", "rb").read()
BASE = 0x10020000
f = json.load(open("callgraph4.json.funcs.json", encoding="utf-8"))
starts = sorted(int(k, 16) for k in f)
def owner(a):
    i = bisect.bisect_right(starts, a) - 1
    return (starts[i], f["%08x" % starts[i]]) if i >= 0 else (None, "?")
def imm(hw1, hw2):
    return ((hw1 & 0xF) << 12) | (((hw1 >> 10) & 1) << 11) | (((hw2 >> 12) & 7) << 8) | (hw2 & 0xFF)
def scan_pair(const):
    lo, hi = const & 0xFFFF, const >> 16
    out = []
    for i in range(0, len(d) - 6, 2):
        hw1 = d[i] | (d[i+1] << 8)
        if (hw1 & 0xFBF0) != 0xF240 or imm(hw1, 0) != lo:
            continue
        rd = (hw1 >> 8) & 0xF
        hw2 = d[i+2] | (d[i+3] << 8)
        if (hw2 & 0xFBF0) == 0xF2C0 and ((hw2 >> 8) & 0xF) == rd and imm(hw2, 0) == hi:
            out.append(BASE + i)
    return out
def scan_lit(const):
    key = struct.pack("<I", const)
    out, pos = [], d.find(key)
    while pos != -1:
        va = pos + BASE
        if va < 0x11D00000 or va > 0x11E00000:   # outside the data blob
            out.append(va)
        pos = d.find(key, pos + 1)
    return out
for arg in sys.argv[1:]:
    const = int(arg, 16)
    for kind, hits in (("movw/movt", scan_pair(const)), ("literal", scan_lit(const))):
        funs = {}
        for va in hits:
            o = owner(va)
            funs.setdefault(o, []).append("0x%08x" % va)
        print("0x%08X %-9s: %d sites%s" % (const, kind, len(hits),
              "" if not funs else " -> " + "; ".join("%08x %s(%s)" % (o[0] or 0, o[1], ",".join(w[:2])) for o, w in sorted(funs.items(), key=lambda kv: kv[0][0] or 0)[:8])))
