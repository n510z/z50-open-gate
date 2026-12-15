# SPDX-License-Identifier: GPL-3.0-or-later
"""S228. Read-only dump of the IIP window table (0x20100400, 16 x 0x40).

Layout follows the M10V PIXFMTTBL (jdsiip4b) that the qemu-expeed model also
uses for the Z50: +0x00 enable/format, +0x10..+0x1C line bytes (18-bit),
+0x20 width(15) | height(14) << 16, +0x24.. plane addresses.
Only the window table is read; status words are left alone.
"""

import json
import sys
from pathlib import Path

from s208_wi import camera, lc

BASE = 0x20100400


def decode(words):
    out = []
    for n in range(16):
        w = words[n * 16:(n + 1) * 16]
        out.append(dict(
            win=n, cfg=hex(w[0]), cfg1=hex(w[1]),
            pitch=[x & 0x3FFFF for x in w[4:8]],
            size=[w[8] & 0x7FFF, (w[8] >> 16) & 0x3FFF],
            addr=[hex(x) for x in w[9:13]],
            raw=[hex(x) for x in w],
        ))
    return out


def main(dest):
    with camera() as cam:
        c = lc.Cam(cam)
        words = c.words(BASE, 256)
        state = lc.preview_state(c)
    rows = decode(words)
    for r in rows:
        if any(int(x, 16) for x in r["raw"]):
            print(r["win"], r["cfg"], "pitch", r["pitch"][:2], "size", r["size"], "addr", r["addr"][:2])
    if dest:
        Path(dest).write_text(json.dumps(dict(state=state, windows=rows), indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
