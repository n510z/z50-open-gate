"""S198. Offline C2.60 WI AVC reference table, input queue and secondary 2E descriptor.

Related Sigma reference-tile research (different hardware, no addresses imported):
https://github.com/ijigen/fpSup/blob/f3b6b5fed9dbb0ec17a3352290b9d4485e644f72/projects/sensorlab-imx410/tools/mov_encoder_research.py
"""

import json
import struct
import sys
from pathlib import Path

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_PC
from s190_uhd import BASE, PRM, WI, checked, replace

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "emulator/reports"
sys.path[:0] = [str(ROOT / "emulator/tools"), str(ROOT / "emulator/emulator")]
from z50_native import Context, RAM

CFG, GLOBAL, REFS = 0xC1D7722C, 0xC180A7C4, 0xC1D7724C
STEP, SECONDARY = 0x10293954, 0x1136A964
REF0, REF1 = 0xF5553400, 0xF236B000
MMIO = 0x24070000


def run(image, sample, w, h, pitch, moved=True):
    src = bytearray(image)
    if moved:
        replace(src, STEP, "<I", (0xBDD800,), ((REF1 - REF0) & 0xFFFFFFFF,))
    c = Context(bytes(src))
    u = c.u
    for a, n in ((CFG - 0x28, 0x400), (GLOBAL, 0x100), (PRM, 0x20000), (MMIO, 0x2000)):
        c.map(a, n)
    cfg = [int(x, 16) for x in sample["movie_cfg"][:8]]
    if cfg[4:6] != [REF0, 0x17BB000] or cfg[6] != REF0 + cfg[5]:
        raise ValueError("unexpected W2 reference bounds")
    c.write(CFG, struct.pack("<8I", *cfg))
    c.write(CFG - 0x14, struct.pack("<BBHHHII", 0, 3, 3, 15, 0, 144000000, 144000000))
    c.word(PRM, 0x314D5250)
    c.word(PRM + 4, 4)
    c.word(0xD0395EC4, 0x3154474F)
    c.write(PRM + 0xBE0, struct.pack("<2I", w, h))
    c.write(PRM + 0x400, struct.pack("<2H", w, h))
    alloc = iter((RAM, RAM + 0x1000, RAM + 0x2000))
    writes = []
    # Fixture the queue source, allocation & locks only. Stop after context construction
    # or after the firmware attaches the generated input group, before RTOS services.
    queue = []
    off = (pitch * (h + 20) + 255) & ~255
    slot = (off + pitch * (h + 20) // 2 + 1023) & ~1023
    for i in range(3):
        addr = 0x8AF00000 + i * slot + 128
        queue.append(struct.pack("<HHIHHIHH", w, h, addr, pitch, 0, addr + off, pitch, 0))

    def hook(u, a, size, data):
        if a in (0x10293704, 0x104D5EA4):
            # Finish via the native epilogues with the original return stack.
            if a == 0x10293704:
                u.reg_write(UC_ARM_REG_PC, 0x1029310F)
            else:
                u.reg_write(UC_ARM_REG_PC, 0x104D5EAD)
            return
        val = 0
        if a == 0x1036B60C:
            val = next(alloc)
        elif a == 0x10293A48:
            c.write(u.reg_read(UC_ARM_REG_R0), queue.pop(0))
            val = 1
        elif a == 0x10172E60:
            raise ValueError("firmware error branch")
        u.reg_write(UC_ARM_REG_R0, val)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def onwrite(u, access, a, size, value, data):
        writes.append((a, value))

    for a in (
        0x10293704,
        0x104D5EA4,
        0x102BF608,
        0x1036B60C,
        0x10172DCE,
        0x10172DB0,
        0x10293A48,
        0x10172E60,
    ):
        u.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
    u.hook_add(UC_HOOK_MEM_WRITE, onwrite, begin=MMIO, end=MMIO + 0x1FFF)
    c.call(0x102935DC)
    ctx = c.read_word(GLOBAL + 0x2C)
    if c.read_word(ctx + 8) != REFS or struct.unpack("<HH", u.mem_read(RAM + 2, 4)) != (w, h):
        raise ValueError("unexpected AVC dimensions or context")
    refs = list(struct.unpack("<2I", u.mem_read(REFS, 8)))
    if refs != [REF0, REF1 if moved else REF0 + 0xBDD800]:
        raise ValueError("wrong reference address array")
    if c.call(0x10293114, (1, 1)) != 1 or queue:
        raise ValueError("input queue not consumed")
    frame = c.read_word(ctx + 12)
    size = c.read_word(REFS + 12)
    if c.read_word(frame + 4) != size or size != pitch * h * 3 // 2:
        raise ValueError("packed input size mismatch")
    c.call(0x102AB3D6, (ctx, 1, 0))
    regs = {hex(a): hex(v) for a, v in writes if a - MMIO in (0x404, 0x408, 0x480)}
    if [dict(writes)[MMIO + i] for i in (0x404, 0x408)] != refs or dict(writes)[
        MMIO + 0x480
    ] & 0x3FFF != pitch:
        raise ValueError("reference/stride registers disagree")
    entry, total, slot2, count, base, flags = struct.unpack_from("<6I", src, SECONDARY - BASE)
    if slot2 * 2 != total or slot2 != 0xFD2000:
        raise ValueError("unexpected secondary pool")
    desc = RAM + 0x5000
    c.word(desc + 4, desc + 0x100)
    c.word(desc + 0x100, base)
    # STOP caller selects by its own width before invoking 0x10127408.
    # Distinguish a changed caller width from a 3840-wide caller with a changed PRM table.
    selector = c.read_word(0x100B2FBC)
    c.map(selector, 4)
    c.write(desc + 0x30A, struct.pack("<HH", w, h))
    u.reg_write(UC_ARM_REG_R0, desc + 0x300)
    u.emu_start(0x100B2F41, 0x10127408, count=60)
    if u.reg_read(UC_ARM_REG_PC) != 0x10127408 or u.reg_read(UC_ARM_REG_R1) != selector:
        raise ValueError("unexpected 2E caller")
    selected = u.mem_read(selector, 1)[0]
    c.call(0x10127B68, (desc, selector))
    caller_pitch, caller_rows = struct.unpack("<HH", u.mem_read(desc + 0x1E, 4))
    if (selected, caller_pitch, caller_rows) != ((2, w, h) if w == 3840 else (1, 1920, 1080)):
        raise ValueError("unexpected 2E caller geometry")
    c.word(desc + 0x200, 2)
    c.call(0x10127B68, (desc, desc + 0x200))
    y, uv = struct.unpack("<II", u.mem_read(desc + 0x2C, 8))
    pitch2, rows = struct.unpack("<HH", u.mem_read(desc + 0x1E, 4))
    # 0x10127bbc..0x10127bc4 rounds the pitch, not the visible width.
    stride2 = (w+15) & ~15
    if (y, uv, pitch2, rows) != (base, base + stride2 * h, stride2, h):
        raise ValueError("unexpected 2E layout")
    tight = w * h * 3 // 2
    limits = [cfg[6] if moved else refs[1], 0xF4575C00 if moved else cfg[6]]
    return dict(
        width=w,
        height=h,
        pitch=pitch,
        moved=moved,
        refs=list(map(hex, refs)),
        avc_mmio=regs,
        packed_input_bytes=size,
        packed_input_hex=hex(size),
        available_bytes=[e - a for a, e in zip(refs, limits)],
        assumed_tight_ref_bytes=tight,
        assumed_tight_margin=[e - a - tight for a, e in zip(refs, limits)],
        pitch_based_margin=[e - a - size for a, e in zip(refs, limits)],
        pool_2e_if_caller_width_equals_output=dict(
            caller_width=w,
            index=selected,
            stride=caller_pitch,
            height=caller_rows,
            margin=slot2 - caller_pitch * caller_rows * 3 // 2,
        ),
        pool_2e=dict(
            slot=slot2,
            base=hex(y),
            chroma=hex(uv),
            stride=pitch2,
            height=rows,
            yuv420_bytes=uv - y + pitch2 * rows // 2,
            margin=slot2 - (uv - y + pitch2 * rows // 2),
        ),
    )


def main():
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    (take,) = (REPORTS / "s197-evidence/minute/w2").glob("202*.json")
    sample = json.loads(take.read_bytes())["during"]
    cases = []
    for args in (
        (3840, 2160, 3984, False),
        (3840, 2560, 3984),
        (3856, 2560, 3984),
        (3968, 2656, 4096),
        (4080, 2720, 4208),
        (4096, 2736, 4224),
        (4096, 2736, 4224, False),
        (4096, 2736, 4240),
        (4200, 2816, 4352),
    ):
        case = run(image, sample, *args)
        cases.append(case)
        print(args, case["avc_mmio"], case["packed_input_hex"], case["pool_2e"]["margin"], flush=True)
    if cases[1]["refs"] != sample["refs"][:2] or cases[1]["packed_input_hex"] != sample["input3"][1]:
        raise ValueError("W2 observation does not match")
    report = dict(
        input_sha256=WI,
        sample=take.relative_to(ROOT).as_posix(),
        methods=dict(
            refs="0x102935dc -> 0x102936e8/0x102936ec, literal 0x10293954, context 0x102aab60",
            input="0x10293114 -> 0x102931b6..0x102931ce saves input byte count at 0xc1d77258",
            mmio="0x102ab3d6 -> 0x102ab3e6..0x102ab434, reference bases and input pitch",
            secondary="0x10127b68 + PRM1 size index 2, pool record 0x1136a964. Also test 0x100b2f40..0x10127408 before allocation and replay its selected index.",
        ),
        limitations=[
            "Synthetic queue, allocator, lock and RTOS boundaries. MMIO backed by RAM, no DMA.",
            "No reference size in the two base registers. Margins are models, not measured writes.",
            "Pool 2E use during REC is not established. Its margins assume contiguous YUV420.",
            "Geometry fixture only. No camera or QEMU runs, no flash or image output.",
        ],
        cases=cases,
    )
    dest = REPORTS / "s198-evidence/refs.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
