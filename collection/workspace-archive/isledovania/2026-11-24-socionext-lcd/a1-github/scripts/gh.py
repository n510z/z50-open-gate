#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GitHub helper (stdlib only, unauthenticated).

  python -I gh.py search   --batch FILE [--outdir DIR]      # one query per line: tag|sort|pages|query
  python -I gh.py search   --q "QUERY" [--sort updated] [--pages 1] [--tag NAME] [--outdir DIR]
  python -I gh.py user     --user NAME [--type owner] [--outdir DIR]
  python -I gh.py repo     --full Owner/repo [--outdir DIR]
  python -I gh.py tree     --full Owner/repo [--outdir DIR]
  python -I gh.py readme   --full Owner/repo [--branch BRANCH] [--outdir DIR]

Search API (unauthenticated): 10 requests/min -> we keep <= 8 per rolling 65 s.
Core API: 60/hour -> used only by `user`, `repo`, `tree`.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gh_state.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) research-fetch/1.0"
SEARCH_MIN_GAP = 6.6


def _load_state():
    try:
        with open(STATE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"search_ts": []}


def _save_state(st):
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(st, fh)


def throttle_search():
    st = _load_state()
    now = time.time()
    ts = [t for t in st.get("search_ts", []) if now - t < 75]
    if len(ts) >= 8:
        wait = 75 - (now - ts[0]) + 0.5
        sys.stdout.write("search throttle: sleeping %.1fs\n" % wait)
        sys.stdout.flush()
        time.sleep(wait)
        now = time.time()
        ts = [t for t in ts if now - t < 75]
    ts.append(now)
    st["search_ts"] = ts
    _save_state(st)
    sys.stdout.flush()


def http_get(url, tries=2, timeout=25, accept="application/vnd.github+json"):
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            body = exc.read()[:400]
            last = "HTTP %s %s" % (exc.code, body.decode("utf-8", "replace"))
            if exc.code in (403, 404, 422, 451):
                break
        except Exception as exc:  # network
            last = "%s: %s" % (type(exc).__name__, exc)
        if attempt + 1 < tries:
            time.sleep(2)
    raise RuntimeError(last or "request failed")


def _known():
    path = os.environ.get("GH_KNOWN")
    if not path or not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return set(ln.strip().lower() for ln in fh if ln.strip())


def cmd_search(query, sort, pages, tag, outdir):
    all_items = []
    total = None
    for page in range(1, pages + 1):
        throttle_search()
        params = {"q": query, "sort": sort, "order": "desc", "per_page": 30, "page": page}
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(params)
        try:
            data, hdr = http_get(url)
        except RuntimeError as exc:
            if "rate limit" not in str(exc):
                raise
            sys.stdout.write("search rate limit hit, waiting 65s\n")
            sys.stdout.flush()
            for _ in range(13):
                time.sleep(5)
            throttle_search()
            data, hdr = http_get(url)
        js = json.loads(data.decode("utf-8"))
        total = js.get("total_count")
        items = js.get("items", [])
        all_items.extend(items)
        rem = hdr.get("X-RateLimit-Remaining") or hdr.get("x-ratelimit-remaining")
        sys.stdout.write("[%s] page %d: %d items, total=%s, search-remaining=%s\n" % (tag, page, len(items), total, rem))
        if not items:
            break
    os.makedirs(outdir, exist_ok=True)
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in tag)[:80]
    out = os.path.join(outdir, "search__%s.json" % safe)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"query": query, "sort": sort, "total_count": total, "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "items": all_items}, fh, ensure_ascii=False, indent=1)
    print("### %s | q=%s | total=%s | got=%d | %s" % (tag, query, total, len(all_items), os.path.basename(out)))
    kn = _known()
    seen = set()
    kn_list = []
    for i, it in enumerate(all_items, 1):
        full = it["full_name"]
        if full.lower() in seen:
            continue
        seen.add(full.lower())
        desc = (it.get("description") or "").replace("\n", " ").replace("|", "/")[:110]
        fork = "F" if it.get("fork") else " "
        flag = "K" if (kn is not None and full.lower() in kn) else "N"
        if flag == "K" and os.environ.get("GH_HIDE_KNOWN") == "1":
            kn_list.append("%s(%s)" % (full, (it.get("pushed_at") or "")[5:10]))
            continue
        print("%3d %s%s %-48s *%-4d %s %6dkb %-10s | %s" % (
            i, flag, fork, full, it.get("stargazers_count", 0), (it.get("pushed_at") or "")[:10],
            it.get("size", 0), (it.get("language") or "-"), desc))
    if kn_list:
        print("    known(%d): %s" % (len(kn_list), ", ".join(kn_list)))
    sys.stdout.flush()


def cmd_user(user, utype, outdir):
    url = "https://api.github.com/users/%s/repos?per_page=100&sort=pushed&type=%s" % (user, utype)
    data, hdr = http_get(url)
    js = json.loads(data.decode("utf-8"))
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "user__%s.json" % user)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(js, fh, ensure_ascii=False, indent=1)
    print("### user %s: %d repos, core-remaining=%s, file=%s" % (user, len(js), hdr.get("X-RateLimit-Remaining"), os.path.basename(out)))
    for it in js:
        desc = (it.get("description") or "").replace("\n", " ").replace("|", "/")[:120]
        fork = "FORK" if it.get("fork") else "own "
        print("%s %-50s *%-4d pushed %s created %s %7dkb %-8s archived=%s | %s" % (
            fork, it["full_name"], it.get("stargazers_count", 0), (it.get("pushed_at") or "")[:10],
            (it.get("created_at") or "")[:10], it.get("size", 0), (it.get("language") or "-"),
            bool(it.get("archived")), desc))


def cmd_repo(full, outdir):
    data, hdr = http_get("https://api.github.com/repos/" + full)
    js = json.loads(data.decode("utf-8"))
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "repo__%s.json" % full.replace("/", "__"))
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(js, fh, ensure_ascii=False, indent=1)
    print("%s | *%d | size %d kb | pushed %s | created %s | branch %s | lang %s | fork=%s parent=%s | license=%s\n   %s" % (
        js["full_name"], js.get("stargazers_count", 0), js.get("size", 0), (js.get("pushed_at") or "")[:10],
        (js.get("created_at") or "")[:10], js.get("default_branch"), js.get("language"), js.get("fork"),
        (js.get("parent") or {}).get("full_name"), (js.get("license") or {}).get("spdx_id"), js.get("description")))
    print("   core-remaining=%s" % hdr.get("X-RateLimit-Remaining"))


def cmd_tree(full, outdir):
    data, hdr = http_get("https://api.github.com/repos/%s/git/trees/HEAD?recursive=1" % full)
    js = json.loads(data.decode("utf-8"))
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "tree__%s.json" % full.replace("/", "__"))
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(js, fh, ensure_ascii=False, indent=1)
    tree = js.get("tree", [])
    print("### tree %s: %d entries, truncated=%s, file=%s" % (full, len(tree), js.get("truncated"), os.path.basename(out)))
    for it in tree[:4000]:
        print("%s %9s %s" % (it["type"][:4], it.get("size", ""), it["path"]))


def cmd_readme(full, branch, outdir):
    owner, repo = full.split("/", 1)
    cands = ["README.md", "readme.md", "README.rst", "README.txt", "README", "readme.md"]
    os.makedirs(outdir, exist_ok=True)
    for name in cands:
        url = "https://raw.githubusercontent.com/%s/%s/%s/%s" % (owner, repo, branch, name)
        try:
            data, _ = http_get(url, accept="text/plain")
        except Exception as exc:
            if "HTTP 404" in str(exc):
                continue
            raise
        out = os.path.join(outdir, "readme__%s__%s" % (full.replace("/", "__"), name.replace("/", "_")))
        with open(out, "wb") as fh:
            fh.write(data)
        print("### README %s (%d bytes) -> %s" % (full, len(data), os.path.basename(out)))
        print(data.decode("utf-8", "replace"))
        return
    print("### README %s: none found on branch %s" % (full, branch))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--q")
    s.add_argument("--batch")
    s.add_argument("--sort", default="updated")
    s.add_argument("--pages", type=int, default=1)
    s.add_argument("--tag", default="q")
    s.add_argument("--outdir", required=True)
    u = sub.add_parser("user")
    u.add_argument("--user", required=True)
    u.add_argument("--type", default="owner")
    u.add_argument("--outdir", required=True)
    r = sub.add_parser("repo")
    r.add_argument("--full", required=True)
    r.add_argument("--outdir", required=True)
    t = sub.add_parser("tree")
    t.add_argument("--full", required=True)
    t.add_argument("--outdir", required=True)
    m = sub.add_parser("readme")
    m.add_argument("--full", required=True)
    m.add_argument("--branch", default="HEAD")
    m.add_argument("--outdir", required=True)
    a = ap.parse_args()
    if a.cmd == "search" and a.batch:
        with open(a.batch, "r", encoding="utf-8") as fh:
            lines = [ln.strip() for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
        for idx, ln in enumerate(lines, 1):
            parts = ln.split("|", 3)
            if len(parts) == 4:
                tag, sort, pages, query = parts[0].strip(), parts[1].strip() or "updated", int(parts[2] or 1), parts[3].strip()
            else:
                tag, sort, pages, query = "b%02d" % idx, a.sort, a.pages, ln
            try:
                cmd_search(query, sort, pages, tag, a.outdir)
            except Exception as exc:
                print("### %s | q=%s | ERROR: %s" % (tag, query, exc))
    elif a.cmd == "search":
        cmd_search(a.q, a.sort, a.pages, a.tag, a.outdir)
    elif a.cmd == "user":
        cmd_user(a.user, a.type, a.outdir)
    elif a.cmd == "repo":
        cmd_repo(a.full, a.outdir)
    elif a.cmd == "tree":
        cmd_tree(a.full, a.outdir)
    elif a.cmd == "readme":
        cmd_readme(a.full, a.branch, a.outdir)


if __name__ == "__main__":
    main()
