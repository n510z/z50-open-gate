"""Exercise WI capture flags, per-job snapshots and pipe selection offline."""

import json
import sys
from pathlib import Path

from s213_queue import OUT, RAM, ROOT, WI, Context, checked, require
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0

FLAGS = (0xC20B04E8, 0xC20B04E9, 0xC20B0625)
FIELDS = (0x2501, 0x2502, 0x24F9)
STAGES = {"genda": 0x100B0820, "dsp": 0x100B0C36, "sflt": 0x100B0AA2}
TARGETS = (0x101731CA, 0x100BB9C6)
JOB = RAM + 0x100
CTX = RAM + 0x1000


def probe(image):
    c = Context(image)
    for addr in (0xC18899C8, 0xC20B0248, 0xC2334620, 0xC18908CC):
        c.map(addr, 4096)
    c.word(0xC18899C8, 1)
    c.write(0xC20B0248, bytes(1024))
    c.word(RAM + 12, JOB)
    c.word(JOB + 0x138, CTX)
    c.word(JOB + 0x264, 1)
    reached = []

    def monitor(u, pc, size, data):
        reached.append(pc)
        # Exit at first RTOS wait/DSP submission, before locks or hardware.
        u.emu_stop()

    for pc in TARGETS:
        c.u.hook_add(UC_HOOK_CODE, monitor, begin=pc, end=pc)

    def flags(v):
        for a, b in zip(FLAGS, v, strict=True):
            c.write(a, bytes([b]))

    def take_snapshot(v):
        flags(v)
        require(c.call(0x1017171C, (CTX + 0x24F4,)) == 1, "snapshot")
        require(
            [c.u.mem_read(CTX + d, 1)[0] for d in FIELDS] == list(v), "copied flags"
        )

    def path(mode):
        c.write(JOB + 13, bytes([mode]))
        result = {}
        for stage, entry in STAGES.items():
            reached.clear()
            u = c.u
            from unicorn.arm_const import UC_ARM_REG_SP
            from z50_native import STACK, STOP

            u.reg_write(UC_ARM_REG_SP, STACK + 0xF0000)
            u.reg_write(UC_ARM_REG_LR, STOP | 1)
            u.reg_write(UC_ARM_REG_R0, RAM)
            u.emu_start(entry | 1, STOP, timeout=200000, count=500)
            require(
                u.reg_read(UC_ARM_REG_PC) == (reached[0] if reached else STOP),
                "stage exit",
            )
            result[stage] = bool(reached)
        result["pipe"] = c.call(
            0x100AC3AA, (mode, int(c.u.mem_read(CTX + 0x24F9, 1)[0] == 1))
        )
        return result

    cases = {}
    for mode in [0x10, 0x11, 0x12, 0x13, 0x16, 0x17, 0x19]:
        runs = {}
        for v in [(0, 0, 0), (2, 0, 0), (0, 2, 0), (2, 2, 0), (0, 0, 1), (2, 2, 1), (1, 1, 2)]:
            take_snapshot(v)
            flags((0, 0, 0) if any(v) else (2, 2, 1))
            r = path(mode)
            require(
                r
                == {
                    "genda": mode != 25 and v[0] != 2,
                    "dsp": mode != 25 and v[1] != 2,
                    "sflt": v[2] != 1,
                    "pipe": 5 if mode == 25 or v[2] == 1 else (10 if mode == 18 else 9),
                },
                f"{mode} {v} {r}",
            )
            runs["".join(map(str, v))] = r
        cases[hex(mode)] = runs
    return {
        "wi": WI,
        "fields": [hex(a) for a in FLAGS],
        "matrix": cases,
        "scope": "Synthetic job types. True = reaches first event wait or DSP call. Global flags changed after snapshot. No ISP or IRQ timing.",
    }


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    res = probe(bytes(checked(path, WI)))
    OUT.mkdir(exist_ok=True)
    (OUT / "flags.json").write_text(json.dumps(res, indent=2), "utf8")
    print(res["matrix"]["0x12"])
