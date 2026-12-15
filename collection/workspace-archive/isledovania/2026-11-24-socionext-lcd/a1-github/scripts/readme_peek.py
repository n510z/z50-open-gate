#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print trimmed README of GitHub repos (raw.githubusercontent.com, no API quota).

  python -I readme_peek.py Owner/repo[:branch] [Owner/repo ...] [--max N] [--grep REGEX]
"""
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) research-fetch/1.0"
NAMES = ["README.md", "readme.md", "README.rst", "README.txt", "README", "README.MD", "Readme.md"]


def get(url):
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            err = "HTTP %d" % exc.code
        except Exception as exc:
            err = str(exc)
        if attempt == 0:
            time.sleep(2)
    raise RuntimeError(err)


def main():
    args = sys.argv[1:]
    mx = 45
    grep = None
    repos = []
    i = 0
    while i < len(args):
        if args[i] == "--max":
            mx = int(args[i + 1])
            i += 2
        elif args[i] == "--grep":
            grep = re.compile(args[i + 1], re.I)
            i += 2
        else:
            repos.append(args[i])
            i += 1
    for full in repos:
        if ":" in full:
            full, branch = full.split(":", 1)
        else:
            branch = "HEAD"
        owner, repo = full.split("/", 1)
        text = None
        used = None
        for name in NAMES:
            data = get("https://raw.githubusercontent.com/%s/%s/%s/%s" % (owner, repo, branch, name))
            if data:
                text = data.decode("utf-8", "replace")
                used = name
                break
        print("=" * 100)
        if text is None:
            print("## %s : no README found" % full)
            continue
        lines = [ln.rstrip() for ln in text.splitlines()]
        if grep:
            hits = [ln for ln in lines if grep.search(ln)]
            print("## %s [%s] %d lines; grep hits: %d" % (full, used, len(lines), len(hits)))
            for ln in hits[:mx]:
                print("   > " + ln.strip()[:300])
            continue
        print("## %s [%s] %d lines" % (full, used, len(lines)))
        shown = 0
        for ln in lines:
            s = ln.strip()
            if not s or s.startswith(("![", "[![", "<img", "<p align", "</", "<a ", "<div", "<br")):
                continue
            s = re.sub(r"<[^>]+>", "", s)
            print("   " + s[:260])
            shown += 1
            if shown >= mx:
                print("   ... (%d more lines)" % (len(lines) - shown))
                break


if __name__ == "__main__":
    main()
