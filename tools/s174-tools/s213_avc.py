"""WI producer, consumer and GOP accounting with synthetic AVC notifications."""

import json
import sys
from pathlib import Path

from s213_queue import OUT, RAM, ROOT, WI, Context, checked, require
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

WRITE = 0xC1D77508
READ = WRITE + 4
PARTIAL = 0xC1D82CD0
COUNT = 0xC180A80C
N = 180
INPUT = 0xC1D774BC
ATTEMPTS = COUNT - 4


def input_probe(image):
    c = Context(image)
    c.map(0xC1D77000, 4096)
    c.map(0xC180A000, 4096)

    def lock(u, pc, size, data):
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for pc in (0x10172DCE, 0x10172DB0):
        c.u.hook_add(UC_HOOK_CODE, lock, begin=pc, end=pc)
    for a in [INPUT, INPUT + 4, ATTEMPTS]:
        c.word(a, 0)

    def push(i):
        c.word(RAM, i)
        return c.call(0x10292DFE, (RAM,))

    def pop():
        ok = c.call(0x10293A48, (RAM + 32,))
        return c.read_word(RAM + 32) if ok else None

    require(pop() is None, "not empty")
    for i in range(1, 30):
        require(push(i) == 1, "early full")
    require(
        push(30) == 0 and c.read_word(INPUT) == 29 and c.read_word(ATTEMPTS) == 30,
        "overflow",
    )
    require(pop() == 1 and push(31) == 1 and c.read_word(INPUT) == 0, "wrap")
    values = [pop() for _ in range(29)]
    require(values == [*range(2, 30), 31] and pop() is None, "FIFO")
    return {
        "capacity": 29,
        "rejected": [30],
        "consumed": [1, *values],
        "attempt_count": c.read_word(ATTEMPTS),
    }


def run(image, gop):
    c = Context(image)
    c.map(0xC1D77000, 0xD000)
    c.map(0xC180A000, 0x1000)
    c.word(0xC1D7721C, gop)
    c.word(0xC180A7CC, 0x104ED59F)
    c.word(WRITE, 178)
    c.word(READ, 178)
    c.word(COUNT, 0)
    c.word(PARTIAL, 0)
    c.word(RAM, 4)
    c.word(RAM + 4, RAM + 0x100)
    signals = []
    events = []

    def intercept(u, pc, size, data):
        if pc == 0x10172E60:
            signals.append(u.reg_read(UC_ARM_REG_R1))
        if pc == 0x104ED59E:
            events.append(u.reg_read(UC_ARM_REG_R0))
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for pc in (
        0x10172E60,
        0x10172DCE,
        0x10172DB0,
        0x102AB5C4,
        0x104ED59E,
        0x10292F98,
        0x10292E8E,
    ):
        c.u.hook_add(UC_HOOK_CODE, intercept, begin=pc, end=pc)
    rows = []
    for i in range(1, gop + 3):
        c.word(RAM + 0x100, i)
        c.call(0x10293552, (0, RAM))
        w = c.read_word(WRITE)
        require(
            w == (178 + i) % N
            and c.read_word(WRITE + 8 + w * 196) == i
            and signals[-1] == 64,
            "producer",
        )
        if i in (1, 3, gop - 1, gop, gop + 2):
            c.call(0x102932C2)
            require(
                c.read_word(READ) == w
                and c.read_word(PARTIAL) == i % gop
                and c.read_word(COUNT) == i,
                "consumer",
            )
            require(
                events.count(0x420C0002) == i and events.count(0x420C0003) == i // gop,
                "group",
            )
            rows.append([w, c.read_word(READ), i, i % gop, i // gop])
    # Synthetic backlog just above WI's own processing threshold.
    c.word(READ, 0)
    c.word(WRITE, 91)
    c.call(0x102932C2)
    require(signals[-1] == 512 and c.read_word(READ) == 0, "backpressure")
    c.word(WRITE, 179)
    c.call(0x10293552, (0, RAM))
    require(signals[-1] == 512 and c.read_word(WRITE) == 179, "ring full")
    return {
        "gop": gop,
        "columns": ["write", "read", "processed", "partial", "groups"],
        "cases": rows,
        "over_90_signal": hex(signals[-2]),
        "full_signal": hex(signals[-1]),
    }


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) == 2
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    image = bytes(checked(path, WI))
    result = {
        "wi": WI,
        "input": input_probe(image),
        "trials": [run(image, g) for g in (12, 15, 20)],
        "scope": "Injected type-4 notifications. No IRQ timing. RTOS, descriptor release, GOP formatting and message dispatch intercepted.",
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "avc.json").write_text(json.dumps(result, indent=2), "utf8")
    print(result)
