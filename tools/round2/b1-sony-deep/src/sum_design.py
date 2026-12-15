#!/usr/bin/env python3
"""Summarize ArcaneLantern design JSON: counts by kind, sample sites per kind, meta."""
import json, sys, collections

path = sys.argv[1]
d = json.load(open(path, encoding="utf-8"))
print("== keys:", list(d.keys()))
for k in ("design", "title", "build", "generated_by"):
    if k in d:
        print(f"{k}: {str(d[k])[:200]}")
pats = d.get("patches") or d.get("sites") or []
print("total entries:", len(pats))
kinds = collections.Counter(p.get("kind", "?") for p in pats)
print("kinds:", dict(kinds))
bins = collections.Counter(p.get("binary", "?") for p in pats)
print("binaries:", dict(bins))
shown = set()
import re
def want(kind):
    # show first site of each kind, plus any kind containing rate/bit/gop/si/intra/level/profile
    if kind in shown:
        return False
    return True
for p in pats:
    kind = p.get("kind", "?")
    if want(kind):
        shown.add(kind)
        s = json.dumps(p, ensure_ascii=False)
        print(f"--- kind={kind}: {s[:600]}")
# also show entries whose note mentions rate/bit/gop/intra/S-I/level
print("==== rate/gop/intra/level mentions ====")
n = 0
for p in pats:
    note = str(p.get("note", "")) + " " + str(p.get("label", ""))
    if re.search(r"300|bit rate|bitrate|Mbps|GOP|gop|intra|S-I|level|Level|all-I|All-I", note):
        n += 1
        if n <= 25:
            print("-", json.dumps({k: p[k] for k in p if k in ("kind","file_off","va","ram_address","old","new","note","label","count","table")}, ensure_ascii=False)[:420])
print("total rate/gop notes:", n)
for k in ("summary", "while_applied", "notes"):
    if k in d:
        print(f"== {k}:", json.dumps(d[k], ensure_ascii=False)[:900])
