# Coordinator check 4: GEVG library proper and its consumers in the Z50 EG decompile.
# L = functions from which a GEVG register helper is reachable through CALLEES (forward).
# E = callers of L from outside L.  Then one/two levels above E, summarised by named modules.
# Usage: python -I gevg_lib.py <callgraph.json>
import json
import sys
from collections import Counter, defaultdict

cg = json.load(open(sys.argv[1], encoding="utf-8"))
nodes = cg["nodes"]
H = {"0x10526ff0", "0x1052705c"}          # verified register write/read helpers (0x20180000)


def mod(a):
    n = nodes.get(a)
    return (n.get("module") or "None") if n else "?"


def name(a):
    n = nodes.get(a)
    return n["name"] if n else a


# L via reverse BFS over callers, without restriction (paths from an API function to the helpers
# may run through thunks outside the bucket)
L = set(H)
q = list(H)
while q:
    f = q.pop()
    for c, kind in nodes.get(f, {"callers": []})["callers"]:
        if c not in L:
            L.add(c)
            q.append(c)
# the task loop / init path makes everything above reachable; cut at the known server boundary
CUT = {"0x10526c02", "0x105270d4", "0x10527604"}
print(f"L (reach helpers via callees): {len(L)} functions; modules: " +
      ", ".join(f"{m}={k}" for m, k in Counter(mod(x) for x in L).most_common()))
cut_reach = set()
stack = list(CUT)
while stack:                                # everything above the server task is not "the library API"
    f = stack.pop()
    for c, _ in nodes.get(f, {"callers": []})["callers"]:
        if c not in cut_reach and c not in L:
            cut_reach.add(c)
            stack.append(c)
print(f"above the server task (not library API): {len(cut_reach)}")
Lapi = {x for x in L if x not in CUT and mod(x) in ("modules/gen/0x1052",)}
print(f"LAPI (library API, bucket 0x1052 only): {len(Lapi)}  range {min(Lapi)}..{max(Lapi)}")
outside = sorted(x for x in L if mod(x) not in ("modules/gen/0x1052",))
print(f"L members outside the bucket: {len(outside)}: " + ", ".join(f"{x}[{mod(x)}]" for x in outside[:40]))

# E: direct external callers of LAPI
E = defaultdict(set)
for f in Lapi:
    for c, _ in nodes[f]["callers"]:
        if c not in L:
            E[c].add(f)
print(f"\nE: external callers of the GEVG library API: {len(E)}; by module: " +
      ", ".join(f"{m}={k}" for m, k in Counter(mod(x) for x in E).most_common()))

# which API entry points are the most used, and who uses them
use = Counter()
for c, s in E.items():
    for f in s:
        use[f] += 1
print("\nmost used API entry points:")
for f, k in use.most_common(30):
    print(f"   {f} {name(f):14s} used by {k}")

# levels above E
for lvl in (1, 2, 3, 4, 5):
    cur = set(E)
    seen = set(E)
    for _ in range(lvl):
        nxt = set()
        for f in cur:
            for c, _ in nodes.get(f, {"callers": []})["callers"]:
                if c not in seen:
                    seen.add(c)
                    nxt.add(c)
        cur = nxt
    named = Counter(mod(x) for x in cur if mod(x) not in ("None",) and not mod(x).startswith("modules/gen/"))
    print(f"\nlevel +{lvl} above E: {len(cur)} functions; named modules: " +
          ", ".join(f"{m}={k}" for m, k in named.most_common(25)))
    if lvl <= 2:
        for x in sorted(cur, key=lambda y: (mod(y), y))[:70]:
            print(f"      {x} {name(x):22s} [{mod(x)}]")
        if len(cur) > 70:
            print(f"      ... +{len(cur) - 70}")

# named-module direct users (services/*), full list
print("\nnamed-module direct users in E:")
for c in sorted(E, key=lambda x: (mod(x), x)):
    if not mod(c).startswith("modules/gen/") and mod(c) != "None":
        print(f"   {c} {name(c):18s} [{mod(c)}] -> {', '.join(sorted(name(f) for f in E[c]))}")

# IRQ registrations from L
print("\nIRQ registrations inside L:")
for v in cg.get("irq", []):
    if v.get("registrar") in L or v.get("dispatcher") in L:
        print("   ", json.dumps(v), "-> SPI", v["intid"] - 32, "dispatcher module", mod(v["dispatcher"]))
