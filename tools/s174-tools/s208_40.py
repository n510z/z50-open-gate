"""Offline postmortem only. Profile 40a caused a reboot on Z50 WI."""

import struct

from s208_lv40 import CLOCK, ORIGINAL, TEST
from s208_wi import Journal, pack, require, wi

TABLE = 0x11382F54
SCRATCH = 0xD038EA00
PTR = 0x10255BFC


def plan(c, save):
    j = Journal(c, save)
    tbl = bytearray(wi(TABLE, 56))
    require(
        c.read(TABLE, 56) == tbl and struct.unpack_from("<2I", tbl, 16) == (30000, 1001), "Rate table"
    )
    struct.pack_into("<II", tbl, 16, 40000, 1000)
    original = c.read(SCRATCH, 56)
    require(sum((b ^ 0x55).bit_count() for b in original) <= 140, "Time scratch occupied")
    j.add(SCRATCH, original, bytes(tbl))
    j.add(PTR, pack(TABLE), pack(SCRATCH))
    for a in (0x101CF720, 0x10276414, 0x104D10A8, 0x104F5484):
        j.add(a, pack(96096), pack(96000))
    require(c.word(0x100E59A8) == 96096, "Changed PCM allocation")
    for a, x, y in [
        (0x104F50F8, "01d1", "01e0"),
        (0x102776CC, "9eb1", "00bf"),
        (0x10463A98, "47f2305205e0", "49f6404201e0"),
    ]:
        b = bytes.fromhex(x)
        orig = wi(a, (len(b) + 3) & ~3)
        require(orig.startswith(b), "Duration helper")
        j.add(a, orig, bytes.fromhex(y) + orig[len(b) :], True)
    for a in (0x106459D0, 0x106459EC):
        j.add(
            a, struct.pack("<IIIHH", 30000, 1001, 0, 1, 15), struct.pack("<IIIHH", 40000, 1000, 0, 1, 20)
        )
    for a in (0x10120838, CLOCK):
        j.add(a, pack(ORIGINAL), pack(TEST))
    return j


if __name__ == "__main__":
    raise SystemExit("40a disabled after a camera reboot. Offline tests only.")
