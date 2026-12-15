"""Single-mode WI 4K40 laboratory image. Never use on a camera or for other modes."""

import struct

from s190_uhd import BASE, replace
from s204_40_lab import candidate


def patch_guest(data):
    # Use the UHD30 slot only. No change to the original allocation ceiling.
    image = candidate(data)
    replace(image, 0x11382F64, "<II", (30000, 1001), (40000, 1000))
    # 20 frames per audio group * 1200 stereo s16 pairs.
    for addr in (0x101CF720, 0x10276414, 0x104D10A8, 0x104F5484):
        replace(image, addr, "<I", (96096,), (96000,))
    # Scale 1000 normally implies 25p with groups of 12 pictures. Use the
    # literal above instead of falling through to the 92160 byte constant.
    replace(image, 0x104F50F8, "<H", (0xD101,), (0xE001,))
    # Complete GOP: use the same rational duration helper as partial GOPs.
    replace(image, 0x102776CC, "<H", (0xB19E,), (0xBF00,))
    # Index 2 converts frames to milliseconds. MOVW r2,#40000 then share
    # the exact-1000 denominator path with PAL rates.
    replace(image, 0x10463A98, "6s", (bytes.fromhex("47f2305205e0"),), (bytes.fromhex("49f6404201e0"),))
    if struct.unpack_from("<I", image, 0x100E59A8 - BASE) != (96096,):
        raise ValueError("Unexpected PCM allocation")
    return image
