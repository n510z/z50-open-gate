"""Observe a disposable WI guest, then replay its pool teardown in an isolated CPU."""

import json
import struct
from pathlib import Path

PIDS = (0x1B, 0x2D, 0x2E)
COMMON_ID = 0x22
RUNTIME = 0xC1F1DBE4
FLAGS = 0xC18DB868
BASES = 0xC261EDBC
PARENT = 0xC1F20934 + COMMON_ID * 56


def capture(remote, event, info):
    """GDB reads only when LV is idle again. Never release a pool in a live guest."""
    if (
        "disarmed" not in info
        or event.get("name") != "sample"
        or event.get("mode") != 25
        or event.get("prep") != 0
        or event.get("ready") != 3
        or event.get("rec_state") != 0
    ):
        return

    frames = info.setdefault("release_samples", [])
    frames.append(sample_pools(remote, event["t"]))
    del frames[:-2]


def sample_pools(remote, time):
    def words(addr, n):
        return list(struct.unpack(f"<{n}I", remote.memory(addr, n * 4)))

    data = {
        "t": time,
        "layout": words(0xC261EF00, 1)[0] & 255,
        "pools": {},
        "parent": words(PARENT, 14),
        "tag": words(0xC261EF5C, 1)[0],
    }
    for pid in (*PIDS, COMMON_ID):
        data["pools"][str(pid)] = {
            "runtime": words(RUNTIME + 104 * pid, 26),
            "flags": words(FLAGS + 16 * pid, 4),
            "base": words(BASES + 4 * pid, 1)[0],
        }
        pool = data["pools"][str(pid)]
        runtime = pool["runtime"]
        if runtime[25]:
            pool["parent_record"] = words(0xC1F20934 + pid * 56, 14)
        if runtime[11] == 1 and runtime[9] == runtime[10] and 0xC0000000 <= runtime[9] < 0xDFFFFF90:
            pool["single_entry"] = words(runtime[9], 26)
        handle = pool["runtime"][0]
        if not handle >> 29:
            pool["fixed_free"] = words(0xC1D89768 + (handle & 63) * 92 + 32, 1)[0]
        else:
            address = 0xC1D8A96C + (handle & 63) * 32128
            pool["dynamic_header"] = words(address, 6)
            size = pool["dynamic_header"][3]
            if size:
                idx = (pool["runtime"][3] + size - 1) // size
                maxidx = pool["dynamic_header"][5]
                if 0 < idx <= maxidx <= 1000 and maxidx - idx < 40:
                    pool["queues"] = [words(address + 0x3C + 32 * i, 3) for i in range(idx, maxidx + 1)]
    ptr = data["parent"][1]
    if 0x80000000 <= ptr <= 0xDFFFFFF8 - 24 and ptr % 4 == 0:
        data["child"] = words(ptr, 6)
    return data


def queue_photo(env, *, completed=1):
    """Emulate only the selector. Both MCU reports retain manual exposure and idle keys."""
    from z50_input import MODE_DIAL, idle_key_body

    frames = env["Z50_EXMCU_BOOT_FRAMES"].split(";")
    last = next(
        bytes.fromhex(f.split(":")[3]) for f in reversed(frames) if f.split(":")[1:3] == ["2", "2"]
    )
    require(last == idle_key_body(selector="movie", key_word8=MODE_DIAL["M"]), "Unexpected idle keys")
    pair = idle_key_body(selector="photo", key_word8=MODE_DIAL["M"]) * 2
    with open(env["Z50_EXMCU_KEY_FILE"], "ab") as out:
        require(completed in (1,2) and out.tell() == 2 * completed * len(pair), "Unexpected key history")
        out.write(pair)


def missing_exit_sample(info):
    """An autonomous recorder stop can skip disarm and both idle observations."""
    if "disarmed" not in info:
        return "no_disarm"
    if len(info.get("release_samples", [])) != 2:
        return "missing_pool_samples"
    return None


def restore_constructor(remote, info):
    """Revert only inputs to future constructors. WI owns every live object."""
    from s190_uhd import write_ram
    from s193_pool import OLD, TABLES, layout_for
    from s195_switch import BASE_LITERAL, LITERAL, SHADOW, SITES, TABLE
    from s204_shadow import IMPLIT, RECORDS, verified_stages

    def word(addr):
        return struct.unpack("<I", remote.memory(addr, 4))[0]

    require(verified_stages(info), "Unknown shadow state")
    gate = release_gate(info, [s["t"] for s in info.get("release_samples", [])])
    require(
        not any(s["child_busy"] for s in gate["samples"])
        and not set(gate["blocked"]).difference({"0x2e"}),
        "Recording clients remain",
    )
    updates = [
        (BASE_LITERAL, SHADOW, BASES),
        (LITERAL, layout_for(704)[2], OLD[2]),
        (IMPLIT, TABLE + RECORDS[27][1], RECORDS[27][0]),
    ]
    updates.extend((a, TABLE, TABLES[3]) for a in SITES)
    require(all(word(a) == before for a, before, _ in updates), "Unexpected constructor inputs")
    for a, _, after in updates:
        write_ram(remote, a, struct.pack("<I", after))
    require(all(word(a) == after for a, _, after in updates), "Constructor readback mismatch")
    info["restored_inputs"] = {hex(a): hex(after) for a, _, after in updates}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def release_gate(info, times):
    """Preflight ALL pools before even deleting the child. Do not infer idle from REC=0."""
    samples = info.get("release_samples", [])
    require(
        len(samples) == 2 and [s["t"] for s in samples] == times and times[0] < times[1],
        "Missing final pool samples",
    )
    snap = info["after_stop"]
    rows = []
    for sample in samples:
        parent = sample["parent"]
        require(
            parent[0] == RUNTIME + 104 * COMMON_ID
            and parent[1]
            and parent[11] == 1
            and sample["tag"] == snap["tag"]
            and sample["child"][:5] == list(snap["region"][:5]),
            "Changed child",
        )
        counts = {}
        for pid in (*PIDS, COMMON_ID):
            pool = sample["pools"][str(pid)]
            row = pool["runtime"]
            expected = snap["runtime"] if pid == COMMON_ID else snap["pools"][str(pid)]
            require(row[:8] == list(expected) and row[1] == pool["base"] and row[5] > 0, "Changed pool")
            if row[0] >> 29:
                # For 2D only accept one coalesced extent spanning the entire pool.
                queues = pool.get("queues", [])
                full = (
                    pool.get("dynamic_header") == row[:6]
                    and len(queues) == row[5]
                    and row[2] == row[3] * row[5]
                    and all(q == [0, 0, 0] for q in queues[:-1])
                    and queues[-1][0] != 0
                    and queues[-1][0] == queues[-1][1]
                    and queues[-1][2] == 1
                )
                free = row[5] if full else None
            else:
                free = pool.get("fixed_free")
            counts[hex(pid)] = {
                "free": free,
                "total": row[5],
                "active_list": row[11],
                "wi_busy": row[25],
                "ready": free == row[5] and row[11] == 0 and not any(pool["flags"][2:]),
            }
        rows.append({"t": sample["t"], "child_busy": sample["child"][5], "pools": counts})
    blocked = sorted({k for row in rows for k, p in row["pools"].items() if not p["ready"]})
    busy = sorted({k for row in rows for k, p in row["pools"].items() if p["wi_busy"]})
    return {
        "samples": rows,
        "blocked": blocked,
        "wi_busy": busy,
        "can_release": not blocked and not busy and not any(r["child_busy"] for r in rows),
    }


def stopped(trace, movie, log):
    n = movie["encoder_timing"]["frame_irqs"]
    # A subsequent selector failure must remain visible in the exit report.
    # It does not invalidate measurements made before sending that selector.
    rec_ok = movie["cycle"]["passed"] or (
        movie["cycle"]["failures"] == ["photo_memory_not_restored"] and "photo_exit" in movie
    )
    require(rec_ok and movie["encoder_stops"] == [n] and n > 0, "Incomplete REC cycle")
    tail = log.split("Z50_H264_STOP ")
    require(
        len(tail) == 2
        and tail[1].startswith(f"frames={n} ")
        and "Z50_IIP_VIDEO_DMA " not in tail[1]
        and "Z50_H264_ENCODE " not in tail[1],
        "DMA after encoder STOP",
    )
    events = trace["events"]
    preview = [e for e in events if "secondary_2e" in e]
    require(preview and preview[-1]["secondary_2e"]["prm"][0] == 0, "Preview split")
    idle = [e for e in events if e["name"] == "sample" and e["t"] > preview[-1]["t"]][-2:]
    require(
        len(idle) == 2
        and idle[-1]["t"] == trace["record_return_s"]
        and movie["cycle"]["idle_frame_advance"] > 0,
        "LV return",
    )
    for e in idle:
        require(
            e["mode"] == 25
            and e["ready"] == 3
            and not any(e["rec_workers"])
            and not any(
                e[k]
                for k in (
                    "prep",
                    "lock",
                    "rec_state",
                    "prm_magic",
                    "queue",
                    "error_mask",
                    "retained_count",
                    "fe_pending",
                    "movie_buffer",
                )
            ),
            "Recording client active",
        )
    return [e["t"] for e in idle]


def native_replay(image, snap, *, busy_child=False, busy_pool=None):
    from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB, Uc
    from unicorn.arm_const import (
        UC_ARM_REG_LR,
        UC_ARM_REG_PC,
        UC_ARM_REG_R0,
        UC_ARM_REG_R1,
        UC_ARM_REG_R4,
        UC_ARM_REG_R5,
        UC_ARM_REG_R6,
        UC_ARM_REG_R9,
        UC_ARM_REG_SP,
    )

    from s190_uhd import BASE
    from s193_pool import OLD, TABLES
    from s195_switch import BASE_LITERAL, LITERAL

    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for addr in [
        0x10121000,
        0x100E4000,
        0x100E5000,
        0x10125000,
        0x10190000,
        0x10172000,
        0x11369000,
        0x1136A000,
        0xC18DB000,
        0xC261E000,
        0xC1F1E000,
        0xC1F1F000,
        0xC1F20000,
        0xC1F21000,
        0xC3000000,
    ]:
        u.mem_map(addr, 4096)
        if addr < 0x20000000:
            u.mem_write(addr, bytes(image[addr - BASE : addr - BASE + 4096]))

    def put(addr, *values):
        u.mem_write(addr, struct.pack(f"<{len(values)}I", *values))

    def get(addr, count=1):
        return list(struct.unpack(f"<{count}I", u.mem_read(addr, 4 * count)))

    def invoke(start, stop=0xC3000FFC):
        u.reg_write(UC_ARM_REG_LR, stop | 1)
        u.emu_start(start | 1, stop, count=5000)
        require(u.reg_read(UC_ARM_REG_PC) == stop, "Native execution incomplete")
        return u.reg_read(UC_ARM_REG_R0)

    stack = 0xC3000F00
    child = 0xC3000100
    parent = RUNTIME + 104 * COMMON_ID
    put(parent, *snap["runtime"])
    put(PARENT, parent, child)
    put(PARENT + 44, 1, OLD[4], OLD[1])
    put(child, *snap["region"][:5], int(busy_child))
    put(BASES + 4 * COMMON_ID, OLD[4])
    put(0xC261EF5C, snap["tag"])
    u.reg_write(UC_ARM_REG_SP, stack)
    calls = []

    def services(cpu, addr, size, data):
        r0 = cpu.reg_read(UC_ARM_REG_R0)
        if addr == 0x1017235A:
            require(r0 == child, "Invalid free")
            calls.append(["child_free", r0])
            ret = 0
        elif addr == 0x10172348:
            require(r0 == 24, "Unexpected child allocation")
            calls.append(["child_alloc", r0])
            ret = child
        elif addr == 0x101907CA:
            # The device allocator has multiple implementations. Supply its
            # result only; WI itself tests the busy flag and block count.
            pid = cpu.reg_read(UC_ARM_REG_R5)
            row = get(RUNTIME + 104 * pid, 8)
            require(r0 == row[0], "Invalid allocation handle")
            ret = row[5] - int(pid == busy_pool)
        elif addr == 0x100E4D3A:
            calls.append(["pool_drop", r0])
            ret = 1
        elif addr == 0x100E4C88:
            pid = cpu.reg_read(UC_ARM_REG_R1)
            calls.append(["pool_install", pid, r0])
            ret = 1
        elif addr == 0x1012180C:
            raise ValueError("Busy pool prevents layout switch")
        else:
            return
        cpu.reg_write(UC_ARM_REG_R0, ret)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    u.hook_add(UC_HOOK_CODE, services)
    u.reg_write(UC_ARM_REG_R0, snap["tag"])
    released = invoke(0x1019091E)
    if not released:
        require(
            not calls and get(PARENT + 4) == [child] and get(PARENT + 44) == [1], "Busy child changed"
        )
        raise ValueError("Child still in use")
    require(get(PARENT + 4) == [0] and get(PARENT + 44, 3) == [0, OLD[4], OLD[1]], "Child not released")
    # Only these three pools participate in this isolated layout replay.
    for table in TABLES[2:]:
        for pid in range(81):
            if pid not in PIDS:
                put(table + 4 * pid, 0)
    for pid in PIDS:
        row = snap["pools"][str(pid)]
        put(RUNTIME + 104 * pid, *row)
        put(FLAGS + 16 * pid, 1, 0, 0, 0)
        put(BASES + 4 * pid, row[1])
    history = []
    for layout in (2, 3):
        table = TABLES[layout]
        put(0xC3000500, layout)
        for reg, value in (
            (UC_ARM_REG_R4, FLAGS),
            (UC_ARM_REG_R5, 0),
            (UC_ARM_REG_R6, 0xC3000500),
            (UC_ARM_REG_R9, 0xC18DB65C),
        ):
            u.reg_write(reg, value)
        cursor = len(calls)
        invoke(0x10121E0C, 0x10121EA8)
        ptrs = [get(table + pid * 4)[0] for pid in PIDS]
        require(
            calls[cursor:]
            == [["pool_drop", pid] for pid in PIDS]
            + [["pool_install", pid, p] for pid, p in zip(PIDS, ptrs)],
            "Busy pool or switch order",
        )
        bases = {}
        for pid, ptr in zip(PIDS, ptrs):
            _, total, slot, _, base, _ = get(ptr, 6)
            require(
                get(BASES + 4 * pid) == [base] and not any(get(FLAGS + 16 * pid + 8, 2)), "Pool state"
            )
            bases[str(pid)] = hex(base)
            put(RUNTIME + 104 * pid + 4, base, total, slot, 7, total // slot, 0, 104)
        history.append({"layout": layout, "bases": bases})
    require(get(BASE_LITERAL) == [BASES] and get(LITERAL) == [OLD[2]], "Stock constructor inputs")
    u.reg_write(UC_ARM_REG_R4, 4)
    invoke(0x10125BD6, 0x10125BF4)
    require(get(stack, 4) == [OLD[4], OLD[1], OLD[2], 4], "Invalid stock constructor")
    require(invoke(0x1019083E) == 1 and get(PARENT + 4) == [child], "Recreate child")
    require(get(child, 6) == [snap["tag"], OLD[4], OLD[1], OLD[2], 4, 0], "Stock child differs")
    return {"calls": calls, "layouts": history, "stock_child": get(child, 6)}


def verify_busy(image, sample, pid):
    """Use the complete runtime row. No simulated allocator return on this path."""
    from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
    from unicorn.arm_const import (
        UC_ARM_REG_LR,
        UC_ARM_REG_PC,
        UC_ARM_REG_R0,
        UC_ARM_REG_SP,
    )

    from s190_uhd import BASE

    row = sample["pools"][str(pid)]["runtime"]
    require(len(row) == 26 and row[25] != 0, "Expected WI busy field")
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    addr = 0x100E4000
    cpu.mem_map(addr, 8192)
    cpu.mem_write(addr, bytes(image[addr - BASE : addr - BASE + 8192]))
    cpu.mem_map(RUNTIME & ~4095, 0x4000)
    cpu.mem_write(RUNTIME + 104 * pid, struct.pack("<26I", *row))
    cpu.mem_map(0x30000000, 4096)
    result = []
    for entry in (0x100E4DB2, 0x100E4EE2):
        cpu.reg_write(UC_ARM_REG_SP, 0x30000F00)
        cpu.reg_write(UC_ARM_REG_R0, pid)
        cpu.reg_write(UC_ARM_REG_LR, 0x30000001)
        cpu.emu_start(entry | 1, 0x30000000, count=100)
        require(cpu.reg_read(UC_ARM_REG_PC) == 0x30000000, "WI probe incomplete")
        result.append(cpu.reg_read(UC_ARM_REG_R0))
    require(result == [1, 0], "Unexpected WI availability")
    return {
        "pool": hex(pid),
        "runtime_plus_0x64": row[25],
        "busy_100e4db2": result[0],
        "can_drop_100e4ee2": result[1],
    }


def photo_exit(trace):
    """Look for the new photo layout after WI has switched away from movie LV."""
    from s193_pool import OLD, TABLES
    from s201_capacity import stock

    states = trace.get("photo_exit", [])
    # The physical selector enters layout 0 in QEMU. Earlier USB tests
    # selected layout 2. Derive both from the stock image, including the
    # NULL entries in layout 0. Runtime rows survive unregistering a pool.
    layouts = {}
    for layout in (0, 2):
        expected = {str(COMMON_ID): [OLD[4], OLD[1], OLD[2]]}
        for pid in PIDS:
            address = stock(TABLES[layout] + 4 * pid, 1)[0]
            if address:
                _, size, slot, _, base, _ = stock(address, 6)
                expected[str(pid)] = [base, size, slot]
            else:
                expected[str(pid)] = None
        layouts[layout] = expected
    summary = []
    for state in states:
        inactive = [
            hex(int(k))
            for k, p in state["pools"].items()
            if not p["base"] and len(p["runtime"]) == 26 and not p["runtime"][25]
        ]
        wrong = []
        for k, v in layouts.get(state["layout"], layouts[2]).items():
            pool = state["pools"][k]
            pid = hex(int(k))
            if v is None:
                if pid not in inactive:
                    wrong.append(pid)
            elif pool["runtime"][1:4] != v or pool["base"] != v[0] or len(pool["runtime"]) != 26:
                wrong.append(pid)
        child = state.get("child", [])
        child_ok = (
            state["tag"] == 0x1220000
            and child[:5] == [state["tag"], OLD[4], OLD[1], OLD[2], 4]
            and state["parent"][11] == 1
        )
        summary.append(
            {
                "time": state["t"],
                "at": state["name"],
                "layout": state["layout"],
                "different_from_photo": wrong,
                "stock_child": child_ok,
                "unregistered": inactive,
                "preview_free": None if "0x2e" in inactive else state["pools"]["46"].get("fixed_free"),
                "ready": state["ready"],
                "lock": state["lock"],
                "error_mask": state["error_mask"],
                "photo_memory": state["layout"] in layouts
                and not wrong
                and child_ok
                and not state["error_mask"],
            }
        )
    samples = [s for s in summary if s["at"] == "sample"]
    confirmed = (
        len(samples) >= 2
        and samples[-1]["time"] > samples[-2]["time"]
        and all(s["photo_memory"] for s in samples[-2:])
    )
    return {"states": summary, "expected_layouts": layouts, "confirmed": confirmed}


def audit(folder, dest=None):
    from s190_uhd import WI, checked
    from s204_shadow import verified_stages

    root = Path(__file__).resolve().parents[2]
    folder = Path(folder)
    trace = json.loads((folder / "trace.json").read_bytes())
    movie = json.loads((folder / "movie.json").read_bytes())
    info = trace["uhd25"]
    require(info["source_sha256"] == WI and verified_stages(info), "Not a verified shadow layout")
    idle = stopped(trace, movie, (folder / "devices.log").read_text(errors="replace"))
    image = checked(root / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    snap = info["after_stop"]
    gate = release_gate(info, idle)
    require(not snap["region"][5], "Live child still busy")
    replay = native_replay(image, snap)
    exit_report = photo_exit(trace)
    report = {
        "wi": WI,
        "guest": info["lab_sha256"],
        "idle_samples": idle,
        "preflight": gate,
        "native_busy": [
            verify_busy(image, info["release_samples"][-1], pid)
            for pid in (*PIDS, COMMON_ID)
            if info["release_samples"][-1]["pools"][str(pid)]["runtime"][25]
        ],
        "native_replay": replay,
        "release_samples": info.get("release_samples", []),
        "photo_exit": exit_report,
        "guest_released": exit_report["confirmed"],
        "scope": "Preflight observes movie LV. Only photo_exit checks QEMU turnover. Separate Unicorn replay of WI child delete, layout loops and stock child constructor assumes idle service returns and mocks malloc/free and the pool backend. No USB.",
    }
    if dest is None:
        dest = root / "emulator/reports/s205-evidence/release"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (folder.parent.name + "-release.json")).write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    import sys

    print(audit(sys.argv[1])["native_replay"])
