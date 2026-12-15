"""Test WI producer/consumer contracts off-device. No USB and no flash images."""

import json
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC
from s190_uhd import BASE, Fixture, PRM, WIDE_LAB, FIELD_LAB, OUTPUTS, FULL, EXACT
from s198_refs import Context, RAM, ROOT, REPORTS

DEST = REPORTS / "s198-evidence"


def ring(ctx, image):
    # Follow the WI caller's argument through allocation request construction.
    # Supply the active pool base; stop before calling the OS allocator.
    for base in (0xC261EF24, 0xC18DB65C, 0xC261EDBC):
        ctx.map(base, 0x200)
    ctx.word(0xC261EF24 + 0x44, 0)
    ctx.word(0xC18DB65C + 12, 0)
    _, capacity, _, _, addr, _ = struct.unpack_from("<6I", image, 0x1136A94C - BASE)
    ctx.word(0xC261EDBC + 4 * 0x2D, addr)
    ctx.word(RAM, 2)
    result = []

    def intercept(u, a, size, user):
        if a == 0x100E4FB8:
            result.extend(struct.unpack("<4I", u.mem_read(u.reg_read(UC_ARM_REG_R0), 16)))
        u.reg_write(UC_ARM_REG_R0, 1)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for a in (0x101222E2, 0x100E4F1E, 0x10172F44, 0x100E4FB8, 0x10172F3E):
        ctx.u.hook_add(UC_HOOK_CODE, intercept, begin=a, end=a)
    (op,) = struct.unpack_from("<H", image, 0x100AE42E - BASE)
    if op >> 8 != 0x21 or not op & 255:
        raise ValueError("Unexpected slot count instruction")
    ctx.call(0x101272AA, (RAM, op & 255))
    if len(result) != 4:
        raise ValueError("No pool allocation request")
    base, total, slot, count = result
    if base != addr or total != slot * count or count != (op & 255) or total > capacity or slot % 1024:
        raise ValueError("2D capacity or alignment violation")
    return dict(base=base, total=total, capacity=capacity, slot=slot, count=count, free=capacity - total)


def validate(desc, base, slot, output):
    pitches = struct.unpack_from("<3H", desc, 0x1A)
    rows, w, h, x, y = struct.unpack_from("<5H", desc, 0x20)
    luma, chroma = struct.unpack_from("<2I", desc, 0x2C)
    p = pitches[0]
    if (w, h) != output or pitches != (p, p, p) or x != 128 or y or w + x > p or rows < h:
        raise ValueError("Descriptor or row overflow")
    if luma != base or chroma != base + ((p * (rows + 4) + 255) & ~255):
        raise ValueError("Plane start mismatch")
    padding = [chroma - luma - (h - 1) * p - x - w, base + slot - chroma - (h // 2 - 1) * p - x - w]
    if min(padding) < 0 or chroma + p * (rows + 4) // 2 > base + slot:
        raise ValueError("Plane overflow")
    return dict(
        pitch=p,
        row_tail=p - x - w,
        plane_rows=rows,
        chroma_delta=chroma - luma,
        active_tail_bytes=padding,
    )


def imp_buffer(image, page, row, origin):
    """Native movie 0x1B output and both pyramid planes using fixture state."""
    c = Context(image)
    c.map(PRM, 0x20000)
    c.write(PRM, page)
    c.word(0xD0395EC4, 0x3154474F)
    state, desc = RAM + 0x4000, RAM + 0x8000
    st = bytearray(0x4000)
    st[0] = 1
    st[0x491:0x493] = bytes((2, 2))
    c.write(state, st)
    _, total, slot, _, base, _ = struct.unpack_from("<6I", image, 0x1136A0E8 - BASE)
    c.word(desc + 4, desc + 0x200)
    c.word(desc + 0x200, base)
    c.call(0x10126074, (desc, state, 0x1B))
    pitch, uv_pitch, w, h, _, _, x, y = struct.unpack("<8H", c.u.mem_read(desc + 0x1A, 16))
    luma, chroma = struct.unpack("<2I", c.u.mem_read(desc + 0x2C, 8))
    if (
        luma != base
        or pitch != uv_pitch
        or pitch < w
        or chroma < luma + pitch * h
        or chroma + uv_pitch * h > luma + slot
        or slot * 2 > total
        or base + total > (0xB3100000 if row in (FULL, EXACT) else 0xB2C3E000)
        or (x, y) != origin
        or (w, h) != (row[4] + 4, row[5] + 4)
        or x + w > row[0]
        or y + h > row[1]
    ):
        raise ValueError("Native IMP slot or aperture mismatch")
    c.call(0x10125AA4, (desc + 0x100, state))
    q = struct.unpack("<3H", c.u.mem_read(desc + 0x102, 6))
    c.word(desc + 0x204, desc + 0x300)
    c.word(desc + 0x300, 0x88000000)
    c.call(0x10125DDA, (desc + 0x200, state))
    e = struct.unpack("<3H", c.u.mem_read(desc + 0x232, 6))
    if (
        (q[0],e[0],q[2],e[2]) != ((1050,525,4736,1584) if row in (FULL, EXACT) else (1000,500,4512,1504))
        or (row in (FULL, EXACT) and (q[1],e[1]) != (704,352))
        or min(4 * q[1], 8 * e[1]) < row[5] + 16
    ):
        raise ValueError("Pyramid extent mismatch")
    return dict(
        rect=[x, y, w, h],
        pitch=pitch,
        slot=slot,
        free=base + slot - chroma - uv_pitch * h,
        quarter=q,
        eighth=e,
    )


def run(profile, work):
    work.mkdir(parents=True, exist_ok=True)
    f = Fixture(ROOT, ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", work, profile)
    image = f.path.read_bytes()
    ctx = Context(image)
    ctx.map(PRM, 4096)
    ctx.write(PRM, f.page)
    r = ring(ctx, image)
    ctx.word(RAM + 0x1000, 2)
    expected = OUTPUTS.get(profile, (3840,2560))

    def slot(i):
        base = r["base"] + r["slot"] * i
        ctx.word(RAM + 4, RAM + 0x8000)
        ctx.word(RAM + 0x8000, base)
        ctx.call(0x101271C4, (RAM, RAM + 0x1000, 0, 0))
        return validate(ctx.u.mem_read(RAM, 0x68), base, r["slot"], expected)

    first = slot(0)
    for i in range(1, r["count"]):
        if slot(i) != first:
            raise ValueError("Ring slot mismatch")
    _, total, slot, _, addr, _ = struct.unpack_from("<6I", image, 0x1136A964 - BASE)
    if (
        total != slot * 2
        or addr + total != 0xBB821000
        or addr < f.info["pool34"]["base"] + f.info["pool34"]["bytes"]
        or slot < expected[0] * expected[1] * 3 // 2
    ):
        raise ValueError("Secondary 2E capacity or overlap")
    return dict(
        f.info,
        imp=imp_buffer(image, f.page, f.row, (f.info["imp_x"], f.info["imp_y"])),
        region=r,
        output=expected,
        descriptor=first,
        slots_checked=r["count"],
        secondary=dict(start=addr, total=total, slot=slot),
    )


if __name__ == "__main__":
    rows = [
        run(k, DEST / folder)
        for k, folder in [("c2-live-w2", "control"), (WIDE_LAB, "lab"), (FIELD_LAB, "field")]
    ]
    (DEST / "ring.json").write_text(
        json.dumps(
            dict(
                cases=rows,
                note="Unicorn 101272aa and 101271c4. Fixture pool availability, locks and OS allocator. No DMA.",
            ),
            indent=2,
        )
    )
    for r in rows:
        print(r["profile"], r["region"], r["descriptor"])
