"""Offline reconstruction of 3936x2624. STOP hung. No recording entry point."""

import struct

from s208_wi import c2, lc, pack, require, wi

SIZE = 3936, 2624
PITCH = 4080
SLOT = 16182272
SLOTS = 38
NAME = "c2b-2688-2656-3936x2624-s26-i2-p670-x3"


def configure(p, geo, pools):
    w, h = SIZE
    y = PITCH * (h + 20)
    uv = (y + 255) & ~255
    require(
        PITCH == w + 144
        and (((uv + y // 2 + 1023) & ~1023) == SLOT)
        and 128 + (h - 1) * PITCH + w <= uv
        and 128 + uv + (h // 2 - 1) * PITCH + w <= SLOT
        and pools[45][2] >= SLOTS * SLOT
        and pools[46][3] >= 2 * y
        and c2.REF_REGION >= 2 * y
        and 0xF236B000 + 2 * y <= 0xF4575C00,
        "Frame outside reserved buffers",
    )
    require(
        p["name"] == "c2b-2688-2656-3840x2560-s26-i2-p670-x3"
        and lc.prm_page(p)[0][0xA00:0xA08] == pack(72000000, 60000000),
        "Unexpected 25p profile",
    )
    ops = p["ops"]
    for name, fmt in (("size1", "<HH"), ("size2", "<HH"), ("enc_w", "<II")):
        (idx,) = [i for i, v in enumerate(ops) if v[:2] == ("prm", lc.PRM[name])]
        typ, addr, data, flag = ops[idx]
        require(struct.unpack(fmt, data) == (3840, 2560), "Geometry changed")
        ops[idx] = (typ, addr, struct.pack(fmt, w, h), flag)
    p["name"] = NAME
    geo = bytearray(geo)
    for offset in (0xD0, 0xD4):
        pos = c2.GEO_4K - c2.GEO_LO + offset
        require(struct.unpack_from("<HH", geo, pos) == (3984, 2576), "Plane mismatch")
        struct.pack_into("<HH", geo, pos, PITCH, h + 16)
    changes = [
        (c2.RING_SITE, 0x213CB929, 0x2100B929 | (SLOTS << 16)),
        (0x1012721C, 0x7090F640, 0x70F0F640),
        (c2.DESC_SITE, c2.DESC_STOCK, c2.frame_plan(h)["word"]),
        (c2.SLOT_LIT, c2.SLOT_STOCK, SLOT),
        *c2.class_ops(w, h),
    ]
    require(all(wi(a, 4) == pack(old) for a, old, _ in changes), "Unexpected WI instructions")
    return bytes(geo), changes
