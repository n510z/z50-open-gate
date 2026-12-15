#!/usr/bin/env python -I
"""Extract non-SPI commands from LCD probe replay logs / command lists.

Usage: python -I replay_diff.py <run_dir> <name> [<name> ...]
Each <name> is a file in run_dir (either a replay-*.txt command list or a NN-*.log
with 'poke ADDR VAL' / 'peek ADDR N' lines).  Output: ordered unique commands
outside the SPI word loop, with line numbers.
"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
RE_CMD = re.compile(r"^\s*(poke|peek)\s+(0x[0-9a-fA-F]+)\s*(?:0x[0-9a-fA-F]+|\d+)?\s*$")
SPI_LOOP = {0x2C0A0900, 0x2C0A093C}


def load(path):
    out = []
    for n, line in enumerate(io.open(path, encoding="utf-8", errors="replace"), 1):
        m = RE_CMD.match(line)
        if m:
            out.append((n, m.group(1), int(m.group(2), 16), line.strip()))
    return out


def main():
    run = sys.argv[1]
    for name in sys.argv[2:]:
        cmds = load(run + "/" + name)
        print("=" * 20, name, "commands:", len(cmds))
        seen = {}
        last = None
        for n, kind, addr, text in cmds:
            if addr in SPI_LOOP:
                continue
            key = (kind, addr)
            seen.setdefault(key, []).append(n)
        # print the first occurrence of every (kind, addr) in order, with count
        for key in sorted(seen, key=lambda k: seen[k][0]):
            ns = seen[key]
            print("  %-4s 0x%08x  n=%d first=%d last=%d" % (key[0], key[1], len(ns), ns[0], ns[-1]))


if __name__ == "__main__":
    main()
