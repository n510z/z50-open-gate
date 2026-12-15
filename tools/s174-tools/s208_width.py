"""Offline reconstruction of failed 4080 trial. No recording or USB."""

import struct

from s208_wi import c2, lc, pack, require, wi

W, H = 4080, 2720
PITCH = W + 144
PLANE = H + 16
Y = PITCH * (PLANE + 4)
CHROMA = (Y + 255) & ~255
SLOT = (CHROMA + Y // 2 + 1023) & ~1023
COUNT = 35


def validate(state):
    ring = state["pools"][45]
    secondary = state["pools"][46]
    require(
        (
            W * 2 == H * 3
            and W % 16 == H % 16 == 0
            and W // 16 <= 256
            and SLOT == 0x108E800
            and ring[1] == 0x8AF00000
            and COUNT * SLOT <= ring[2]
            and ring[1] + ring[2] == state["pools"][27][1]
            and secondary[3] >= Y * 2
            and secondary[1] + secondary[2] == 0xBB821000
            and 128 + (H - 1) * PITCH + W <= CHROMA
            and CHROMA + 128 + (H // 2 - 1) * PITCH + W <= SLOT
            and min(0xF6D0E400 - c2.REF_BASE, 0xF4575C00 - 0xF236B000) >= Y * 2
        ),
        "Output dimensions exceed verified bounds",
    )


def change(profile, geometry):
    require(profile["name"] == "c2b-2688-2656-3840x2560-s26-i2-p670-x3", "Unknown input")
    profile["name"] = profile["name"].replace("3840x2560", "4080x2720")
    ops = profile["ops"]
    for k, fmt in (("size1", "<HH"), ("size2", "<HH"), ("enc_w", "<II")):
        (idx,) = [i for i, v in enumerate(ops) if v[:2] == ("prm", lc.PRM[k])]
        typ, addr, b, flag = ops[idx]
        require(struct.unpack(fmt, b) == (3840, 2560), "Unknown PRM")
        ops[idx] = (typ, addr, struct.pack(fmt, W, H), flag)
    geo = bytearray(geometry)
    for pos in (0xD0, 0xD4):
        a = c2.GEO_4K - c2.GEO_LO + pos
        require(struct.unpack_from("<HH", geo, a) == (3984, 2576), "Unknown output plane")
        struct.pack_into("<HH", geo, a, PITCH, PLANE)
    return bytes(geo)


def words():
    changes = [
        (c2.RING_SITE, 0x213CB929, 0x2100B929 | (COUNT << 16)),
        (0x1012721C, 0x7090F640, 0x0080F241),
        (c2.DESC_SITE, c2.DESC_STOCK, 0x842222B0),
        (c2.SLOT_LIT, c2.SLOT_STOCK, SLOT),
        *c2.class_ops(W, H),
    ]
    require(all(wi(a, 4) == pack(old) for a, old, new in changes), "Original mismatch")
    return changes
