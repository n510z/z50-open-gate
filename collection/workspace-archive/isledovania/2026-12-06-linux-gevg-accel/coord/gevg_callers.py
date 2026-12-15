# Coordinator check: who uses the stock GEVG library (module 0x1052) in the Z50 EG C2.60 decompile.
# Usage: python -I gevg_callers.py <callgraph.json> [levels]
import json
import sys
from collections import Counter, defaultdict

path = sys.argv[1]
LEVELS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
d = json.load(open(path, encoding="utf-8"))
nodes = d["nodes"]
GEVG_MOD = "modules/gen/0x1052"


def mod(a):
    n = nodes.get(a)
    return (n.get("module") or "None") if n else "?"


def name(a):
    n = nodes.get(a)
    return n["name"] if n else a


gevg = sorted(a for a, n in nodes.items() if n.get("module") == GEVG_MOD)
print(f"GEVG module functions: {len(gevg)}  range {gevg[0]}..{gevg[-1]}")

# 1. external callers of the module
ext = defaultdict(set)   # caller -> set(gevg callees)
for a in gevg:
    for c, kind in nodes[a]["callers"]:
        if mod(c) != GEVG_MOD:
            ext[c].add(a)
print(f"\n== EXTERNAL CALLERS of the GEVG module: {len(ext)} functions")
bymod = Counter(mod(c) for c in ext)
for m, k in bymod.most_common():
    print(f"  {k:4d}  {m}")
print("\n-- each external caller: module, name, -> gevg entry points")
for c in sorted(ext, key=lambda x: (mod(x), x)):
    entries = ", ".join(name(e) for e in sorted(ext[c])[:6])
    more = "" if len(ext[c]) <= 6 else f" (+{len(ext[c]) - 6})"
    print(f"  {c} {name(c):28s} [{mod(c)}] -> {entries}{more}")

# 2. walk up from the submit function and the server loop
def up(start, levels):
    frontier = {start}
    seen = {start}
    for lvl in range(1, levels + 1):
        nxt = set()
        for f in frontier:
            for c, kind in nodes[f]["callers"]:
                if c not in seen:
                    seen.add(c)
                    nxt.add(c)
        cnt = Counter(mod(x) for x in nxt)
        print(f"   level {lvl}: {len(nxt)} callers; modules: " +
              ", ".join(f"{m}={k}" for m, k in cnt.most_common(12)))
        for x in sorted(nxt)[:14]:
            print(f"        {x} {name(x):28s} [{mod(x)}] out={nodes[x]['out_degree']}")
        if len(nxt) > 14:
            print(f"        ... +{len(nxt) - 14} more")
        frontier = nxt
        if not frontier:
            break


for title, fn in [("submit FUN_10526c76", "0x10526c76"),
                  ("server step FUN_10527604", "0x10527604"),
                  ("IRQ-registered handlers check", None)]:
    if fn is None:
        break
    n = nodes.get(fn)
    print(f"\n== UP from {title}: callers={n['callers'] if n else None}")
    up(fn, LEVELS)

# 3. IRQ registrations for GEVG (firmware INTID = SPI + 32 -> 129/130/131)
print("\n== IRQ section for GEVG (SPI 97/98/99 -> firmware 0x81/0x82/0x83):")
irq = d.get("irq")
if isinstance(irq, dict):
    for k, v in irq.items():
        ks = str(k).lower()
        if ks in ("0x81", "0x82", "0x83", "129", "130", "131"):
            print("  ", k, v)
elif isinstance(irq, list):
    for v in irq:
        s = json.dumps(v).lower()
        if any(t in s for t in ("0x81", "0x82", "0x83", "gevg")):
            print("  ", v)
else:
    print("   (irq section of unexpected type)", type(irq))

# 4. tasks that mention the GEVG module
print("\n== TASKS touching the GEVG module:")
for t in (d.get("tasks") or []):
    s = json.dumps(t).lower()
    if "0x1052" in s or "10527" in s or "10526" in s:
        print("  ", json.dumps(t)[:400])
