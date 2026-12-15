import json, re

BASE = r"Z:/proshivka/isledovania/2026-12-03-github-round/a3-nikon-search"
OLD  = r"Z:/proshivka/.tmp_gh_nikon/list.txt"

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

SRC = set()
import os
SRC = set(os.listdir(r"Z:/proshivka/mv10/sources"))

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
