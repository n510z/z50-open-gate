"""Unicorn WI queue and capture bookkeeping. No USB or live MMIO."""

import json
import sys
from pathlib import Path

from s198_refs import RAM, REPORTS, ROOT, WI, Context, checked
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

OUT = REPORTS / "s213-evidence"
Q = 0xC233F2E0
PENDING = 0xC18C0650
MSG = 0x41A0040


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def execute(image):
    c = Context(image)
    for addr in [Q, PENDING, 0xC1890930, 0xD038C000]:
        c.map(addr, 4096)
    c.word(0xD038C000, 0)
    c.word(PENDING, 0)
    c.word(0xC1890930, 0x1E0200)
    c.word(0xC1890940, 0x10142343)
    notifications = []
    freed = []

    def service(u, pc, size, unused):
        a = u.reg_read(UC_ARM_REG_R0)
        if pc == 0x10142342:
            notifications.append((a, u.reg_read(UC_ARM_REG_R1)))
        if pc == 0x1017235A:
            freed.append(a)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for pc in (0x10172F44, 0x10172F5A, 0x10172F3E, 0x1017235A, 0x10142342):
        c.u.hook_add(UC_HOOK_CODE, service, begin=pc, end=pc)
    # Seed WI's own 12-byte linked-node cache so all list operations are native.
    c.call(0x10171FA8, (Q,))
    pool = RAM + 0x8000
    c.word(Q + 12, 24)
    c.word(Q + 16, pool)
    for i in range(24):
        addr = pool + 12 * i
        c.call(0x100DAC24, (addr,))
        c.call(0x100DAC7E, (Q + 20, addr))

    def refs(i):
        item = RAM + i * 0x400
        return item, item + 0x100, item + 0x200

    def add(i):
        job, obj, rec = refs(i)
        c.word(job, obj)
        c.word(obj + 12, rec)
        c.word(obj + 0x6C, 4)
        c.word(rec, i + 1)
        c.call(0x10149632)
        c.call(0x10149754, (rec, 1))
        c.call(0x10149754, (rec, 2))
        require(c.call(0x101720C6, (Q, job)) != 0, "enqueue")

    def state():
        return [c.read_word(Q + 8), c.read_word(PENDING)]

    def remove(i):
        job, obj, rec = refs(i)
        before = len(notifications)
        c.call(0x1020CC66, (0, job), limit=3500)
        require(notifications[before:] == [(MSG, rec)], "unexpected notification")
        require(freed[-2:] == [obj, job] and c.read_word(obj + 0x6C) == 0, "release")

    def clear(i, bit):
        # Test the two consumer orderings explicitly. We do not run CaptureService dispatch.
        remain = c.call(0x1014903A, (refs(i)[2], bit))
        if not remain:
            c.call(0x1014900A)
        return remain

    for i in range(18):
        add(i)
    start = state()
    require(start == [18, 18], "depth")
    for i in range(18):
        require(clear(i, 1) == 2, "first mask")
    only_one = state()
    for i in range(6):
        remove(i)
    delayed = state()
    for i in range(6):
        require(clear(i, 2) == 0, "last mask")
    caught_up = state()
    for i in [12, 15, 17, 11, 6, 7, 8, 9, 10, 13, 14, 16]:
        remove(i)
        require(clear(i, 2) == 0, "remaining")
    end = state()
    require(delayed == [12, 18] and caught_up == [12, 12] and end == [0, 0], "drain")
    require(c.read_word(Q) == c.read_word(Q + 4) == 0, "list not empty")
    add(0)
    remove(0)
    require(clear(0, 2) == 1 and state() == [0, 1], "other order")
    require(clear(0, 1) == 0 and state() == [0, 0], "other order drain")
    return {
        "wi": WI,
        "order": ["depth", "pending"],
        "submitted": start,
        "bit1_cleared": only_one,
        "six_jobs_completed_before_mask2": delayed,
        "six_last_bits_cleared": caught_up,
        "end": end,
        "reuse_reverse_mask_order": True,
        "message": hex(MSG),
        "callbacks": len(notifications),
        "scope": "Synthetic arrivals and mask order. RTOS locks, notification receiver and free intercepted. No accelerator timing.",
    }


if __name__ == "__main__":
    p = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    result = execute(bytes(checked(p, WI)))
    OUT.mkdir(exist_ok=True)
    (OUT / "native.json").write_text(json.dumps(result, indent=2), "utf8")
    print(result)
