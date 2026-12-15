"""QEMU-only WI input expansion. No camera operations or persistent image build.

T1/T2 parameters come from the measured Z50 donor in s198_isp. The donor
timing is uncalibrated at this size. The disposable WI image must already
have W2 geometry, before any changes to encoder width.
"""

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROW = (4200, 2816, 5, 8, 4180, 2792, 4180, 2792)
PITCH = 6304
RAW_SIZE = PITCH * ROW[1]
POOL = 0xB0364000
END = 0xB3100000
SLOT = (END - POOL) // 2


def expand(data, page, *, exact=False):
    from s190_uhd import BASE, STOCK, checked, parameters, replace
    from s198_isp import candidate

    stock = checked(ROOT / "emulator/firmware/extracted/z50-eg-stock.bin", STOCK)
    if page != parameters(stock):
        raise ValueError("Expected the unchanged W2 PRM page")
    prm = candidate(stock)
    struct.pack_into("<3H", prm, 8, PITCH, *ROW[:2])
    raw_table = struct.unpack_from("<I", data, 0x11369B48 + 4 * 0x11 - BASE)[0]
    if raw_table != 0x1136A304:
        raise ValueError("Unexpected WI raw pool pointer")
    raw_pool = struct.unpack_from("<6I", data, raw_table - BASE)
    if raw_pool != (104, 0x46A0000, 0x11A8000, 4, 0x82800000, 0x701) or RAW_SIZE > raw_pool[2]:
        raise ValueError("Unexpected WI raw pool capacity")
    if PITCH < ROW[0] * 3 // 2 or PITCH % 16 or 4192 * 2796 * 2 > SLOT:
        raise ValueError("Packed input or 1B capacity")
    # Preserve the entire width-specific encoder table at +d0/+d4.
    # This allows the same input to be tested with multiple encoder fixtures.
    patch = bytearray(data)
    replace(patch, 0x101247AC, "<I", (6000 * 2688,), (RAW_SIZE,))
    replace(
        patch,
        0x1136A0E8,
        "<6I",
        (104, 0x28DA000, 0x146D000, 0, POOL, 0x700),
        (104, SLOT * 2, SLOT, 0, POOL, 0x700),
    )
    for table in (0x11369B48, 0x1136A118):
        for pid, ptr in enumerate(struct.unpack_from("<81I", patch, table - BASE)):
            if not ptr or ptr == 0x1136A0E8:
                continue
            _, size, _, _, addr, _ = struct.unpack_from("<6I", patch, ptr - BASE)
            if size and addr < END and addr + size > POOL:
                raise ValueError(f"1B overlaps WI pool {pid:#x}")
    cw, x = (4188, 4) if exact else (4180, 8)
    row = (4200, 2816, (x + 2) // 2, 8, cw, 2792, cw, 2792)
    for base, old, new in (
        (0x11369494, (3984, 2660), (cw + 4, 2796)),
        (0x113694A8, (8, 2), (x, 4)),
        (0x113694BC, (3980, 2656), (cw, 2792)),
        (0x113694F8, (3984, 1330), (cw + 4, 1398)),
        (0x113690E8, (1000, 668), (1050, 704)),
        (0x11369160, (500, 334), (525, 352)),
    ):
        for k in range(5):
            replace(patch, base + 4 * k, "<2H", old, new)
    for k in (0, 8, 12):
        replace(patch, 0x11369510 + k, "<2H", (3984, 2660), (cw + 4, 2796))
        replace(patch, 0x11369538 + k, "<2H", (3980, 2656), (cw, 2792))
    data[:] = patch
    page[:] = prm
    return {
        "raw_pitch": PITCH,
        "raw_size": RAW_SIZE,
        "raw_slot": raw_pool[2],
        "imp_x": x,
        "imp_y": 4,
        "isp_row": row,
        "pyramid": (704, 352),
        "pool1b": {"base": POOL, "slot": SLOT, "bytes": SLOT * 2},
        "donor_t2_b": 1638,
        "timing_verified": False,
        "photo_alignment_verified": False,
        "experimental": True,
    }
