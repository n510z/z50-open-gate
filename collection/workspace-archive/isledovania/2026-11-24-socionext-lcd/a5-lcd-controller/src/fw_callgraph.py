#!/usr/bin/env python -I
# -*- coding: utf-8 -*-
"""Static call graph of the Z50 stock firmware (EG1630 C2.60, base 0x10020000).

Decodes every Thumb-2 BL instruction of the image and reports, for a list of target
functions, the call sites and their containing functions (by the file names of the
Ghidra export), two levels up.

Usage:
  python -I fw_callgraph.py <image.bi> <decompiled_root> <out_json> <target> [<target> ...]
Targets are function start addresses (hex, with or without 0x) or FUN_xxxxxxxx names.
The function index (start -> name) is cached in <out_json>.funcs.json.

The image is only read. The decompiled tree is only listed (depth 3), never modified.
"""
import bisect
import json
import os
import re
import sys

BASE = 0x10020000
NAME_RE = re.compile(r"^([0-9a-f]{8})_(.+)\.c$")


def build_index(root, cache):
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            funcs = json.load(f)
        return {int(k, 16): v for k, v in funcs.items()}
    funcs = {}
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath[len(root):].count(os.sep)
        if depth >= 2:
            dirnames[:] = []
        for fn in filenames:
            m = NAME_RE.match(fn)
            if m:
                start = int(m.group(1), 16)
                name = m.group(2)
                cur = funcs.get(start)
                # keep the most descriptive name (named symbols beat FUN_xxx)
                if cur is None or (cur.startswith("FUN_") and not name.startswith("FUN_")):
                    funcs[start] = name
    with open(cache, "w", encoding="utf-8") as f:
        json.dump({"%08x" % k: v for k, v in sorted(funcs.items())}, f, ensure_ascii=False, indent=0)
    return funcs


def decode_bl(data):
    """Yield (addr, target, kind) for each Thumb-2 BL / BLX (immediate).

    BL : 11110 S imm10 | 11 J1 1 J2 imm11   -> target = pc + 4 + off
    BLX: 11110 S imm10H | 11 J1 0 J2 imm10L 0 -> target = (pc + 4) & ~3 + off
    pc + 4 is the address of the first halfword plus four.
    """
    n = len(data) - 3
    for i in range(0, n, 2):
        hw1 = data[i] | (data[i + 1] << 8)
        if (hw1 & 0xF800) != 0xF000:
            continue
        hw2 = data[i + 2] | (data[i + 3] << 8)
        if (hw2 & 0xD000) != 0xD000:
            continue
        s = (hw1 >> 10) & 1
        j1 = (hw2 >> 13) & 1
        j2 = (hw2 >> 11) & 1
        i1 = 1 - (j1 ^ s)
        i2 = 1 - (j2 ^ s)
        imm10 = hw1 & 0x3FF
        pc = BASE + i + 4
        if hw2 & 0x1000:	# BL: 11 J1 1 J2 imm11  (bit 12 is the fixed '1')
            off = (s << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | ((hw2 & 0x7FF) << 1)
            kind = "BL"
        else:
            imm10l = (hw2 >> 1) & 0x3FF
            off = (s << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | (imm10l << 1)
            pc &= ~3
            kind = "BLX"
        if s:
            off -= 1 << 25
        yield BASE + i, pc + off, kind


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    image, root, out_json = sys.argv[1:4]
    wanted = sys.argv[4:]
    funcs = build_index(root, out_json + ".funcs.json")
    starts = sorted(funcs)
    by_name = {v: k for k, v in funcs.items()}

    def owner(addr):
        i = bisect.bisect_right(starts, addr) - 1
        if i < 0:
            return None
        st = starts[i]
        return st, funcs[st], addr - st

    def resolve(t):
        if t.lower().startswith("fun_"):
            if t in by_name:
                return by_name[t]
            a = int(t[4:], 16)
            if a in funcs or a & 1:
                return a & ~1
            return a
        return int(t, 16) & ~1

    targets = {}
    for t in wanted:
        targets[resolve(t)] = t

    def real_target(t, depth=0):
        """follow Ghidra thunks/veneers up to four levels: any name containing FUN_xxxxxxxx"""
        nm = funcs.get(t, "")
        if nm.startswith("thunk_") and depth < 4:
            m = re.search(r"FUN_([0-9a-f]{8})", nm)
            if m:
                a = int(m.group(1), 16) & ~1
                if a != t:
                    return real_target(a, depth + 1)
        return t

    with open(image, "rb") as f:
        data = f.read()
    calls = {}       # target -> [call sites]
    callers = {}     # caller func start -> set(callee)
    for addr, tgt, kind in decode_bl(data):
        o = owner(addr)
        if o is None:
            continue
        tgt = real_target(tgt)
        calls.setdefault(tgt, []).append((addr, o, kind))
        callers.setdefault(o[0], set()).add(tgt)

    def describe(st):
        if st is None:
            return "?"
        return "0x%08x %s" % (st, funcs.get(st, "?"))

    result = {}
    for tgt, label in targets.items():
        sites = calls.get(tgt, [])
        entry = {"target": "0x%08x" % tgt, "name": funcs.get(tgt, "?"), "direct_callers": []}
        seen = {}
        for addr, (st, nm, off), kind in sites:
            seen.setdefault(st, []).append("0x%08x(+0x%x)%s" % (addr, off, kind))
        for st, where in sorted(seen.items()):
            lvl2 = []
            for st2, tset in callers.items():
                if st in tset:
                    lvl2.append(describe(st2))
            entry["direct_callers"].append({
                "caller": describe(st), "sites": where,
                "callers_of_caller": sorted(set(lvl2))})
        # function pointers: words equal to target|1 anywhere in the image
        ptr = []
        needle = ("%08x" % (tgt | 1)).encode()
        raw = data
        key = int.to_bytes(tgt | 1, 4, "little")
        pos = raw.find(key)
        while pos != -1 and len(ptr) < 40:
            ptr.append("0x%08x" % (BASE + pos))
            pos = raw.find(key, pos + 1)
        entry["pointer_words_to_target"] = ptr
        result[label] = entry

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    sys.stdout.reconfigure(encoding="utf-8")
    print("functions indexed: %d" % len(funcs))
    for label, e in result.items():
        print("\n== %s -> %s  (%s)" % (e["target"], e["name"], label))
        print("   direct BL call sites: %d" % sum(len(c["sites"]) for c in e["direct_callers"]))
        for c in e["direct_callers"]:
            print("   from %s at %s" % (c["caller"], ", ".join(c["sites"][:6])))
            for up in c["callers_of_caller"][:12]:
                print("        <- called by %s" % up)
        print("   words equal to target|1 in image: %s" % (", ".join(e["pointer_words_to_target"][:12]) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
