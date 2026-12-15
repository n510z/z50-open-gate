import json, re, io, sys, datetime

BASE = r"Z:/proshivka/isledovania/2026-12-03-github-round/a3-nikon-search"
OLD  = r"Z:/proshivka/.tmp_gh_nikon/list.txt"
SOURCES = r"Z:/proshivka/mv10/sources"

# --- 1. new results ---
items = []
for p in ("page1", "page2"):
    d = json.load(open(f"{BASE}/raw/{p}.json", encoding="utf-8"))
    items += d["items"]
seen, uniq = set(), []
for it in items:
    fn = it["full_name"]
    if fn in seen: continue
    seen.add(fn); uniq.append(it)

def trunc(s, n):
    s = (s or "").replace("\n", " ").strip()
    return (s[:n] + "…") if len(s) > n else s

rows = []
for it in uniq:
    rows.append({
        "full": it["full_name"],
        "lang": it.get("language") or "-",
        "stars": it.get("stargazers_count", 0),
        "pushed": (it.get("pushed_at") or "")[:10],
        "desc": trunc(it.get("description"), 160),
        "url": it["html_url"],
        "archived": it.get("archived", False),
        "size_kb": it.get("size", 0),
    })

# --- 2. old scan ---
old = {}
lines = open(OLD, encoding="utf-8", errors="replace").read().splitlines()
for ln in lines:
    m = re.match(r"\s*(\d+)\.\s+(\S+)\s+\|\s+lang=(\S+)\s+\|\s+stars=(\d+)\s+\|\s+pushed=(\S+)", ln)
    if m:
        old[m.group(2)] = {"stars": int(m.group(4)), "pushed": m.group(5)}

# --- 3. sources dirs ---
import os
src = set()
try:
    src = set(os.listdir(SOURCES))
except Exception as e:
    print("sources ls fail:", e)

def in_sources(full):
    o, r = full.split("/")
    cands = [f"{o}_{r}", f"{o}_--_{r}", r, o]
    for c in cands:
        if c in src: return c
    return None

old_names = set(old)
for it in rows:
    it["in_old"] = it["full"] in old_names
    it["in_src"] = in_sources(it["full"])
    it["star_delta"] = it["stars"] - old[it["full"]]["stars"] if it["full"] in old else None
    it["pushed_old"] = old[it["full"]]["pushed"] if it["full"] in old else None

new = [r for r in rows if not r["in_old"]]
upd = [r for r in rows if r["in_old"] and r["pushed"] != r["pushed_old"]]

print(f"TOTAL unique: {len(rows)} | NEW vs 22.11: {len(new)} | UPDATED pushed: {len(upd)}")
print(f"total_count search: 1998")

# --- 4. write full table ---
out = io.StringIO()
w = out.write
w("# A3: GitHub «nikon» sort=updated — топ-200 свежеобновлённых, скан 2026-12-03\n\n")
w("Метод: GitHub REST API `search/repositories?q=nikon&sort=updated&order=desc&per_page=100&page=1..2` ")
w("(эквивалент поисковых страниц 1–20). total_count=1998. Сырой JSON: `raw/page1.json`, `raw/page2.json`.\n\n")
w(f"Новых относительно 22.11 (list.txt, топ-100): **{len(new)}**. Обновившихся по pushed_at: **{len(upd)}**.\n\n")
w("Легенда: ✱NEW = нет в скане 22.11; [S] = папка уже есть в mv10/sources.\n\n")
w("| № | Репо | Язык | ★ | Pushed | Описание |\n|---|---|---|---|---|---|\n")
for i, r in enumerate(rows, 1):
    tag = ""
    if not r["in_old"]: tag += " ✱NEW"
    if r["in_src"]: tag += " [S]"
    star = str(r["stars"])
    if r["star_delta"]: star += f" (+{r['star_delta']})"
    desc = r["desc"].replace("|", "/")
    w(f"| {i} | `{r['full']}`{tag} | {r['lang']} | {star} | {r['pushed']} | {desc} |\n")

open(f"{BASE}/data-top200-ru.md", "w", encoding="utf-8").write(out.getvalue())
print("data-top200-ru.md written")

# --- 5. short list of new + updated for follow-up ---
with open(f"{BASE}/new-and-updated.txt", "w", encoding="utf-8") as f:
    f.write("== NEW (not in 22.11 top-100) ==\n")
    for r in new:
        f.write(f"{r['full']} | {r['lang']} | star={r['stars']} | pushed={r['pushed']} | {r['desc']}\n")
    f.write("\n== UPDATED pushed_at vs 22.11 ==\n")
    for r in upd:
        f.write(f"{r['full']} | {r['lang']} | star={r['stars']} (+{r['star_delta']}) | pushed {r['pushed_old']}->{r['pushed']} | {r['desc']}\n")
print("new-and-updated.txt written")
