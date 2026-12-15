"""Offline Z50 WI: reconcile AVC metadata, register writes and secondary frame capacity."""

import argparse
import json
import re
import struct
from collections import Counter

import s201_capacity as capacity
from s190_uhd import BASE, WI, checked
from s193_pool import COMMON, TABLES
from s198_refs import REF0, REF1, REPORTS, ROOT, run
from s202_preview import experiment
from s202_ring import PLAN, audit, load, require
from s202_tail import check

OUT = REPORTS / "s203-evidence"
PLAN203 = OUT / "reserve-4176"
RUN = OUT / "counter-run"
SHA = "0f605934a656d105aeaf8951376c8c711805df2af07432c7471fa116cbc42e88"
LIMITS = ((REF0, 0xF6D0E400), (REF1, 0xF4575C00))
WIDTH, HEIGHT, PITCH = 4176, 2784, 4320


def align(x, n):
    return ((x + n - 1) // n) * n


def budgets(limits):
    # RB_nonSlice.h is a related SoC, not a measured EXPEED6 layout.
    pitch = align(WIDTH, 128)
    tiled = sum(align(pitch * align(h, 32), 16384) for h in (HEIGHT, HEIGHT // 2))
    sizes = {
        "visible420": WIDTH * HEIGHT * 3 // 2,
        "input_pitch420": PITCH * HEIGHT * 3 // 2,
        "m10v_bank_scenario": tiled,
        "pitch422": PITCH * HEIGHT * 2,
        "pitch422_plus20": PITCH * (HEIGHT + 20) * 2,
    }
    return [
        {
            "base": hex(a),
            "end_exclusive": hex(b),
            "capacity": b - a,
            "slack": {k: b - a - v for k, v in sizes.items()},
        }
        for a, b in limits
    ]


def poolmap(image):
    active = {}
    for table in (COMMON, TABLES[3]):
        for idx, ptr in enumerate(struct.unpack_from("<81I", image, table - BASE)):
            if ptr:
                _, size, slot, _, base, _ = struct.unpack_from("<6I", image, ptr - BASE)
                if size:
                    active[idx] = (base, base + size, slot)
    return active


def validate_pools(active, plan):
    s = plan["secondary"]
    start, end, slot = active[0x2E]
    require(
        (start, end, slot) == (s["start"], 0xBB821000, s["slot"])
        and end - start == s["total"] == 2 * slot
        and slot >= WIDTH * HEIGHT * 2,
        "2E extent",
    )
    require(
        active[0x35][0] == 0xF4975C00
        and active[0x35][1] >= LIMITS[0][1]
        and active[0x35][0] + 0xBDD800 == REF0,
        "Reference partition",
    )
    pyramid = plan["pool34"]
    require(
        active[0x1B][1] == pyramid["base"] and active[0x2D][1] == active[0x1B][0],
        "Incorrect pool layout",
    )
    gap = start - pyramid["base"] - pyramid["bytes"]
    require(gap >= 0, "Pyramid overlap")
    for idx, (a, b, _) in active.items():
        for owner, (lo, hi) in [
            (0x35, LIMITS[0]),
            (None, LIMITS[1]),
            (0x2E, (start, end)),
            (None, (pyramid["base"], pyramid["base"] + pyramid["bytes"])),
        ]:
            require(idx == owner or b <= lo or hi <= a, f"Overlap {idx:#x} at {lo:#x}")
    return gap


def register_check(log, expected):
    writes = {}
    for addr, val, rej in re.findall(
        r"^Z50_CAPTURE_OBSERVE W (0x24070[0-9a-f]{3}) size=4 value=(0x[0-9a-f]+) .*?rejected=(\d+)",
        log,
        re.MULTILINE,
    ):
        if addr in expected:
            require(int(rej) == 0 and int(val, 16) == int(expected[addr], 16), f"AVC write {addr}")
            writes[addr] = hex(int(val, 16))
    require(writes == expected, "Incomplete AVC register trace")
    return writes


def offline():
    plan = load(PLAN203, "plan")
    image = bytes(checked(PLAN203 / "uhd25.lab", SHA))
    prev = checked(PLAN / "uhd25.lab", load(PLAN, "plan")["lab_sha256"])
    i = 0x1136A964 - BASE
    require(image[:i] == prev[:i] and image[i + 24 : -2] == prev[i + 24 : -2], "Unexpected EG edits")
    stock = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
    require(poolmap(stock)[0x1B][:2] == (0xF236AC00, LIMITS[1][1]), "Original 1B")
    gap = validate_pools(poolmap(image), plan)
    (ref,) = (REPORTS / "s199-evidence/minute/guard").glob("*c2b*.json")
    sample = json.loads(ref.read_bytes())["during"]
    native = run(stock, sample, WIDTH, HEIGHT, PITCH)
    require(
        native["refs"] == sample["refs"][:2] and native["available_bytes"] == [b - a for a, b in LIMITS],
        "Reference mismatch",
    )
    cases = []
    for prm, output in ((True, (WIDTH, HEIGHT)), (False, (3840, 2160))):
        for slot in (0, 1):
            row = experiment(image, "active" if prm else "split", (WIDTH, HEIGHT), 2, prm, output, slot)
            require(row["margin_if_422"] >= 0, "Secondary shortfall")
            cases.append(row)
    data = {
        "sha256": SHA,
        "stock": WI,
        "refs": native["refs"],
        "registers": native["avc_mmio"],
        "input_bytes": native["packed_input_bytes"],
        "scenarios": budgets(LIMITS),
        "pyramid_gap": gap,
        "secondary": cases,
        "scope": "Isolated WI code with fixture allocators and locks. Reference DMA not measured. 2E is a QEMU-only enlargement.",
    }
    (OUT / "capacity.json").write_text(json.dumps(data, indent=2))
    return data


def trace_check(data):
    trace = load(RUN, "trace")
    log = (RUN / "devices.log").read_text(errors="replace")
    regs = register_check(log, data["registers"])
    events = trace["events"]
    frames = [e for e in events if e.get("mode") == 16 and "encoder_input" in e]
    classes = []
    for e in events:
        if "preview_class" in e:
            v = e["preview_class"]
            dims = struct.unpack_from("<HH", bytes.fromhex(v["descriptor"]), 10)
            classes.append({"t": e["t"], "kind": v["kind"], "dimensions": dims})
    ring = load(RUN, "ring")
    require(len(frames) >= ring["frames"] and ring["lab"] == SHA, "Trace extent")
    require(
        classes and all(x["kind"] == 1 and x["dimensions"] == (3840, 2160) for x in classes),
        "Unexpected preview branch",
    )
    counts = Counter()
    for e in frames:
        cfg = e["wi_avc_buffers"]
        require(
            cfg[2:8] == [0xF4975C00, 0xBDD800, REF0, 0x17BB000, LIMITS[0][1], 0x8000]
            and cfg[8:10] == [REF0, REF1],
            "Reference pointer or extent changed",
        )
        counts[cfg[11]] += 1
    require(
        [e["wi_avc_buffers"][11] for e in frames] == [0] * 3 + [data["input_bytes"]] * (len(frames) - 3),
        "Input length",
    )
    candidates = [
        line
        for line in log.splitlines()
        if line.startswith("Z50_CAPTURE_OBSERVE W ")
        and (match := re.search(r"value=(0x[0-9a-f]+)", line))
        and 0xF4975C00 <= int(match[1], 16) < REF0
    ]
    result = {
        "reference_samples": len(frames),
        "registers": regs,
        "size_field_counts": dict(counts),
        "uhd_partition_possible_writes": candidates,
        "preview_class": classes,
        "stop": ring["traced_2e"],
        "scope": "WI table samples and programmed addresses. Host x264 manages its own reference frames.",
    }
    (OUT / "references.json").write_text(json.dumps(result, indent=2))
    return result


def hardware(folder=OUT):
    """Verify actual idle allocation and a separate read-only USB session."""
    before, live, after, recheck = (
        load(folder / "capacity1", name) for name in ("before", "expanded", "after", "recheck")
    )
    reopened = load(folder / "reopened", "before")
    originals = load(folder / "capacity1", "undo")
    require(
        len(originals) == 8 and originals == load(folder / "reopened", "undo") and recheck["restored"],
        "Restoration not verified",
    )
    descs = capacity.verify_map(reserve=True)
    stock = {pid: capacity.stock(a, 6) for pid, a in capacity.RECS.items()}
    changes = {}
    for name, s in (("before", before), ("expanded", live), ("after", after), ("reopened", reopened)):
        active = name == "expanded"
        capacity.check_pools({int(k): v for k, v in s["pools"].items()}, descs if active else stock)
        capacity.check_child(s["child"], 3, active)
        require(
            s["size"] == s["app"] == int(active)
            and all(s[k] == before[k] for k in ("tg", "ring", "prm", "gate", "row")),
            "Changed recording state",
        )
        previews = s["preview"]
        require(
            len(previews) >= 2
            and previews[-1]["sequence"] > previews[0]["sequence"]
            and all(
                x["ready"] == 3 and not any(x[k] for k in ("error", "lock", "rec", "prep"))
                for x in previews
            ),
            "Live View did not advance",
        )
        changes[name] = [x["sequence"] for x in previews]
    previous = load(REPORTS / "s201-evidence/capacity1", "expanded")["pools"]["46"][3]
    slot = live["pools"]["46"][3]
    gate = {
        "source": "Z50 C2.60 USBW148, temporary Live View capacity only",
        "sequence": changes,
        "restored_ranges": len(originals),
        "slot_2e": slot,
        "added_per_slot_vs_s201": slot - previous,
        "margin_4176_pitch4176_full_uv": slot - WIDTH * HEIGHT * 2,
        "runtime_first_words": {
            k: [v["pools"][k][0] for v in (before, live, after, reopened)] for k in before["pools"]
        },
        "hardware_rec_tested": False,
        "ready_for_4176_rec": False,
        "unverified": [
            "temporary layout across REC and STOP",
            "sensor timing and ISP geometry",
            "AVC DMA, throughput and reference footprints",
            "actual MOV and photo coverage",
        ],
    }
    (folder / "gate.json").write_text(json.dumps(gate, indent=2))
    return gate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    data = offline()
    print(data["scenarios"], data["pyramid_gap"])
    if args.run:
        audit("counter-run", root=OUT, plan_dir=PLAN203)
        check(RUN)
        print(trace_check(data))
        print(hardware())
