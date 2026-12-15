#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print the head of markdown/text files. usage: peek_md.py MAXCHARS FILE [FILE ...]  (optionally GREP=regex env)"""
import os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
mx = int(sys.argv[1])
grep = os.environ.get("GREP")
for f in sys.argv[2:]:
    if not os.path.isfile(f):
        print("MISSING", f)
        continue
    t = open(f, encoding="utf-8", errors="replace").read()
    print("=====", f[-70:], len(t), "chars")
    if grep:
        pat = re.compile(grep, re.I)
        hits = [l.strip()[:240] for l in t.split("\n") if l.strip() and pat.search(l)]
        print("   hits:", len(hits))
        for l in hits[:mx]:
            print("   ", l)
    else:
        print(re.sub(r"\n{2,}", "\n", t)[:mx])
