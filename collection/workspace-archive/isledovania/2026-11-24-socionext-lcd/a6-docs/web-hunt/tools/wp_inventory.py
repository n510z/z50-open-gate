# -*- coding: utf-8 -*-
r"""
wp_inventory.py - inventory of WordPress media/posts via REST API (as was done for tron.org).

  python -I wp_inventory.py <host> [--base /wp-json] [--type media|posts|pages|search]
        [--search "milbeaut"] [--per-page 100] [--max-pages 20] [--out name]

Tries in turn: <host>/wp-json/wp/v2/<type> and <host>/?rest_route=/wp/v2/<type>.
Reads X-WP-Total / X-WP-TotalPages headers. Output: api\<out>.json + summary.
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()


def probe(host, base, typ, params):
    """Returns (url, resp) of the first working variant."""
    h = host if host.startswith("http") else "https://" + host
    cands = []
    enc = urllib.parse.urlencode(params)
    if base:
        cands.append(h.rstrip("/") + base + "/wp/v2/" + typ + "?" + enc)
    else:
        cands.append(h.rstrip("/") + "/wp-json/wp/v2/" + typ + "?" + enc)
        cands.append(h.rstrip("/") + "/?rest_route=" + urllib.parse.quote("/wp/v2/" + typ, safe="") + "&" + enc)
    last = None
    for u in cands:
        r = C.get(u, timeout=30, accept="application/json")
        last = (u, r)
        if r.ok:
            return u, r
    return last


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    host = a[0]
    opt = {"--base": "", "--type": "media", "--search": "", "--per-page": "100", "--max-pages": "20", "--out": ""}
    i = 1
    while i < len(a):
        if a[i] in opt:
            opt[a[i]] = a[i + 1]
            i += 2
        else:
            i += 1
    params = {"per_page": opt["--per-page"]}
    if opt["--search"]:
        params["search"] = opt["--search"]
    u, r = probe(host, opt["--base"], opt["--type"], dict(params, page=1))
    print("probe:", u, "->", r.status, len(r), "bytes")
    if not r.ok:
        print("REST API unavailable:", r.err or "", r.text()[:300].replace("\n", " "))
        out = opt["--out"] or (C.safe_name(host) + "_" + opt["--type"] + "_probe")
        C.save_page(r, out + ".HTTP%s" % r.status, "wp probe", "api", kind="raw")
        return 1
    total = r.headers.get("X-WP-Total")
    pages = r.headers.get("X-WP-TotalPages")
    print("X-WP-Total=%s  X-WP-TotalPages=%s" % (total, pages))
    items = []

    def take(js):
        for it in js:
            if not isinstance(it, dict):
                continue
            if opt["--type"] == "search":
                items.append({"id": it.get("id"), "title": it.get("title"), "url": it.get("url"),
                              "subtype": it.get("subtype"), "type": it.get("type")})
            else:
                items.append({
                    "id": it.get("id"), "date": (it.get("date") or "")[:10],
                    "slug": it.get("slug"), "link": it.get("link"),
                    "title": (it.get("title") or {}).get("rendered") if isinstance(it.get("title"), dict) else it.get("title"),
                    "source_url": it.get("source_url"), "mime": it.get("mime_type"),
                })

    try:
        take(r.json())
    except Exception as e:
        print("JSON parse error:", e)
        return 1
    try:
        npg = min(int(pages or 1), int(opt["--max-pages"]))
    except ValueError:
        npg = 1
    for p in range(2, npg + 1):
        # NOTE: replace "&page=1" exactly - a bare "page=1" also hits "per_page=100" (bug fixed 2026-11-24).
        u2 = u.replace("&page=1", "&page=%d" % p)
        if u2 == u:
            u2 = u + "&page=%d" % p
        r2 = C.get(u2, timeout=30, accept="application/json")
        print("  page %d -> %s (%d bytes)" % (p, r2.status, len(r2)))
        if not r2.ok:
            break
        try:
            take(r2.json())
        except Exception as e:
            print("JSON parse error on page %d: %s" % (p, e))
            break
    out = opt["--out"] or (C.safe_name(host) + "_" + opt["--type"] +
                           ("_search_" + C.safe_name(opt["--search"]) if opt["--search"] else ""))
    path = C.write_json({"host": host, "endpoint": u, "x_wp_total": total, "x_wp_totalpages": pages,
                         "count": len(items), "items": items}, out)
    print("saved %d records ->" % len(items), path)
    pdfs = [it for it in items if (it.get("mime") == "application/pdf") or
            str(it.get("source_url") or it.get("url") or "").lower().endswith(".pdf")]
    if pdfs:
        print("  PDFs among them: %d" % len(pdfs))
        for it in pdfs[:60]:
            print("   ", it.get("source_url") or it.get("url"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
