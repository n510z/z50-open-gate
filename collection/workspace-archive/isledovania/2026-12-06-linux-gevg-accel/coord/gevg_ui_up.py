# Coordinator check 2: what in the stock UI reaches GEVG; IRQ/task section formats.
import json, sys
from collections import Counter
d = json.load(open(sys.argv[1], encoding="utf-8"))
nodes = d["nodes"]
def mod(a):
    n = nodes.get(a); return (n.get("module") or "None") if n else "?"
def name(a):
    n = nodes.get(a); return n["name"] if n else a
def up(start, levels=5, show=18):
    frontier = {start}; seen = {start}
    for lvl in range(1, levels + 1):
        nxt = set()
        for f in frontier:
            for c, kind in nodes[f]["callers"]:
                if c not in seen:
                    seen.add(c); nxt.add(c)
        cnt = Counter(mod(x) for x in nxt)
        print(f"   L{lvl}: {len(nxt)} callers; " + ", ".join(f"{m}={k}" for m, k in cnt.most_common(10)))
        for x in sorted(nxt)[:show]:
            print(f"        {x} {name(x):26s} [{mod(x)}]")
        if len(nxt) > show: print(f"        ... +{len(nxt)-show}")
        frontier = nxt
        if not frontier: break
for fn in sys.argv[2:]:
    n = nodes.get(fn)
    print(f"\n== UP from {fn} {name(fn)} [{mod(fn)}] callers={[c for c,_ in n['callers']] if n else None}")
    up(fn)
irq = d.get("irq")
print("\n== irq section type:", type(irq).__name__, "len", len(irq) if hasattr(irq,'__len__') else '')
if isinstance(irq, dict):
    ks = list(irq.keys()); print("  keys sample:", ks[:12])
    for k in ks[:3]: print("  ", k, json.dumps(irq[k])[:300])
elif isinstance(irq, list):
    for v in irq[:3]: print("  ", json.dumps(v)[:300])
    for v in irq:
        s = json.dumps(v).lower()
        if "gevg" in s or "1052" in s: print("  GEVG-ish:", json.dumps(v)[:300])
t = d.get("tasks")
print("\n== tasks section type:", type(t).__name__)
if isinstance(t, dict):
    ks = list(t.keys()); print("  keys sample:", ks[:12])
    for k in ks:
        s = json.dumps(t[k]).lower()
        if "1052" in s or "1051" in s or "1050" in s or "104f" in s or "104e" in s: print("  ", k, json.dumps(t[k])[:300])
elif isinstance(t, list):
    for v in t[:3]: print("  ", json.dumps(v)[:300])
