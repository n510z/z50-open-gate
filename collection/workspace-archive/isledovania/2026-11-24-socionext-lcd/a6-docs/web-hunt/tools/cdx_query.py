# -*- coding: utf-8 -*-
r"""
cdx_query.py - Wayback Machine CDX API query with raw output saved.

  python -I cdx_query.py --url fujitsu.com [--matchType domain|prefix|exact]
        [--filter "original:.*[Mm]ilbeaut.*"] [--filter ...] [--limit 2000]
        [--from 2000] [--to 2026] [--pdf] [--collapse urlkey] [--out name]

  --pdf       : add filter=mimetype:application/pdf
  --collapse "" : do not collapse (all captures)
Output: api\<out>.json (raw CDX rows) + api\<out>.summary.md (status, row count, first URLs).
One CDX server (web.archive.org) - the 1.1 s per-host pause is honoured automatically.
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    opt = {"--url": "", "--matchType": "domain", "--limit": "2000", "--from": "", "--to": "",
           "--collapse": "urlkey", "--out": ""}
    filters = []
    i = 0
    while i < len(a):
        if a[i] == "--filter":
            filters.append(a[i + 1])
            i += 2
        elif a[i] == "--pdf":
            filters.append("mimetype:application/pdf")
            i += 1
        elif a[i] in opt:
            opt[a[i]] = a[i + 1]
            i += 2
        else:
            i += 1
    if not opt["--url"]:
        print("--url is required")
        return
    q = [("url", opt["--url"]), ("output", "json"),
         ("fl", "original,timestamp,statuscode,mimetype,length,digest"), ("limit", opt["--limit"])]
    if opt["--matchType"] and opt["--matchType"] != "domain":
        q.append(("matchType", opt["--matchType"]))
    for f in filters:
        q.append(("filter", f))
    if opt["--from"]:
        q.append(("from", opt["--from"]))
    if opt["--to"]:
        q.append(("to", opt["--to"]))
    if opt["--collapse"]:
        q.append(("collapse", opt["--collapse"]))
    url = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q)
    r = C.get(url, timeout=150, accept="application/json", tries=2)
    print("CDX HTTP %s  %d bytes" % (r.status, len(r)))
    name = opt["--out"] or ("cdx_" + C.safe_name(opt["--url"]) + "_" + C.safe_name("_".join(filters))[:60])
    rows = []
    if r.ok:
        try:
            rows = r.json()
        except Exception as e:
            print("response is not JSON:", e, r.text()[:300])
    C.write_json({"query_url": url, "status": r.status, "n_rows": len(rows), "rows": rows}, name)
    lines = ["# CDX: %s" % opt["--url"], "", "Query: `%s`" % url, "",
             "HTTP status: %s, rows: %d" % (r.status, len(rows)), "",
             "| original | timestamp | status | mimetype | length |", "|---|---|---|---|---|"]
    for row in rows[:600]:
        if isinstance(row, (list, tuple, dict)) and len(row) >= 5:  # CDX JSON rows are arrays
            g = (lambda i: row.get(["original", "timestamp", "statuscode", "mimetype", "length"][i])
                 if isinstance(row, dict) else row[i])
            lines.append("| %s | %s | %s | %s | %s |" % tuple(g(i) for i in range(5)))
    with open(os.path.join(C.sub("api"), name + ".summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    for row in rows[:80]:
        if isinstance(row, (list, tuple, dict)) and len(row) >= 4:  # CDX JSON rows are arrays
            if isinstance(row, dict):
                print(" ", row.get("timestamp"), row.get("statuscode"), row.get("mimetype"), row.get("original"))
            else:
                print(" ", row[1], row[2], row[3], row[0])
    print("saved ->", name)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
