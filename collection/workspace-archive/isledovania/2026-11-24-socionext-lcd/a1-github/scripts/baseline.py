#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build baseline list of repositories already known to the project.

Sources of truth (read-only):
  - Z:/proshivka/mv10/sources/<Owner>_<repo> directory names
  - github.com/<owner>/<repo> links inside prior summary MD files and inventories
Output: lowercase "owner/repo" lines, one per line.
"""
import os
import re
import sys

SRC = r"Z:\proshivka\mv10\sources"
DOCS = r"Z:\proshivka\mv10\docs"
EXTRA = [
    r"Z:\proshivka\mv10\socionext-docs\WEB-RESEARCH-RU.md",
    r"Z:\proshivka\mv10\socionext-docs\README-RU.md",
]
OUT = sys.argv[1] if len(sys.argv) > 1 else "known-repos.txt"
MANUAL = [
    "ha1vk/wonder-lantern-z50-firmware", "hhornbacher/gr3x-fw-hack", "wonderlantern/z5-qemu",
    "wonderlantern/z6-qemu", "wonderlantern/wonder-lantern-z30", "wonderlantern/wonder-lantern-z5",
    "wonderlantern/z63-qemu", "hypoxic/gp2-linux-4.19.124", "hypoxic/stubby-1.60.1",
    "radium-wang/hasselblad-x-system-cim-firmware-research-feature-extensions",
    "openipc/firmware", "themactep/thingino-firmware", "openipc/qemu-bench", "openipc/ipctool",
]

known = set(MANUAL)
pat = re.compile(r"github\.com/([A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*)")
pat2 = re.compile(r"\b([A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*)\b")

files = []
for root in (SRC, DOCS):
    for name in os.listdir(root):
        if name.lower().endswith((".md", ".txt", ".json")) and os.path.isfile(os.path.join(root, name)):
            files.append(os.path.join(root, name))
for p in EXTRA:
    if os.path.exists(p):
        files.append(p)
inv = os.path.join(SRC, "gh-search-2026-11-20")
if os.path.isdir(inv):
    for name in os.listdir(inv):
        if name.endswith((".md", ".json")):
            files.append(os.path.join(inv, name))

for p in files:
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
    except Exception:
        continue
    for m in pat.finditer(txt):
        known.add(m.group(1).lower().rstrip(".,;:)"))
    # markdown tables / inventories: "owner/repo" without github.com prefix
    name = os.path.basename(p)
    if name.upper().startswith("INVENTORY") or name.upper().startswith("GITHUB-"):
        for m in pat2.finditer(txt):
            s = m.group(1).lower()
            if "." in s.split("/")[0] or len(s.split("/")[0]) < 2 or len(s.split("/")[1]) < 2:
                continue
            if s.split("/")[0] in ("z:", "c:", "mv10", "docs", "sources", "usr", "etc", "dev", "proc", "tmp", "home", "var", "lib", "mnt", "opt", "data", "system", "vendor", "firmware", "tools", "scripts", "drivers", "arch", "include", "lib64", "bin", "sbin", "app", "sdk", "research", "build", "out", "notes", "modules", "patches", "tools"):
                continue
            known.add(s.rstrip(".,;:)"))

# directory names Owner_repo / Owner_--_repo
for name in os.listdir(SRC):
    if not os.path.isdir(os.path.join(SRC, name)):
        continue
    base = name
    if "_--_" in base:
        owner, repo = base.split("_--_", 1)
    elif "_" in base:
        owner, repo = base.split("_", 1)
    else:
        continue
    if repo.lower().endswith((".md", ".txt")):
        continue
    known.add((owner + "/" + repo).lower())

with open(OUT, "w", encoding="utf-8") as fh:
    for k in sorted(known):
        fh.write(k + "\n")
print("known repos: %d -> %s (scanned %d files)" % (len(known), OUT, len(files)))
