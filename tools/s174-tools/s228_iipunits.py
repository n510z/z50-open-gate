# SPDX-License-Identifier: GPL-3.0-or-later
"""S228. Read-only snapshot of the IIP job configuration on the camera.

Reads the IIP control block (0x20100000), the window table (0x20100400,
16 x 0x40), the unit table (0x20100800, 0x20 per unit) and, for every
unit with a RAM list, the list words decoded the same way as the QEMU
model (nikon-z50-iip-video.h, z50_iip_unit_words): head = off | n << 16,
bit 28 = another head follows. Scaler units 5/6/7/36 (AFN0..3 in the
M10V map) carry a RAM descriptor at list word 0x54: origin, step, dst.
Units 8/22 are FRECT0/1 (mesh transform), 14/15 the SL stores of window 1.
No register is written.
"""

import json
import sys
from pathlib import Path

IIP = 0x20100000
SCALERS = (5, 6, 7, 36)


def packets(read, lst, limit=64):
    """All list packets as {register offset: value}."""
    out = {}
    for _ in range(16):
        head = read(lst, 1)[0]
        off, n = head & 0xFFFF, (head >> 16) & 0xFF
        if not n or off & 3 or off + (n - 1) * 4 > 0x1000 or n > limit:
            return None
        for j, x in enumerate(read(lst + 4, n - 1) if n > 1 else []):
            out[off + 4 * j] = x
        if not head & 0x10000000:
            return out
        lst += 4 * n
    return None


def movie_units(words, units=(8, 22, 14, 15)):
    """Fast movie-path view: FRECT0/1 (8, 22) and the window-1 stores SL4/SL5 (14, 15).

    FRECT (M10V im_iip_param.h): 0x50 FRPCNT = cells H | V << 16, 0x54 PADRS,
    0x58 OUTSIZE. SL on WI 148 sits 0x20 above the M10V STS map: 0x40 HSIZE
    (start | end << 16), 0x44 VSIZE, 0x48 PHSZ (cell widths), 0x4C PVSZ.
    """
    out = dict(windows={}, units={})
    for n in (1, 8):
        w = words(IIP + 0x400 + 0x40 * n, 16)
        out["windows"][n] = dict(pitch=w[4] & 0x3FFFF, size=[w[8] & 0x7FFF, (w[8] >> 16) & 0x3FFF],
                                 uv=hex(w[10]))
    for n in units:
        row = words(IIP + 0x800 + 0x20 * n, 8)
        u = dict(state=row[0], list=hex(row[4]))
        if 0xC0000000 <= row[4] < 0xD0000000:
            regs = packets(words, row[4])
            if regs:
                u["regs"] = {hex(k): hex(v) for k, v in sorted(regs.items())}
                if n in (8, 22):
                    if 0x50 in regs:
                        f = regs[0x50]
                        # M10V FRPVCNT is 8 bits. WI writes 12, preserve both views.
                        u["cells"] = [f & 0x1FF, (f >> 16) & 0xFF]
                        u["wi_v12"] = (f >> 16) & 0xFFF
                    u["outsize"] = hex(regs[0x58]) if 0x58 in regs else None
                else:
                    if not all(k in regs for k in (8, 0x40, 0x44, 0x48, 0x4C)):
                        out["units"][n] = u
                        continue
                    hs, vs, ph, pv = (regs[k] for k in (0x40, 0x44, 0x48, 0x4C))
                    u["h"] = [hs & 0x3FFF, (hs >> 16) & 0x3FFF]
                    u["v"] = [vs & 0x3FFF, (vs >> 16) & 0x3FFF]
                    u["cell"] = [ph & 0x3FFF, (ph >> 16) & 0x3FFF, pv & 0x3FFF, (pv >> 16) & 0x3FFF]
                    u["win"] = regs.get(0x08, 0) & 15
        out["units"][n] = u
    return out


def snapshot(words):
    """words(addr, n) -> list of n 32-bit values (camera or QEMU)."""
    regs = words(IIP, 0x80)
    win = words(IIP + 0x400, 256)
    units = words(IIP + 0x800, 0x140)
    out = dict(regs=[hex(x) for x in regs], windows=[], units={})
    for n in range(16):
        w = win[n * 16:(n + 1) * 16]
        if any(w):
            out["windows"].append(dict(win=n, cfg=hex(w[0]), pitch=[x & 0x3FFFF for x in w[4:6]],
                                       size=[w[8] & 0x7FFF, (w[8] >> 16) & 0x3FFF],
                                       addr=[hex(x) for x in w[9:12]]))
    for n in range(0x140 // 8):
        row = units[n * 8:n * 8 + 8]
        if not any(row):
            continue
        u = dict(state=row[0], list=hex(row[4]))
        if 0xC0000000 <= row[4] < 0xD0000000:
            regs = packets(words, row[4])
            if regs:
                u["regs"] = {hex(k): hex(v) for k, v in sorted(regs.items())}
                pa = regs.get(0x54, 0)
                if n in SCALERS and 0x80000000 <= pa and not pa & 3:
                    q = words(pa, 8)
                    u["scale"] = dict(src=[hex(regs.get(0x14, 0)), hex(regs.get(0x18, 0))],
                                      origin=[hex(q[0]), hex(q[1])], step=[hex(q[2]), hex(q[5])],
                                      dst=[q[6] & 0xFFFF, q[6] >> 16], extra=[hex(q[3]), hex(q[4]), hex(q[7])])
        out["units"][n] = u
    return out


def main(dest, fast):
    from s208_wi import camera, lc

    with camera() as cam:
        c = lc.Cam(cam)
        snap = movie_units(c.words) if fast else snapshot(c.words)
        snap["state"] = lc.preview_state(c)
    for n, u in snap["units"].items():
        print(n, {k: v for k, v in u.items() if k != "regs"})
    print(snap["windows"])
    if dest:
        with Path(dest).open("x") as f:
            json.dump(snap, f, indent=1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--fast"]
    main(args[0] if args else None, "--fast" in sys.argv)
