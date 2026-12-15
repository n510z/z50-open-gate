"""WI AVC tail formatter with mock NAL descriptors, independently of QEMU."""

import json
import struct
import sys
from pathlib import Path

from s213_avc import PARTIAL
from s213_guest import keep_partial
from s213_queue import OUT, RAM, ROOT, WI, Context, checked, require
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1


def trial(image, keep):
    data = bytearray(image)
    if keep:
        keep_partial(data)
    c = Context(bytes(data))
    c.map(0xC1D77000, 0xD000)
    c.map(0xC180A000, 4096)
    c.word(0xC180A7CC, 0x104ED59F)
    c.word(0xC1D77230, 160000000)
    events = []

    def dispatch(u, pc, size, data):
        a = u.reg_read(UC_ARM_REG_R1)
        events.append(
            (
                u.reg_read(UC_ARM_REG_R0),
                c.read_word(a),
                c.read_word(a + 4),
                c.read_word(a + 0x3C8),
            )
        )
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    c.u.hook_add(UC_HOOK_CODE, dispatch, begin=0x104ED59E, end=0x104ED59E)
    results = []
    for n in range(20):
        events.clear()
        c.write(
            0xC1D774D8,
            struct.pack("<5I", RAM, 0x10000, RAM + 0x10000, 0x10000, 0x10000),
        )
        c.word(PARTIAL, n)
        for i in range(n):
            # AUD with SPS, PPS, IDR for the first access unit, AUD + slice thereafter.
            addr = RAM + i * 1024
            entry = (
                [4, 9, 6, addr, 7, 20, addr + 6, 8, 6, addr + 26, 5, 68, addr + 32]
                if i == 0
                else [2, 9, 6, addr, 1, 94, addr + 6]
            )
            c.write(
                0xC1D7FEE0 + 196 * i,
                struct.pack("<49I", *entry, *([0] * (49 - len(entry)))),
            )
        c.call(0x102939F0)
        expected = n if keep else n // 3 * 3
        want = [(0x420C0003, 1, 0x114 + 100 * expected, expected)] if expected else []
        require(events == want, f"tail {n} {events} {want}")
        results.append(expected)
    return results


if __name__ == "__main__":
    p = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    image = bytes(checked(p, WI))
    r = {
        "wi": WI,
        "partial": list(range(20)),
        "stock": trial(image, False),
        "qemu_change": trial(image, True),
        "scope": "Native WI formatter and length accounting. Synthetic NAL addresses and lengths. Receiver intercepted.",
    }
    (OUT / "tail.json").write_text(json.dumps(r, indent=2), "utf8")
    print(r)
