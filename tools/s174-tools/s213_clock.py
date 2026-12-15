"""Offline WI register replay and measured ENCTEST2 IRQ intervals. No USB."""

import itertools
import json
import re
import statistics
import sys
from pathlib import Path

from s213_queue import OUT, RAM, ROOT, WI, Context, checked, require
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

CRG = 0x4281000
PLL = CRG + 0x28


def dumps():
    rows = []
    for f in (ROOT / "линукс/out/camera-runs").glob("*/USBCLK.TXT"):
        words = re.findall(
            rb"^042810([02])0: ([0-9a-fA-F ]+)", f.read_bytes(), re.MULTILINE
        )
        for a, b in zip(words[::2], words[1::2], strict=True):
            require(a[0] == b"0" and b[0] == b"2", "unexpected order")
            data = [int(x, 16) for x in (a[1] + b" " + b[1]).split()]
            require(len(data) == 16, "incomplete dump")
            rows.append((f.parent.name, data))
    require(len(rows) >= 6, "missing archive")
    require(len({tuple(r[1][:13]) for r in rows}) == 1, "separate different states")
    return rows


def probe(image, values):
    c = Context(image)
    c.map(CRG, 4096)

    def lock(u, pc, size, data):
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for addr in (0x10172F44, 0x10172F3E):
        c.u.hook_add(UC_HOOK_CODE, lock, begin=addr, end=addr)
    writes = []

    def watch(u, access, addr, size, value, data):
        writes.append([hex(addr), size, hex(value)])

    c.u.hook_add(UC_HOOK_MEM_WRITE, watch, begin=CRG, end=CRG + 4095)
    fields = []
    for i, v in enumerate(values[:10]):
        addr, mask = [c.read_word(a + 4 * i) for a in (0x1062B070, 0x1062B098)]
        require(addr == CRG + 4 * i, "selector address")
        c.word(addr, v)
        require(c.call(0x101D91E4, (0, i)) == v | mask, "selector read")
        fields.append([hex(addr), hex(mask), mask.bit_count(), hex(v)])
    require(sum(row[2] for row in fields) == 38 and not writes, "field map")
    cases = []
    stock = values[10]
    for bit in (1, 0):
        v = (stock & ~0x100) | (bit << 8)
        c.word(PLL, v)
        # Single changed bit in a fake register. Deliberately no rate mapping.
        c.write(RAM, bytes([(v >> 12) & 3, ((v >> 24) & 127) ^ 1, (v >> 14) & 3]))
        writes.clear()
        rc = c.call(0x101D9348, (0, RAM))
        expect = [v, v, v ^ 0x1000000] if bit else []
        require(
            writes == [[hex(PLL), 4, hex(x)] for x in expect],
            "unexpected CRG bus transaction",
        )
        require((rc, c.read_word(PLL)) == ((0, expect[-1]) if bit else (3, v)), "guard")
        cases.append({"before": hex(v), "code": rc, "writes": list(writes)})
    return {
        "fields": fields,
        "guard": cases,
        "scope": "RAM-backed CRG. No frequency model. RTOS locks intercepted.",
    }


def qos(image):
    """Synthetic ready flag and lookup cache, no physical bus timing."""
    c = Context(image)
    c.map(0x20010000, 0x10000)
    writes = {}

    def collect(u, access, addr, size, value, data):
        require(size == 4, "QoS access width")
        writes[addr] = value

    c.u.hook_add(UC_HOOK_MEM_WRITE, collect, begin=0x20010000, end=0x2001FFFF)
    profiles = {}
    for i in [0, 6, 7]:
        c.map(0x24074000, 0x800)
        c.map(0xC2973C64, 0x84C)
        c.word(0x20010038, 1)
        c.word(0xC2973C64, 1)
        writes.clear()
        c.call(0x1005A02C, (i,), limit=10000)
        tail = {
            hex(k): hex(writes[k])
            for k in (0x20012648, 0x20012490, 0x200124A0, 0x20012790, 0x20012798)
        }
        profiles[str(i)] = {"registers": len(writes), "selected": tail}
    return profiles


def timings():
    result = {}
    for f in (ROOT / "mv10/apps/enctest2/reports").glob("*.json"):
        o = json.loads(f.read_bytes())
        if o["size"]["w"] != 3840:
            continue
        v = [
            (b[0] - a[0]) / 48000
            for a, b in itertools.pairwise(o["b"])
            if a[1] in (65536, 131072) and b[1] == 4096
        ]
        r = {
            "n": len(v),
            "size": [3840, o["size"]["h"]],
            "p_dc": int(o["params_words"][55], 16) & 255,
        }
        if v:
            r.update(
                median_ms=round(statistics.median(v), 5),
                max_ms=round(max(v), 5),
                above_25_ms=sum(x > 25 for x in v),
            )
        result[f.name] = r
    return result


if __name__ == "__main__":
    p = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    rows = dumps()
    image = bytes(checked(p, WI))
    res = {
        "wi": WI,
        "sources": [r[0] for r in rows],
        "crg": probe(image, rows[0][1]),
        "qos": qos(image),
        "irq": timings(),
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "clock.json").write_text(json.dumps(res, indent=2), "utf8")
    print(res["crg"]["guard"])
