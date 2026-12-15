# SPDX-License-Identifier: GPL-3.0-or-later
"""S200. Offline WI AVC start, NAL interrupt, STOP and a distinct D08 control.

Typed driver slots are produced by native 102bef22, not inferred from addresses.
No QEMU, camera, actual compression, RTOS servicing, DMA or firmware patches.
"""

import json
import struct
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_PC
from s198_refs import Context, RAM, MMIO, ROOT, REPORTS, WI, checked, REF0, REF1
from s197_width import avc_budget

OUT = REPORTS / "s200-evidence"
STATE, CTX, FRAME, REFS, NAL = (RAM + i * 4096 for i in range(1, 6))
MSG = RAM + 0x10000
QUEUE = 0xC1D77508
ENTRY, DISPATCH, STOP = 0x104D5F92, 0x104D5BB8, 0x104D60BA


def require(test, msg):
    if not test:
        raise ValueError(msg)


def probe(image, sample, w, h, encoder, *, width_control=False):
    c = Context(image)
    u = c.u
    for a, n in [
        (MMIO, 0x1000),
        (0xC1D44000, 0x1000),
        (0xC1806E40, 0x100),
        (0xC1D774C4, 0x9000),
        (0xC180A7C4, 0x100),
    ]:
        c.map(a, n)
    # 102bedb8 key/value registry. Empty mode slots and single-session state.
    c.word(0xC1D44808 - 0x80, 0x119E1D60)
    c.word(0xC1D44808 - 0x80 + 4, STATE)
    c.word(STATE + 0x18, 0xFF)
    reads = []
    writes = []
    events = []
    signals = []
    hits = []
    phase = "construct"

    def hook(u, a, size, _):
        r1 = u.reg_read(UC_ARM_REG_R1)
        if width_control and a == 0x102AAC10:
            # S223 isolated setup only. Do not change the original WI image.
            p = u.reg_read(UC_ARM_REG_R0)
            require(p == RAM and (w, h) in ((4096, 2032), (4160, 2000), (4176, 1984)),
                    "unexpected width test")
            require(struct.unpack("<3H", u.mem_read(p + 2, 6)) == (w, h, 25)
                    and u.mem_read(p + 97, 1)[0] == 41, "unexpected WI parameters")
            c.write(p + 97, bytes([51]))
        if a == 0x1036B60C:
            caller = u.reg_read(UC_ARM_REG_LR) & ~1
            r = {0x102AA8CE: RAM, 0x102AB5BC: MSG}[caller]
        elif a in (0x10173180, 0x10173186, 0x1017318E, 0x10172E60, 0x1036B638):
            if a == 0x10172E60:
                signals.append(hex(r1))
            r = 0
        elif a == 0x104ED59E:
            events.append(list(struct.unpack("<4I", u.mem_read(r1, 16))))
            r = 0
        elif a == 0x102AAC0C:
            event = u.mem_read(r1, 1)[0]
            events.append([event])
            if event != 8:
                return
            # End at the STOP notification, before RTOS release.
            r = 0
        else:
            hits.append(hex(a))
            return
        u.reg_write(UC_ARM_REG_R0, r)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for a in (
        0x1036B60C,
        0x10173180,
        0x10173186,
        0x1017318E,
        0x10172E60,
        0x1036B638,
        0x102AAC0C,
        0x104ED59E,
        0x104D5356,
        0x104D5842,
        0x104D5AF8,
        0x10293552,
        0x102AB4C0,
        0x102AAC10,
    ):
        u.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)

    def rd(u, access, a, size, value, _):
        reads.append([phase, hex(a - MMIO)])

    def wr(u, access, a, size, value, _):
        writes.append((a - MMIO, value))

    u.hook_add(UC_HOOK_MEM_READ, rd, begin=MMIO, end=MMIO + 4095)
    u.hook_add(UC_HOOK_MEM_WRITE, wr, begin=MMIO, end=MMIO + 4095)
    mbw, mbh = (w + 15) // 16, (h + 15) // 16
    packed = ((mbh - 1) & 255) << 8 | ((mbw - 1) & 255)
    c.word(MMIO + 0xD08, packed)
    if not encoder:
        # Mode 1 control only. Firmware's separate path with an injected raw
        # completion IRQ, not a demonstration of stream restart in mode 2.
        c.word(STATE + 8, 1)
        c.word(STATE + 12, CTX)
        c.word(STATE + 4, 1)
        c.word(CTX + 0x14, REF0)
        c.word(MMIO + 0x4D4, w * h)
        phase = "type1_irq_800"
        c.call(DISPATCH, (0x800,))
        require(reads[1][1] == "0xd08" and events[0][0] == 2 and "0x104d5842" in hits, "control")
        return dict(
            reads=reads,
            packed=hex(packed),
            returned_bytes=events[0][1],
            expected_padded_bytes=mbw * mbh * 384,
            callback=events[0][0],
            hits=hits,
        )
    # Constructor args as in encoder_geometry_lab. Keep the recorded bank
    # bases, queue widths, slot count and callback. Rebase all local pointers.
    args = (15, 1, w, h, 144000000 >> 10, 144000000 >> 10, 25, 1, 20, 1, 0, 0, 0, 5, 1, 1, 1, 1, CTX)
    require(c.call(0x102AA8B2, args) == 0 and c.read_word(CTX) == RAM, "constructor")
    context = [int(x, 16) for x in sample["ctx"]]
    require(context[1] == 0x10293553 and context[11] == 0x4000, "camera layout")
    context[0] = RAM
    context[2] = REFS
    context[3] = FRAME
    context[5] = FRAME + 0x100
    context[12] = 0
    context[13] = NAL
    c.write(CTX, struct.pack("<16I", *context))
    c.word(CTX + 0x40, NAL + 0x4000)
    c.word(REFS, REF0)
    c.word(REFS + 4, REF1)
    pitch = (w + 159) & ~15
    plane = pitch * (((h + 15) & ~15) + 20)
    offset = (plane + 255) & ~255
    slot = (offset + plane // 2 + 1023) & ~1023
    addresses = []
    for j, key in enumerate(("input3", "input5")):
        group = [int(x, 16) for x in sample[key]]
        require(len(group) == 22 and group[0] == 3, "WI descriptor")
        for k in range(3):
            y = 0x8AF00080 + slot * (j * 3 + k)
            group[2 + k * 3 : 5 + k * 3] = [y, y + offset, pitch * h * 3 // 2]
            addresses.extend([y, y + offset])
        group[1] = group[19] = pitch * h * 3 // 2
        group[20] = pitch
        c.write(FRAME + 0x100 * j, struct.pack("<22I", *group))
    phase = "start"
    require(c.call(ENTRY, (CTX,)) == 0, "start returned error")
    kind = c.read_word(STATE + 8) & 255
    require(kind == 2 and c.read_word(STATE + 12) == CTX, "type or pointer")
    regs = dict(writes)
    require([v for a, v in writes if a == 0x43C] == addresses, "Y/UV source addresses")
    require(
        (regs[0xE00] & 32767, regs[0xE04], regs[0x480] & 0x3FFF, regs[0x454]) == (w, h, pitch, 2),
        "layout",
    )
    phase = "sync"
    c.call(DISPATCH, (0x80,))
    phase = "nal"
    c.word(NAL, 0x8AF00080)
    c.word(NAL + 4, 0x28012345)
    c.word(MMIO + 0xEA4, 1)
    c.call(DISPATCH, (0x1000,))
    entry = QUEUE + 8 + c.read_word(QUEUE) * 0xC4
    n, typ, length, addr = struct.unpack("<4I", u.mem_read(entry, 16))
    require((n, typ & 255, length, addr) == (1, 5, 0x12345, 0x8AF00080), "NAL callback")
    phase = "stop"
    require(c.call(STOP, (CTX,)) == 0, "stop command")
    c.call(DISPATCH, (0x8000,))
    require([x[0] for x in events] == [7, 4, 8] and "0x104d5356" in hits, "events")
    require(not any(off == "0xd08" for _, off in reads) and ["nal", "0xea4"] in reads, "wrong register")
    return dict(
        output=[w, h],
        driver_type=kind,
        step=pitch,
        slot=slot,
        reads=reads,
        hits=hits,
        regs={hex(k): hex(regs[k]) for k in (0xE00, 0xE04, 0x480, 0x440, 0x454, 0xC80, 0xC84, 0xC88)},
        callbacks=events,
        signals=signals,
        nal=[n, typ & 255, length, hex(addr)],
        level=u.mem_read(RAM + 0x61, 1)[0],
        c80=regs[0xC80],
        blocks=mbw * mbh,
        difference=regs[0xC80] - mbw * mbh,
        exact_3_2=2 * w == 3 * h,
        aligned=(w | h) % 16 == 0,
        budget=avc_budget(w, h),
    )


def main():
    image = bytes(checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI))
    (journal,) = (REPORTS / "s199-evidence/minute/guard").glob("202*.json")
    sample = json.loads(journal.read_bytes())["during"]
    cases = []
    for w, h in [
        (3840, 2160),
        (3840, 2560),
        (4080, 2720),
        (4096, 2730),
        (4096, 2736),
        (4112, 2736),
        (4128, 2752),
        (4176, 2784),
        (4200, 2800),
        (4200, 2816),
        (4224, 2816),
        (4320, 2880),
        (4608, 3072),
        (5568, 3712),
    ]:
        row = probe(image, sample, w, h, True)
        row["type1_control"] = probe(image, sample, w, h, False)
        cases.append(row)
        print(w, h, row["blocks"], row["c80"], row["difference"], row["signals"], flush=True)
    OUT.mkdir(exist_ok=True)
    report = dict(
        sha256=WI,
        reference=journal.name,
        fixtures=[
            "RAM shadow MMIO, synthetic constructor values, real Guard context pattern with rebased pointers and synthetic Y/UV addresses.",
            "RTOS semaphore, allocation/free and signal calls substituted. Empty registry with one driver. NAL record, sync and stop interrupts injected.",
            "Type 1 control injects a matching typed slot, packed D08 as QEMU does and terminates at callback.",
            "Type 2 event 8 terminates at the STOP notification before RTOS cleanup.",
            "A register budget mismatch is not a measured frame loss. Codec throughput, reference DMA, stream quality, restart, filesystem and hardware not tested.",
        ],
        cases=cases,
    )
    (OUT / "avc.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
