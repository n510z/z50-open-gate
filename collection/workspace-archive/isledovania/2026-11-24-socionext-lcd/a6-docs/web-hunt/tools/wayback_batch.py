# -*- coding: utf-8 -*-
r"""
wayback_batch.py - download a batch of archived files from the Wayback Machine (sequential, polite).

  python -I wayback_batch.py <jobs.json> <scratch_dir>

jobs.json = [ {"out": "name.pdf", "ts": "20040322162540", "url": "http://edevice.fujitsu.com/..."}, ... ]
Fetches https://web.archive.org/web/<ts>if_/<url>. Files go to <scratch_dir>\raw\ , extracted
text to <scratch_dir>\txt\ (PyMuPDF). Results: <scratch_dir>\_download_log.tsv.
Only files whose body starts with %PDF- are accepted. Max 2 attempts per URL, 1.1 s pause.
Optional (to split a big list between parallel workers; Wayback replay latency is 13-25 s per file):
  --reverse         process the list from the end
  --mod N M         process only jobs with (index mod N) == M
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    jobs_path, scratch = args[0], args[1]
    rest = sys.argv[1:]
    reverse = "--reverse" in rest
    mod = rem = None
    if "--mod" in rest:
        i = rest.index("--mod")
        mod, rem = int(rest[i + 1]), int(rest[i + 2])
    raw = os.path.join(scratch, "raw")
    txt = os.path.join(scratch, "txt")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(txt, exist_ok=True)
    jobs = C.read_json(jobs_path)
    if mod:
        jobs = [j for k, j in enumerate(jobs) if k % mod == rem]
    if reverse:
        jobs = jobs[::-1]
    log_path = os.path.join(scratch, "_download_log.tsv")
    log = open(log_path, "a", encoding="utf-8")
    # Etiquette: a URL that already FAILED once (2 internal attempts) is never retried again.
    # (Lesson 2026-11-24: without this, a restarted worker re-hit 10 failed URLs 2 more times each.)
    failed = set()
    if os.path.exists(log_path):
        for line in open(log_path, encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            if len(p) >= 6 and p[1] == "FAIL":
                failed.add(p[5])
    ok = fail = skipped = 0
    for i, j in enumerate(jobs):
        out = j["out"]
        dst = os.path.join(raw, out)
        wb = "https://web.archive.org/web/%sif_/%s" % (j["ts"], j["url"])
        if wb in failed:
            skipped += 1
            continue
        if os.path.exists(dst) and os.path.getsize(dst) > 1000:
            skipped += 1
            continue
        got = None
        status = ""
        for attempt in range(2):
            r = C.get(wb, timeout=90, accept="application/pdf,*/*")
            status = r.status
            if r.ok and r.data[:5] == b"%PDF-":
                got = r.data
                break
            if r.ok and b"<!doctype html" in r.data[:400].lower():
                break  # Wayback error page - no sense retrying
            time.sleep(2)
        if got:
            with open(dst, "wb") as f:
                f.write(got)
            t, n, L = C.pdf_to_text(dst, os.path.join(txt, os.path.splitext(out)[0] + ".txt"))
            log.write("%s\t%s\t%d\t%d\t%d\t%s\n" % (out, "OK", len(got), n, L, wb))
            ok += 1
            print("[%d/%d] OK   %-40s %7d B %2d p %6d ch" % (i + 1, len(jobs), out, len(got), n, L))
        else:
            log.write("%s\t%s\t%s\t\t\t%s\n" % (out, "FAIL", status, wb))
            fail += 1
            print("[%d/%d] FAIL %-40s HTTP %s %d B" % (i + 1, len(jobs), out, status, len(r.data)))
        sys.stdout.flush()
        log.flush()
    print("DONE ok=%d fail=%d skipped=%d" % (ok, fail, skipped))


if __name__ == "__main__":
    main()
