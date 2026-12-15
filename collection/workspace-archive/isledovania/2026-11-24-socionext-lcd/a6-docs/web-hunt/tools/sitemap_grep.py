# -*- coding: utf-8 -*-
r"""
sitemap_grep.py - download a sitemap (index -> children), save the URL list, filter by regex.

  python -I sitemap_grep.py <sitemap URL or robots.txt> --grep "milbeaut|sc2000" [--max 60] [--out name]
        [--dump]      : print ALL found URLs (not only matching ones)
If the URL ends with robots.txt - its "Sitemap:" lines are extracted and processed instead.
Output: api\<out>.urls.txt (all URLs), api\<out>.grep.txt (matching), api\<out>.meta.json.
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()


def locs(xml_text):
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml_text)


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    src = a[0]
    opt = {"--grep": "", "--max": "60", "--out": ""}
    dump = "--dump" in a
    i = 1
    while i < len(a):
        if a[i] in opt:
            opt[a[i]] = a[i + 1]
            i += 2
        else:
            i += 1
    name = opt["--out"] or ("sitemap_" + C.safe_name(src.split("/")[2] if "/" in src else src))
    queue, seen, all_locs, log = [], set(), [], []
    r0 = C.get(src, timeout=40)
    log.append("%s -> %s (%d bytes)" % (src, r0.status, len(r0)))
    if not r0.ok:
        print("not fetched:", src, r0.status, r0.err or "")
        C.write_json({"src": src, "status": r0.status, "log": log}, name)
        return 1
    txt = r0.text()
    if src.lower().endswith("robots.txt"):
        queue += [u.strip() for u in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", txt)]
        print("robots.txt -> sitemaps: %d" % len(queue))
        if not queue:  # typical names
            base = re.match(r"(https?://[^/]+)", src).group(1)
            queue = [base + "/sitemap_index.xml", base + "/wp-sitemap.xml", base + "/sitemap.xml"]
    else:
        queue.append(src)
    maxn = int(opt["--max"])
    while queue and len(log) < maxn:
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        r = C.get(u, timeout=60)
        is_idx = "sitemapindex" in r.text()[:4000]
        ls = locs(r.text()) if r.ok else []
        log.append("%s -> %s (%d bytes) %s loc=%d" % (u, r.status, len(r), "INDEX" if is_idx else "", len(ls)))
        if is_idx:
            queue += ls
        else:
            all_locs += ls
    all_locs = list(dict.fromkeys(all_locs))
    rx = re.compile(opt["--grep"], re.I) if opt["--grep"] else None
    hits = [u for u in all_locs if (rx.search(u) if rx else True)]
    d = C.sub("api")
    open(os.path.join(d, name + ".urls.txt"), "w", encoding="utf-8").write("\n".join(all_locs) + "\n")
    open(os.path.join(d, name + ".grep.txt"), "w", encoding="utf-8").write("\n".join(hits) + "\n")
    C.write_json({"src": src, "grep": opt["--grep"], "n_urls": len(all_locs), "n_hits": len(hits), "log": log},
                 name + ".meta")
    print("sitemap files: %d, URLs total: %d, matching /%s/: %d" % (len(log), len(all_locs), opt["--grep"], len(hits)))
    if dump:
        for u in all_locs:
            print(u)
    for u in hits[:150]:
        print("  *", u)
    return 0


if __name__ == "__main__":
    sys.exit(main())
