"""Cross-check firewere Ghidra candidates against WI and playback. No hardware I/O."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from s198_refs import RAM
from s212_gates import OUT, ROOT, STOCK, WI, Context, checked, ensure, read_trace
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

TOP = 0x04280000


def mailbox(image):
    """Run the real WI owner functions. Supply status explicitly, skip RTOS calls."""
    ctx = Context(image)
    port = TOP + 0x7000
    ctx.map(port, 4096)
    ctx.write(RAM, bytes(64))

    def stub(u, pc, size, data):
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    for addr in (0x10172F44, 0x10172F3E, 0x10173186, 0x1017318E):
        ctx.u.hook_add(UC_HOOK_CODE, stub, begin=addr, end=addr)
    start, stop = 0x10117B5A, 0x10117BA2
    records = []
    # 0x10001 occurs in the firmware. Second owner bit is synthetic.
    for fn, bit, status, owners, command in [
        (start, 1, 0, 1, 0x1110),
        (start, 2, 2, 3, None),
        (stop, 1, 2, 2, None),
        (stop, 2, 2, 0, 0x1010),
        (start, 2, 0, 2, 0x1110),
        (stop, 2, 2, 0, 0x1010),
    ]:
        ctx.word(port + 12, status)
        ctx.word(port + 16, 0)
        ctx.call(fn, (RAM, 0x10000 | bit), limit=280)
        mask = ctx.u.mem_read(RAM + 5, 1)[0]
        trigger = ctx.read_word(port + 16)
        actual = ctx.read_word(port) if trigger else None
        ensure(
            mask == owners
            and actual == command
            and trigger == (0xA1 if command else 0),
            "Mailbox",
        )
        records.append(
            {
                "fn": hex(fn),
                "owner_bit": bit,
                "status": status,
                "owners": mask,
                "command": hex(actual) if trigger else None,
            }
        )
    return records


def probe(image):
    base = ROOT / "firewere"
    with (base / "firmware/INDEX.csv").open(encoding="utf8") as f:
        idx = {int(r["addr"], 16): r for r in csv.DictReader(f)}
    graph = json.loads((base / "build/callgraph.json").read_bytes())["nodes"]
    found = {}
    for addr in [
        0x10053884,
        0x100539BC,
        0x102067FC,
        0x10206808,
        0x1020681A,
        0x104D63FC,
        0x104D647A,
        0x10291900,
        0x101D9250,
        0x101D9288,
        0x10117B5A,
        0x10117BA2,
        0x10117BEA,
        0x10117BFC,
        0x10117B02,
    ]:
        row = idx[addr]
        src = base / row["file"]
        ensure(src.exists() and row["status"] == "OK", row["file"])
        node = graph[hex(addr)]
        found[hex(addr)] = {
            "file": src.relative_to(ROOT).as_posix(),
            "callers": node["callers"],
            "calls": node["callees"],
        }
    read_trace()
    stock = json.loads((STOCK / "report.json").read_bytes())["all_stock_words"]
    expected = {TOP + 0x24 + 4 * i: v for i, v in enumerate(stock[:-1])}
    results = []
    for fill in [0, 0xFFFFFFFF, None]:
        ctx = Context(image)
        ctx.map(TOP, 0x3000)
        ctx.map(0xC18FCF80, 240)
        ctx.write(0xC18FCF80, bytes(240))
        for a, v in expected.items():
            ctx.word(a, v if fill is None else fill)
        hits = Counter()

        def hook(u, kind, addr, size, value, extra):
            ensure(size == 4, "Access width")
            extra[addr] += 1

        ctx.u.hook_add(UC_HOOK_MEM_WRITE, hook, hits, begin=TOP, end=TOP + 0x2FFF)
        ctx.call(0x100539BC, (), limit=800)
        ctrl = {a for a in hits if a < TOP + 0x2000}
        ports = {TOP + 0x2000 + 0x100 * k + 4 * j for k in range(5) for j in range(12)}
        ensure(
            ctrl == set(range(TOP + 0x30, TOP + 0x48, 4)) and set(hits) - ctrl == ports,
            "Writer set",
        )
        state = {hex(a): hex(ctx.read_word(a)) for a in sorted(ctrl)}
        if fill in (0, None):
            ensure(
                all(ctx.read_word(a) == expected[a] for a in ctrl),
                "Playback discrepancy",
            )
        results.append(
            {
                "initial": "playback" if fill is None else hex(fill),
                "registers": state,
                "gpio_words": len(ports),
            }
        )
    return {
        "ghidra_entries": len(idx),
        "paths": found,
        "boot_100539bc": results,
        "gpio_table": "zero filled in simulation",
        "mailbox_simulated_status": mailbox(image),
    }


if __name__ == "__main__":
    p = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
    result = probe(bytes(checked(p, WI)))
    OUT.mkdir(exist_ok=True)
    (OUT / "init.json").write_text(json.dumps(result, indent=2), "utf8")
    print(result["boot_100539bc"])
