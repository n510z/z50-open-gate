#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local HTML -> text (reuses fetch.html_to_text). usage: html2txt_local.py FILE [START END] [--max N]"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
path = sys.argv[1]
start = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 0
mx = 3000
if "--max" in sys.argv:
    mx = int(sys.argv[sys.argv.index("--max") + 1])
raw = open(path, "rb").read()
title, body, links, imgs = fetch.html_to_text(raw, path)
body = re.sub(r"\n{2,}", "\n", body)
print("## %s | %d chars | links %d" % (title, len(body), len(links)))
print(body[start:start + mx])
