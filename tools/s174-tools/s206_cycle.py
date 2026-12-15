"""Correlate decoded counter discontinuities with actual IIP descriptor reuse."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from s202_chart import PERIOD
from s205_check import check
from s205_release import audit
from s206_stop import inspect_stop

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s206-evidence"


def programmed_inputs(log):
    """Read both WI banks at the register boundary, before H.264 consumes them."""
    pattern = re.compile(
        r"^Z50_CAPTURE_OBSERVE W 0x240704(38|3c) size=4 value=0x([0-9a-f]+) "
        r"pc=0x102bed06 lr=0x([0-9a-f]+) .*? ns=(\d+) rejected=0$",
        re.MULTILINE,
    )
    group = []
    pairs = []
    for off, value, caller, stamp in pattern.findall(log):
        slot = len(pairs) % 6
        base = 32 * (slot // 3) + 4 * (slot % 3)
        expected = (("38", "102ab345"), ("3c", "102ab351"), ("38", "102ab35d"), ("3c", "102ab365"))
        k = len(group)
        if (off, caller) != expected[k] or (off == "38" and int(value, 16) != base + k // 2):
            raise ValueError("Unexpected WI bank, slot or writer")
        group.append(value)
        if len(group) == 4:
            pairs.append({"slot": base, "y": group[1], "uv": group[3], "ns": int(stamp)})
            group = []
    if group or not pairs:
        raise ValueError("Incomplete WI input register capture")
    return pairs


def check_writes(log, count):
    pairs = programmed_inputs(log)
    dma = re.findall(r"^Z50_IIP_VIDEO_DMA n=\d+ .*? y=(\w+) uv=(\w+)", log, re.MULTILINE)
    if len(dma) != count or len(pairs) < count:
        raise ValueError("Missing WI or DMA records")
    duplicated = []
    for i, (y, uv) in enumerate(dma):
        if (y, uv) != (pairs[i]["y"], pairs[i]["uv"]):
            raise ValueError(f"WI input differs from DMA at frame {i + 1}")
        if i and (y, uv) == dma[i - 1]:
            duplicated.append({"frame": i + 1, "writes": pairs[i - 1 : i + 1]})
    return {"matched": count, "unused_after_stop": len(pairs) - count, "duplicates": duplicated}


def unused_preload(log, rows, i):
    """Only recognize the unencoded row zero by reconstructing the whole prefix."""
    first, current = rows[0], rows[i]
    if first["order"] != "1" or first["submitted"] != "0" or current["submitted"] != "1" or i < 3:
        return False
    start = int(first["seq"]) - 1
    initial = []
    for n in range(4):
        pos = re.search(
            rf"^Z50_IIP_VIDEO_ROW seq={start + n} ch=0 row={n} mask=[0-9a-f]+ slots=[^/ ]+/([0-9a-f]+)/",
            log,
            re.MULTILINE,
        )
        if not pos:
            return False
        initial.append(int(pos[1], 16) + 128)
    slots = re.findall(
        r"^Z50_IIP_VIDEO_SLOT seq=(\d+) row=\d+ slot=1 mask=2 y=([0-9a-f]+) ", log, re.MULTILINE
    )
    if len(slots) < i - 2 or slots[i - 3][0] != current["seq"]:
        return False
    addresses = initial[1:] + [int(y, 16) + 128 for _, y in slots[: i - 2]]
    return (
        initial[0] == addresses[-1]
        and initial[0] not in addresses[:-1]
        and all(
            int(r["order"]) == k + 1 and int(r["y"], 16) == addresses[k]
            for k, r in enumerate(rows[: i + 1])
        )
    )


def correlate(log, markers, *, dma_offset=0):
    rows = [
        dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)
        for line in log.splitlines()
        if line.startswith("Z50_IIP_VIDEO_DMA ")
    ]
    if len(rows) != len(markers) or not rows:
        raise ValueError("Incomplete DMA observations")
    anomalies = []
    preloads = []
    ages = Counter()
    for i, (r, marker) in enumerate(zip(rows, markers, strict=True)):
        if int(r["n"]) != dma_offset + i + 1 or int(r["input"]) != marker or int(r["order"]) % PERIOD != marker:
            raise ValueError("DMA and MOV counter do not correspond")
        ages[int(r["age"])] += 1
        delta = int(r["order"]) - int(rows[i - 1]["order"]) if i else 1
        if delta == 1 and not int(r["repeat"]) and not int(r["replaced_unread"]):
            continue
        if delta == 1 and not int(r["repeat"]) and unused_preload(log, rows, i):
            preloads.append({"frame": i + 1, "old_order": 0, "new_order": int(r["order"]), "y": r["y"]})
            continue
        same = i > 0 and all(rows[i - 1][k] == r[k] for k in ("seq", "y", "uv", "order"))
        anomalies.append(
            {
                "frame": i + 1,
                "marker": marker,
                "step": delta,
                "same_descriptor": same,
                "previous_reads": int(r["repeat"]),
                "overwrote_unread": bool(int(r["replaced_unread"])),
                "context": rows[max(i - 2, 0) : i + 3],
            }
        )
    return {
        "ages": dict(sorted(ages.items())),
        "frames": len(rows),
        "anomalies": anomalies,
        "unused_preloads": preloads,
    }


def read_jitter(log, fps, count):
    """Time of guest status reads, including IRQ delivery and scheduling latency."""
    stamps = [
        int(t)
        for v, t in re.findall(
            r"^Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=(0x[0-9a-f]+) .*? ns=(\d+) rejected=0",
            log,
            re.MULTILINE,
        )
        if int(v, 16) & 4096
    ]
    if len(stamps) != count or count < 2 or fps not in (25, 40):
        raise ValueError("Incomplete status clock")
    period = 10**9 // fps
    phase = [stamp - stamps[0] - i * period for i, stamp in enumerate(stamps)]
    return {
        "max_phase_ns": max(map(abs, phase)),
        "end_phase_ns": phase[-1],
        "outliers": [
            {"frame": i + 1, "error_ns": v - phase[i - 1]}
            for i, v in enumerate(phase)
            if i and abs(v - phase[i - 1]) * 100 > period
        ],
    }


def verify(folder, *, reuse=False):
    folder = Path(folder)

    def read(name):
        return json.loads((folder / name).read_bytes())

    mov = read("movie.json")
    tr = read("trace.json")
    log = (folder / "devices.log").read_text(errors="replace")
    d = read("decoded.json") if reuse else check(folder)
    if d["sha256"] != hashlib.sha256((folder / "fat-001.mov").read_bytes()).hexdigest():
        raise ValueError("Different MOV")
    obs = correlate(log, d["markers"])
    obs["wi_inputs"] = check_writes(log, obs["frames"])
    obs["guest_reads"] = read_jitter(log, d["fps"], obs["frames"])
    if len(obs["guest_reads"]["outliers"]) != d["irq"]["intervals_outside_1pct"]:
        raise ValueError("Inconsistent status timing")
    opts = tr["provenance"]["device_options"]
    shift = opts["Z50_LV_CPU_SHIFT"]
    errors = d["failures"].copy()
    if not re.search(rf"^Z50_PPC_CPU old_shift=5 requested={shift} applied=1$", log, re.MULTILINE):
        errors.append("cpu_transition")
    if obs["anomalies"]:
        errors.append("dma_discontinuity")
    if obs["wi_inputs"]["duplicates"]:
        errors.append("duplicate_wi_inputs")
    if not d["native_within_1pct"]:
        errors.append("virtual_interval")
    if not tr.get("record_return_s") or not mov["cycle"]["idle_frame_advance"]:
        errors.append("no_return_to_lv")
    if d["fps"] == 25:
        try:
            obs["stop"] = inspect_stop(tr)
        except ValueError as exc:
            errors.append("incomplete_stop")
            obs["stop"] = {"outcome": "unknown", "reason": str(exc)}
        else:
            stop = obs["stop"]
            if stop["reset_pending"]:
                errors.append("pending_at_start_reset")
            if stop["first_encoder_gap"] or stop["drain_gap"] or stop["outcome"] != "lv_return":
                errors.append("stop_accounting")
        obs["released"] = audit(folder, OUT / "release")["guest_released"]
        if not obs["released"]:
            errors.append("pool_retained")
    obs.update(
        attempts=mov["attempt"],
        fps=d["fps"],
        seconds=d["frames"] / d["fps"],
        qemu=tr["provenance"]["qemu"]["sha256"],
        guest=d["guest"],
        mov=d["sha256"],
        preview_ns=opts.get("Z50_PPC_PREVIEW_NS"),
        cpu_shift=shift,
        movie_and_input_verified=d["movie_and_input_verified"],
        failures=errors,
        passed=not errors and d["movie_and_input_verified"],
    )
    (folder / "cycle.json").write_text(json.dumps(obs, indent=2) + "\n", encoding="utf8")
    return obs


if __name__ == "__main__":
    failed = False
    for arg in sys.argv[1:]:
        result = verify(Path(arg))
        print(arg, result["seconds"], result["failures"])
        failed |= not result["passed"]
    sys.exit(int(failed))
