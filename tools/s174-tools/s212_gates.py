"""Replay Z50 clock controls and memory-window construction offline. No USB access."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from s198_refs import BASE, RAM, REPORTS, ROOT, WI, Context, checked
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_SP
from z50_native import STACK

sys.path.insert(0, str(ROOT / "линукс/nka"))
from h264_trace import unpack

OUT = REPORTS / "s212-evidence"
STOCK = ROOT / "линукс/out/h264-stock-trace/stock-run12"
LINUX = ROOT / "линукс/out/r109-settings-priority/clock-window-380c917e.json"
GATE = 0x04280080
MASK = 0x1C0


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def direct_calls(image):
    # T32 BL immediate and unconditional B.W candidates, little endian.
    # Conditional branches, BLX, pointer dispatch and computed addresses are outside scope.
    u = np.frombuffer(image, dtype="<u2")
    ix = np.where(((u[:-1] & 0xF800) == 0xF000) & ((u[1:] & 0x9000) == 0x9000))[0]
    hi, lo = u[ix].astype(np.int64), u[ix + 1].astype(np.int64)
    s = (hi >> 10) & 1
    targets = (
        BASE
        + ix * 2
        + 4
        + (
            -(s << 24)
            | (((~((lo >> 13) ^ s)) & 1) << 23)
            | (((~((lo >> 11) ^ s)) & 1) << 22)
            | ((hi & 1023) << 12)
            | ((lo & 2047) << 1)
        )
    )
    return {
        hex(a): [hex(int(i)) for i in ix[targets == a] * 2 + BASE]
        for a in [0x102067A8, 0x102067F0, 0x102067FC, 0x10206808, 0x1020681A]
    }


def read_trace():
    proof = json.loads((STOCK / "report.json").read_bytes())
    blob = (STOCK / "HC11.BIN").read_bytes()
    ensure(hashlib.sha256(blob).hexdigest() == proof["trace_sha256"], "HC11 hash")
    ver, done, rows = unpack(blob)
    ensure((ver, done, len(rows)) == (12, 1, 48), "HC11 schema")
    ensure(
        all(list(r[313:335]) == proof["all_stock_words"] for r in rows),
        "Stock clock window changed",
    )
    groups = Counter((r[294], r[292], r[172]) for r in rows)
    ensure(
        sum(n for (mode, _, _), n in groups.items() if mode == 1) == 46,
        "Playback states",
    )
    ensure(
        all(x & MASK == (0 if mode else MASK) for mode, x, _ in groups), "Playback mask"
    )
    # Other subsystems change bits 0..5 as well. Compare the pair with unchanged neighbours.
    (idle,) = [x for mode, x, _ in groups if mode == 0]
    expected = {0: idle, 1: idle & ~MASK}
    ensure(
        any(mode == 1 and x == expected[1] for mode, x, _ in groups),
        "No matched gate pair",
    )
    ensure(expected[0] ^ expected[1] == MASK and expected[1] & MASK == 0, "Mask")
    linux = json.loads(LINUX.read_bytes())
    active = [r for r in linux["samples"] if r["gates_before"] == r["gates_after"] == 0]
    ensure(len(active) == 2, "Linux sample count")
    ensure(
        all(r["words_80024_to_80074"] == proof["all_linux_words"][:-1] for r in active),
        "Linux trace",
    )
    return {
        "control_74": {
            "stock": hex(rows[0][333]),
            "linux": hex(active[0]["words_80024_to_80074"][-1]),
        },
        "playback": [
            {"active": m, "gate80": hex(x), "gate88": hex(y), "samples": n}
            for (m, x, y), n in sorted(groups.items())
        ],
    }, expected


def execute(image):
    trace, gates = read_trace()
    c = Context(image)
    u = c.u
    c.map(0x04280000, 4096)
    c.map(0x20016000, 4096)

    def block(pc, end, arm=False):
        u.emu_start(pc if arm else pc | 1, end, count=150)
        ensure(u.reg_read(UC_ARM_REG_PC) == end, "Unexpected partial path")

    # Execute the ARM block that sets the two mapping tables, not the DDR initialization.
    block(0x1002BDC4, 0x1002BE2C, arm=True)
    original = (c.read_word(0x20016024), c.read_word(0x2001602C))
    ensure(original == (0x80000000, 0xC0000000), "Stock mapping")
    samples = []
    for pair in [
        original,
        (0x40000000, 0xA0000000),
        (0x80100000, 0xC0200000),
        (0xC0000000, 0x80000000),
    ]:
        c.word(0x20016024, pair[0])
        c.word(0x2001602C, pair[1])
        u.reg_write(UC_ARM_REG_R4, RAM)
        block(
            0x101BC7D6, 0x101BC814
        )  # copy from the fixed table, without earlier service calls
        u.reg_write(UC_ARM_REG_SP, RAM)
        block(0x102F989C, 0x102F98AA)  # includes native 10206808
        result = c.read_word(0x04280074)
        ensure(result == (pair[0] >> 28) | ((pair[1] >> 28) << 4), "Nibble conversion")
        samples.append(
            {
                "table": [hex(v) for v in pair],
                "74": hex(result),
                "stock": pair == original,
            }
        )
    ensure(samples[0]["74"] == trace["control_74"]["stock"], "Unexpected stock 74")
    c.word(0x20016024, original[0])
    c.word(0x2001602C, original[1])

    # 104d644a / 104d64ba execute their actual calls. Replace only lock/unlock.
    def skip_lock(uc, pc, size, data):
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    for a in [0x10172F44, 0x10172F3E]:
        u.hook_add(UC_HOOK_CODE, skip_lock, begin=a, end=a)
    writes = []

    def log(uc, access, addr, size, value, data):
        ensure(addr == GATE and size == 4, "Unexpected clock access")
        writes.append(hex(value))

    u.hook_add(UC_HOOK_MEM_WRITE, log, begin=0x04280000, end=0x04280FFF)
    c.word(RAM + 4, 0)
    u.reg_write(UC_ARM_REG_SP, STACK + 0xF0000)
    u.reg_write(UC_ARM_REG_R4, RAM)
    # Initialize virtual MMIO without touching the hardware.
    c.word(GATE, gates[0])
    block(0x104D644A, 0x104D6468)
    ensure(c.read_word(GATE) == gates[1] and len(writes) == 3, "start")
    block(0x104D64BA, 0x104D64D8)
    ensure(c.read_word(GATE) == gates[0] and len(writes) == 6, "stop")
    prev = gates[0]
    for x, bit in zip(writes, (6, 7, 8, 6, 7, 8), strict=True):
        ensure(int(x, 16) ^ prev == 1 << bit, "unexpected gate transition")
        prev = int(x, 16)
    # Try other arguments in virtual memory to check whether the driver accepts a rate.
    trials = {}
    for val in (0, 1, 2, 3, 4, 5, 8, 16, 0x100):
        c.word(GATE, gates[1])
        c.call(0x1020681A, (0, 0x46, val), limit=80)
        observed = c.read_word(GATE) ^ gates[1]
        ensure(observed == (64 if val else 0), "unexpected control semantics")
        trials[str(val)] = hex(observed)
    return {
        "trace": trace,
        "window_tests": samples,
        "start_stop_writes": writes[:6],
        "gate46_xor_with_active": trials,
        "branch_candidates": direct_calls(image),
        "wi": WI,
    }


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) == 2
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    report = execute(bytes(checked(path, WI)))
    OUT.mkdir(exist_ok=True)
    (OUT / "gates.json").write_text(json.dumps(report, indent=2), "utf8")
    print(report["trace"], report["window_tests"], report["start_stop_writes"])
