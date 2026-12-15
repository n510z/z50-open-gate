#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemble the GitHub Release assets of z50-open-gate from locally given file paths.

The K1/K1b EG modules are stock Nikon firmware modules (31 404 090 B each) and are therefore not
kept in the git tree: they are attached to the GitHub Release. This script copies the module files
from the paths YOU provide (never from a hard-coded workspace path), writes SHA256SUMS.txt and an
INSTALL.txt into the output folder.

Usage:
  python -B release/make_release.py --out DIR FILE [FILE ...]

Example (paths of your own working copies):
  python -B release/make_release.py --out release/out patches/K1-....bi patches/K1b-....bi

Standard library only. The expected assets (names, sizes, SHA-256) are documented in
release/README.md; the script verifies nothing against the camera — it only copies and hashes.
"""
import argparse
import hashlib
import shutil
import sys
from pathlib import Path

EXPECTED = {
    'K1-hi-2997p-N15_lo-25p-N12.QEMU-BOOT-OK.bi': 'e480cc2b30ea282320fe7dc35263deca335a88a657941ccd67bdf28b199d5c9f',
    'K1b-hi-23976p-N15_lo-25p-N12.QEMU-BOOT-OK.bi': '78f48f4cdd797abaf8c045e71a90a88a66a31a6c6be518e1e7a90a570dfa4412',
}

INSTALL = """INSTALL — K1/K1b EG modules (Open Gate 3840x2560, stock C2.60 base)
=====================================================================

These modules boot in QEMU only. They were NEVER flashed to a camera and never ran on one.
Flashing is at your own risk; read docs/safety.md first (SAPP: hold the buttons BEFORE the
battery). Full rules: docs/mode-table-patch.md.

1. Check which EG module your camera actually carries: K1/K1b are built on stock C2.60. If the
   camera runs an S131..S144 open-gate build (4K width 3216, bitrates 180/150 already in the
   table), DO NOT replace its module wholesale — port the same edits into that build's module
   (the byte diffs are in patches/*.diff.json).
2. Flash the chosen .bi module the way your flashing tool for the EG module works (the SAPP
   rescue path: buttons before battery).
3. First boot expectations (from the QEMU boot test): power state 4, the standard video-mode
   screen, identical to stock.
4. Verify after install: 30p mode with the live OG recipe over USB
   (c2.py b --ref1 0xF236B000 --start 26 --ch 2640 --pyr 660), start/stop 0x2001, ffprobe shows
   3840x2560 with 0 decode errors; photo and 1080p behave like stock.
5. Do not flash og-rows-c (N=12 in rows 20/21 hangs the boot; it is not published).

SHA-256 of every file is in SHA256SUMS.txt next to this file.
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description='Copy release assets from given paths, write SHA256SUMS.txt and INSTALL.txt')
    ap.add_argument('--out', required=True, help='output folder (created if missing)')
    ap.add_argument('files', nargs='+', help='paths of the module files to ship')
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for src in args.files:
        src = Path(src)
        if not src.is_file():
            raise SystemExit('not a file: %s' % src)
        digest = sha256(src)
        dst = out / src.name
        shutil.copyfile(src, dst)
        want = EXPECTED.get(src.name)
        mark = ''
        if want is not None and want != digest:
            raise SystemExit('sha256 mismatch for %s: got %s, expected %s' % (src.name, digest, want))
        if want is not None:
            mark = '  # matches the documented asset'
        print('%s  %s%s' % (digest, src.name, mark))
        lines.append('%s  %s' % (digest, src.name))
    (out / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    (out / 'INSTALL.txt').write_text(INSTALL, encoding='utf-8', newline='\n')
    print('written: %s, %s' % (out / 'SHA256SUMS.txt', out / 'INSTALL.txt'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
