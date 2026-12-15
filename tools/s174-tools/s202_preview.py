"""S202. Offline STOP pool 0x2E descriptor experiment. No USB, DMA or QEMU."""

import json
import struct
from hashlib import sha256

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP
from unicorn.arm_const import UC_ARM_REG_R5, UC_ARM_REG_R6
from s198_refs import BASE, PRM, RAM, REPORTS, ROOT, SECONDARY, WI, Context, checked
from z50_native import STACK

OUT = REPORTS / "s202-evidence"
LAB = REPORTS / "s200-evidence/exact-4176"
SHA = "f133e472b152d3ac9b10e5a64b175b52bf69105160cd7342f47aabef9f62d52d"


def require(ok, note):
    if not ok:
        raise ValueError(note)


def experiment(image, name, dimensions, expected_index, prm, expected, slot_no, *, table_size=(4176, 2784)):
    """Execute native width selection, pool choice and plane geometry with a supplied region."""
    _, total, slot, _, base, _ = struct.unpack_from("<6I", image, SECONDARY - BASE)
    require(total == 2 * slot and base + total == 0xBB821000, "pool extent")
    start = base + slot_no * slot
    c = Context(image)
    u = c.u
    c.map(PRM, 0x20000)
    c.word(PRM, 0x314D5250 if prm else 0)
    c.word(PRM + 4, 4)
    c.word(0xD0395EC4, 0x3154474F)
    c.write(PRM + 0x400, struct.pack("<4H", *table_size, *table_size))
    selector = c.read_word(0x100B2FBC)
    c.map(selector, 4)
    desc = RAM + 0x5000
    c.word(desc + 4, desc + 0x100)
    c.write(desc + 0x100, struct.pack("<II", start, slot))
    c.write(desc + 0x30A, struct.pack("<HH", *dimensions))
    calls = []

    def stub(u, pc, size, data):
        r0, r1 = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1)
        if pc == 0x101222E2:
            require(r0 == 0x2E, "pool check")
            value = 1
        elif pc == 0x100E4DCC:
            require(r0 == 1 and r1 == 0x2E, "pool allocation")
            value = desc
        elif pc == 0x101DB080:
            require((r0, r1) == (start, slot), "buffer arguments")
            value = 0
        else:
            raise ValueError("unexpected hook")
        calls.append(hex(pc))
        u.reg_write(UC_ARM_REG_R0, value)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for pc in (0x101222E2, 0x100E4DCC, 0x101DB080):
        u.hook_add(UC_HOOK_CODE, stub, begin=pc, end=pc)
    u.reg_write(UC_ARM_REG_R0, desc + 0x300)
    u.reg_write(UC_ARM_REG_SP, STACK + 0xF0000)
    u.emu_start(0x100B2F41, 0x100B2F76, count=20000)
    require(
        u.reg_read(UC_ARM_REG_PC) == 0x100B2F76
        and u.reg_read(UC_ARM_REG_R0) == desc
        and len(calls) == 3,
        "incomplete caller",
    )
    index = u.mem_read(selector, 1)[0]
    raw = bytes(u.mem_read(desc, 0x68))
    yp, cp, stride, rows, w, h, x, y = struct.unpack_from("<8H", raw, 0x1A)
    luma, chroma = struct.unpack_from("<II", raw, 0x2C)
    require(index == expected_index and (w, h) == expected, "selector or size")
    require(yp == cp == stride == ((w + 15) & ~15) and rows == h and x == y == 0, "pitch or origin")
    require(
        luma == ((start + 511) & ~511) and chroma == ((luma + stride * h + 15) & ~15), "plane alignment"
    )
    margin420 = start + slot - (chroma + cp * (h // 2))
    margin422 = start + slot - (chroma + cp * h)
    # The next classifier sees the prepared descriptor at +0x18 on the
    # successful path through 100b2f8c..100b2fa0. Replay its test in isolation.
    u.reg_write(UC_ARM_REG_R5, desc + 0x18)
    u.emu_start(0x100B2E3B, 0x100B2ED2, count=40)
    require(u.reg_read(UC_ARM_REG_PC) == 0x100B2ED2, "secondary classifier")
    second = u.reg_read(UC_ARM_REG_R6)
    return dict(
        case=name,
        slot_index=slot_no,
        slot_bytes=slot,
        caller=dimensions,
        prm=prm,
        downstream_class_if_unmodified=second,
        index=index,
        visible=[w, h],
        pitch_y_uv=[yp, cp],
        plane_rows=rows,
        base=hex(start),
        luma=hex(luma),
        chroma=hex(chroma),
        chroma_offset=chroma - luma,
        end_exclusive=hex(start + slot),
        margin_if_420=margin420,
        margin_if_422=margin422,
        descriptor_hex=raw.hex(),
    )


def main():
    guest = bytes(checked(LAB / "uhd25.lab", SHA))
    stock = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    mounted = json.loads((REPORTS / "s201-evidence/capacity1/expanded.json").read_bytes())
    observed = mounted["pools"]["46"][1:4]
    _, total, slot, _, base, _ = struct.unpack_from("<6I", guest, SECONDARY - BASE)
    require(observed == [base, total, slot], "S201 differs")
    wide = (4176, 2784)
    uhd = (3840, 2160)
    fhd = (1920, 1080)
    # In-memory what-if: hold the same end address, allow full-height UV.
    upper = (4176 * 2784 * 2 + 2047) & ~2047
    hypothetical = bytearray(guest)
    struct.pack_into(
        "<6I", hypothetical, SECONDARY - BASE, 104, upper * 2, upper, 0, 0xBB821000 - 2 * upper, 0x700
    )
    require(0xBB821000 - 2 * upper >= sum(mounted["child"]["region"][1:3]), "overlap")
    cases = [
        (guest, "4176-active", wide, 2, True, wide),
        (guest, "4176-split-stop", wide, 2, False, uhd),
        (guest, "3840-caller-after-split", uhd, 1, False, fhd),
        (stock, "WI-stock", uhd, 2, False, uhd),
        (stock, "WI-active-wide-table-only", uhd, 2, True, wide),
        (stock, "WI-wide-caller-only", wide, 1, True, fhd),
        (bytes(hypothetical), "hypothetical-full-uv", wide, 2, True, wide),
    ]
    rows = []
    for args in cases:
        for k in (0, 1):
            row = experiment(*args, k)
            rows.append(row)
            print(
                row["case"],
                k,
                row["visible"],
                row["pitch_y_uv"],
                row["chroma"],
                row["margin_if_420"],
                row["margin_if_422"],
                row["downstream_class_if_unmodified"],
            )
    result = dict(
        source_sha256=sha256(stock).hexdigest(),
        guest_sha256=sha256(guest).hexdigest(),
        entry="0x100b2f40 -> 0x10127408 -> 0x10127b68, return at 0x100b2f76",
        stubs=[
            "0x101222e2: available",
            "0x100e4dcc: pool descriptor",
            "0x101db080: post-allocation service",
        ],
        limitation="Isolated WI ARM instructions with fixture PRM, selector input, region and stubbed services. No proof of run-time caller, chroma format or DMA writes. S201 observed pool capacity in LV only.",
        cases=rows,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "preview.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
