"""Bound the centred-photo hypothesis separately from AVC restart constraints.

Only native instruction slices in memory. No connection to any camera.
"""

import json
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP, UC_ARM_REG_PC
from s198_isp import scaler, require, EVIDENCE, ROOT, WI, checked
from s197_width import trace, avc_budget
from z50_native import Context, RAM


def restart(c, width, height):
    """Read model D08 through the real WI decoder, stop before any MMIO calls."""
    mbw, mbh = (width + 15) // 16, (height + 15) // 16
    d08 = ((mbh - 1) & 255) << 8 | ((mbw - 1) & 255)
    sp = RAM + 0x10000
    u = c.u
    u.reg_write(UC_ARM_REG_SP, sp)
    u.reg_write(UC_ARM_REG_R4, RAM)
    c.word(sp + 0x24, d08)
    for begin, end in ((0x104D5B4C, 0x104D5B62), (0x104D5B6C, 0x104D5B82)):
        u.emu_start(begin | 1, end, count=20)
        require(u.reg_read(UC_ARM_REG_PC) == end, "Unexpected WI restart branch")
    actual = [u.reg_read(reg) for reg in (UC_ARM_REG_R5, UC_ARM_REG_R6)]
    size = c.read_word(sp + 8)
    require(size == actual[0] * actual[1] * 384, "Unexpected restart byte count")
    return dict(
        model_d08=hex(d08),
        needed_mb=[mbw, mbh],
        read_mb=actual,
        bytes=size,
        representable=actual == [mbw, mbh],
    )


def framing(x, y, w, h, ratio):
    """Theoretical margins relative to 5568x3712 centred in 5600x3728."""
    lo = x * ratio, 26 + y * ratio - 32
    hi = (x + w) * ratio, 26 + (y + h) * ratio - 32
    margins = [16 - lo[0], hi[0] - 5584, 8 - lo[1], hi[1] - 3720]
    return dict(
        start=lo,
        end=hi,
        margin_lrtb=margins,
        inside_scene=lo[0] >= 0 and lo[1] >= -0.5 and hi[0] <= 5600 and hi[1] <= 3728,
        includes_centred_still=min(margins) >= 0,
    )


def main():
    image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    c = Context(image)
    # Test IMP Y=4 rather than 2 to keep the theoretical first row inside
    # the scene after changing from 7/5 to 4/3. Two more rows are guards.
    out = dict(
        sha256=WI,
        source_W2=framing(10, 4, 3980, 2656, 7 / 5),
        candidate=framing(10, 6, 4180, 2792, 4 / 3),
        cases=[],
        limits=[
            "Centred still is hypothetical. No optics, phase or hardware proof.",
            "D08 supplied as in QEMU. WI consumer only. Actual restart usage unknown.",
            "No frame completion, rate or end-to-end sensor verification.",
        ],
    )
    for w, h in [(3840, 2560), (4080, 2720), (4096, 2736), (4180, 2792), (4200, 2800), (4200, 2816)]:
        s = scaler(image, 4180, 2792, w, h, y_start=6)
        within = all(
            0 <= a < b <= limit for a, b, limit in zip(s["origin"], s["end_exclusive"], [4200, 2816])
        )
        g = trace(image, w, h, 25)
        regs = {r["address"]: r["value"] for r in g["mmio_writes"]}
        dims = [regs[a] & 0x7FFF for a in ("0x24070e00", "0x24070e04")]
        r = restart(c, w, h)
        print(w, h, dims, r["read_mb"], s["origin"], s["end_exclusive"], flush=True)
        out["cases"].append(
            dict(
                output=[w, h],
                serialized=dims,
                exact_3_2=w * 2 == h * 3,
                scaler=s,
                window_valid=within,
                enlarges=any(v < 1 for v in s["step"]),
                restart=r,
                budget=avc_budget(w, h),
                nominal_footprint=framing(*s["origin"], w * s["step"][0], h * s["step"][1], 4 / 3)
                if within
                else None,
            )
        )
    (EVIDENCE / "s198-evidence/framing.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
