#!/usr/bin/env python3
"""Build the short relevance-tagged table fragment (table-fragment.md) from the
raw GitHub search JSON of the "nikon" (sort=updated) scan of 2026-12-03,
comparing against the previous scan list and the local sources mirror.

Required inputs (CLI arguments or environment variables):
  --base DIR      scan folder containing raw/page1.json and raw/page2.json
                  (env Z50_A3_BASE); the output file is written here
  --old FILE      the previous scan list "list.txt" of 2026-11-22
                  (env Z50_A3_OLD_LIST)
  --sources DIR   the local sources mirror used to mark already-downloaded
                  repos (env Z50_SOURCES_DIR)

Usage:
  python mk_table.py --base <dir> --old <file> --sources <dir>

Standard library only.
"""
import argparse, json, os, re

ap = argparse.ArgumentParser(description="Build table-fragment.md from the raw A3 scan JSON.")
ap.add_argument("--base", default=os.environ.get("Z50_A3_BASE"), help="scan folder with raw/page1.json, raw/page2.json (env Z50_A3_BASE)")
ap.add_argument("--old", default=os.environ.get("Z50_A3_OLD_LIST"), help="previous scan list.txt (env Z50_A3_OLD_LIST)")
ap.add_argument("--sources", default=os.environ.get("Z50_SOURCES_DIR"), help="local sources mirror (env Z50_SOURCES_DIR)")
args = ap.parse_args()

missing = [name for name, val in (("--base", args.base), ("--old", args.old), ("--sources", args.sources)) if not val]
if missing:
    ap.error("missing required inputs: " + ", ".join(missing)
             + " (pass them as arguments or set Z50_A3_BASE / Z50_A3_OLD_LIST / Z50_SOURCES_DIR)")

BASE = args.base
OLD = args.old

items = []
for p in ("page1", "page2"):
    d = json.load(open(f"{BASE}/raw/{p}.json", encoding="utf-8"))
    items += d["items"]
seen, uniq = set(), []
for it in items:
    if it["full_name"] in seen: continue
    seen.add(it["full_name"]); uniq.append(it)

old = {}
for ln in open(OLD, encoding="utf-8", errors="replace").read().splitlines():
    m = re.match(r"\s*\d+\.\s+(\S+)\s+\|", ln)
    if m: old[m.group(1)] = True

SRC = set(os.listdir(args.sources))

def in_src(full):
    o, r = full.split("/")
    return (f"{o}_{r}" in SRC) or (f"{o}_--_{r}" in SRC) or (r in SRC)

# keyword tagging for relevance
FW = re.compile(r"firmware|patch|hack|custom fw|extension|qemu|emulat|reverse|open.?gate|bitrate|n-raw|prores|raw video|sapp|bootloader|decrypt|jailbr|unlock|teardown|decompil|side.?load|fenestra|nkpack|ROM|brick|IBIS|pixel shift|trap focus|star.?eater|noise reduction|ISP|N-Log|shutter", re.I)

lines = []
for i, it in enumerate(uniq, 1):
    full = it["full_name"]
    lang = (it.get("language") or "-")[:10]
    st = it.get("stargazers_count", 0)
    pu = (it.get("pushed_at") or "")[:10]
    tags = []
    if full not in old: tags.append("NEW")
    if in_src(full): tags.append("S")
    desc = (it.get("description") or "").replace("|", "/").replace("\n", " ").strip()
    rel = "П" if FW.search(full + " " + desc) else ""
    lines.append(f"| {i} | `{full}`{'/'.join(tags)} | {rel} | {lang} | {st} | {pu} | {desc[:90]} |")

hdr = ("| № | Репо (NEW=нет в топ-100 от 22.11, S=уже в sources) | П=прошивочно | Язык | ★ | Pushed | Описание (обрезано) |\n"
       "|---|---|---|---|---|---|---|\n")
open(f"{BASE}/table-fragment.md", "w", encoding="utf-8").write(hdr + "\n".join(lines) + "\n")
print("rows:", len(lines), "| прошивочно-помеченных:", sum(1 for l in lines if " | П |" in l))
