# -*- coding: utf-8 -*-
r"""
cdx_batch.py - run a batch of Wayback CDX queries sequentially (one host -> pauses respected).

  python -I cdx_batch.py <jobs.json>

jobs.json = [ {"out": "name", "url": "fujitsu.com", "matchType": "domain", "filters": ["original:.*X.*"],
               "limit": 2000, "from": "", "to": "", "collapse": "urlkey"}, ... ]

Output per job: api\<out>.json + api\<out>.summary.md ; overall: api\_cdx_batch_status.tsv
Lessons (2026-11-24): "(?i)" in a filter -> HTTP 500 (use [Ff][Ii] classes); CDX answers in
20-120 s and a network middlebox may cut a connection at ~20 s -> long socket timeout, 2 attempts.
"""
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()


FL = ["original", "timestamp", "statuscode", "mimetype", "length", "digest"]


def rowget(row, i):
    """CDX JSON returns rows as ARRAYS in the order of fl= (not dicts)."""
    if isinstance(row, dict):
        return row.get(FL[i])
    if isinstance(row, (list, tuple)) and len(row) > i:
        return row[i]
    return None


def run(job):
    q = [("url", job["url"]), ("output", "json"),
         ("fl", "original,timestamp,statuscode,mimetype,length,digest"), ("limit", str(job.get("limit", 2000)))]
    if job.get("matchType") and job["matchType"] != "domain":
        q.append(("matchType", job["matchType"]))
    for f in job.get("filters", []):
        q.append(("filter", f))
    for k in ("from", "to"):
        if job.get(k):
            q.append((k, job[k]))
    if job.get("collapse", "urlkey"):
        q.append(("collapse", job.get("collapse", "urlkey")))
    url = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q)
    t0 = time.time()
    r = C.get(url, timeout=240, accept="application/json", tries=2)
    dt = time.time() - t0
    rows = []
    if r.ok:
        try:
            rows = r.json()
        except Exception:
            rows = []
            r.status = -1
    name = job["out"]
    C.write_json({"query_url": url, "status": r.status, "n_rows": len(rows), "rows": rows}, name)
    lines = ["# CDX: %s  (%s)" % (job["url"], job.get("matchType", "domain")), "",
             "Query: `%s`" % url, "",
             "HTTP status: %s, rows: %d, time: %.0f s" % (r.status, len(rows), dt), "",
             "| original | timestamp | status | mimetype | length |", "|---|---|---|---|---|"]
    for row in rows[:800]:
        if isinstance(row, (list, tuple, dict)) and len(row) >= 5:
            lines.append("| %s | %s | %s | %s | %s |" % tuple(rowget(row, i) for i in range(5)))
    with open(os.path.join(C.sub("api"), name + ".summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return r.status, len(rows), dt, url


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    jobs = C.read_json(sys.argv[1])
    for job in jobs:
        try:
            st, n, dt, url = run(job)
        except Exception as e:
            st, n, dt, url = "EXC:%s" % e, 0, 0, ""
            print("EXCEPTION", job["out"], e)
        print("%-42s HTTP %-4s rows %-6d %5.0fs" % (job["out"], st, n, dt))
        sys.stdout.flush()
        with open(os.path.join(C.sub("api"), "_cdx_batch_status.tsv"), "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%d\t%.0f\t%s\n" % (job["out"], st, n, dt, url))
        time.sleep(1.5)
    print("BATCH DONE")


if __name__ == "__main__":
    main()
