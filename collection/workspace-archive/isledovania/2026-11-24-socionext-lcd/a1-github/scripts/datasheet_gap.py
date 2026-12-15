#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Datasheet gap analysis: Wayback CDX list of socionextus.com PDFs vs. files we already have.

  python -I datasheet_gap.py CDX_FILE LOCAL_DIR [LOCAL_DIR ...] --out REPORT.md

A CDX entry counts as HAVE if a local file has the same basename (case-insensitive), or the same
byte length as a local PDF whose name shares a document number (AD04-xxxxx / PG06 / AD00) token.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAM = re.compile(r"milbeaut|SC2\d{3}|SC1\d{3}|MB86|MB9|AD04-00(0(6|7|8|9)|1(0|1|2|3|4))|M10MO|M12MO|MH1|M6M2|MBG|camera|image|ISP|360|omniview|immervision|AD04-0010|AD04-0011|AD04-0012|AD04-0013|AD04-0008|AD04-0009|SC2M|M30|M31|M25|M26|M24|MN2WS03|MN2WS02|SNA|factsheet|flyer|Leopard|LI-M", re.I)
DOCNUM = re.compile(r"(AD\d{2}-\d{5}-\d{2}[A-Z]?|PG\d{2}-\d{5}-\d{2}[A-Z]?|CN\d{5}[A-Z]{2})", re.I)


def main():
    args = sys.argv[1:]
    out = args[args.index("--out") + 1]
    cdx = args[0]
    local_dirs = [a for a in args[1:] if a != out]
    local = {}
    by_size = {}
    by_docnum = {}
    for d in local_dirs:
        if not os.path.isdir(d):
            continue
        for name in os.listdir(d):
            p = os.path.join(d, name)
            if os.path.isfile(p):
                low = name.lower()
                local[low] = p
                by_size.setdefault(os.path.getsize(p), []).append(p)
                for m in DOCNUM.finditer(name):
                    by_docnum.setdefault(m.group(1).upper(), []).append(p)
    rows = []
    with open(cdx, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            parts = ln.split()
            if len(parts) < 4:
                continue
            url, ts, status, length = parts[0], parts[1], parts[2], int(parts[3] or 0)
            base = url.rsplit("/", 1)[-1]
            low = base.lower()
            status_flag = ""
            how = None
            where = None
            if low in local:
                how, where = "basename", local[low]
            elif length in by_size and by_size[length]:
                how, where = "size", by_size[length][0]
            else:
                nums = [n.upper() for n in DOCNUM.findall(base)]
                for n in nums:
                    if n in by_docnum:
                        # same doc number: compare digits of name loosely
                        for p in by_docnum[n]:
                            how, where = "docnum", p
                            break
                        break
            if status != "200":
                status_flag = " (CDX status %s)" % status
            rows.append((how is not None, how, base, url, ts, length, where, status_flag))
    have = [r for r in rows if r[0]]
    miss = [r for r in rows if not r[0]]
    cam_miss = [r for r in miss if CAM.search(r[2])]
    other_miss = [r for r in miss if not CAM.search(r[2])]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("# Socionext PDF gap report (Wayback CDX vs local), 2026-11-24\n\n")
        fh.write("CDX entries: %d; have: %d; missing: %d (camera/Milbeaut-related missing: %d)\n\n" % (len(rows), len(have), len(miss), len(cam_miss)))
        fh.write("## Missing - camera/Milbeaut/image related (candidates to download)\n\n")
        fh.write("| # | file | bytes | snapshot | URL |\n|---|---|---|---|---|\n")
        for i, r in enumerate(cam_miss, 1):
            fh.write("| %d | %s | %d | %s | %s |\n" % (i, r[2], r[5], r[4], r[3]))
        fh.write("\n## Missing - other product lines (not camera)\n\n")
        for r in other_miss:
            fh.write("- %s (%d B) %s\n" % (r[2], r[5], r[3]))
        fh.write("\n## Already have (matched)\n\n")
        for r in have:
            fh.write("- %s  <= [%s] %s\n" % (r[2], r[1], r[6]))
    print("CDX entries: %d | have: %d | missing: %d | camera-related missing: %d" % (len(rows), len(have), len(miss), len(cam_miss)))
    for i, r in enumerate(cam_miss, 1):
        print("%3d %-70s %9d %s %s" % (i, r[2][:70], r[5], r[4], r[7]))


if __name__ == "__main__":
    main()
