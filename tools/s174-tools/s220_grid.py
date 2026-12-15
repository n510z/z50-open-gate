"""S220: follow the UHD grid FIFO from the first movie submission through drain."""

import json
from collections import deque
from pathlib import Path

from s215_trace import require
from s216_jobs import GRID20_HASH, UHD_GRID_HASH
from s218_schedule import fields

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s220-evidence"
SCENARIOS = {
    "wait40": (10, "pace"),
    "p16": (16, "pace"),
    "p20": (20, "pace"),
    "b16": (16, "baseline"),
}


def read(file):
    return json.loads(file.read_bytes())


def lifetime(events, limit, *, shape=(32, 18)):
    fifo = deque()
    live = {}
    used = []
    freed = {}
    gaps = []
    submits = releases = 0
    untagged = 0
    buffers = set()
    unresolved = set()
    for i, e in enumerate(events):
        g = e.get("grid_job")
        if not g or e["prep"] not in (2, 3, 4, 6):
            continue
        stage = g["stage"]
        if stage == "release":
            if not submits:
                continue
            require(
                len(fifo) == limit and g["fifo"][2] == limit - 1 and g["pool"] == 75,
                "invalid release",
            )
            tag, head = fifo.popleft()
            require(
                g["slot"][0] == head and g["header"][0] == tag, "release out of order"
            )
            freed[tag] = i
            releases += 1
            continue
        tag = g.get("tag")
        if stage == "submit":
            require(
                tag == submits + 1
                and g["header"][0] == tag
                and g["shape"] == list(shape),
                "bad submission",
            )
            require(g["fifo"][2] == len(fifo) < limit, "unobserved push or pop")
            head = g["slot"][0]
            require(
                head == g["entry"] and head not in (s[1] for s in fifo), "occupied slot"
            )
            fifo.append((tag, head))
            live[tag] = (g["job"], head, releases, g["buffer"][:3], g["grid"], i)
            buffers.add(g["buffer"][0])
            submits += 1
            continue
        if stage == "finish":
            if tag not in live:
                require(
                    e["prep"] == 6 and g.get("slot") == [0] and tag > submits,
                    "unobserved movie grid at finish",
                )
                untagged += 1
                continue
            require(live[tag][0] == g["job"], "finish on different job")
            if tag in unresolved:
                unresolved.remove(tag)
                if tag in freed:
                    gaps.append(tag)
            del live[tag]
            continue
        require(
            stage == "use" and tag in live and tag not in unresolved, "no matching job"
        )
        job, head, pops, buf, prefix, start = live[tag]
        require((g["job"], g["slot"][0]) == (job, head), "grid reference changed")
        used.append(
            {
                "tag": tag,
                "seen": g["header"][0],
                "prep": e["prep"],
                "submit": start,
                "use": i,
                "release": freed.get(tag),
                "age": max(submits - tag, releases - pops),
                "same_block": buf == g["buffer"][:3],
                "same_prefix": prefix == g["grid"],
            }
        )
        unresolved.add(tag)
    require(
        used and not unresolved and not live and len(fifo) == limit,
        "incomplete movie grid trace",
    )
    result = {
        "submits": submits,
        "releases": releases,
        "blocks": len(buffers),
        "without_grid": untagged,
        "max_age": max(x["age"] for x in used),
        "released_by_finish": gaps,
        "rows": used,
    }
    for stage in (3, 4):
        part = [x for x in used if x["prep"] == stage]
        require(part, "missing phase")
        result[str(stage)] = {
            "uses": len(part),
            "bad": [x["tag"] for x in part if x["seen"] != x["tag"]],
            "early": [x["tag"] for x in part if x["release"] is not None],
            "changed_prefix": [x["tag"] for x in part if not x["same_prefix"]],
            "changed_block": [x["tag"] for x in part if not x["same_block"]],
        }
    return result


def window(log, markers, count=39):
    """Same number of pictures, before differing tail lengths affect the mean."""
    pictures = list(fields(log, "Z50_H264_PICTURE"))
    require(len(pictures) == len(markers) >= count > 1, "short AVC trace")
    times = [int(p["ns"]) for p in pictures[:count]]
    require(all(int(p["n"]) == n for n, p in enumerate(pictures, 1)), "picture order")
    require(all(times[i] > times[i - 1] for i in range(1, count)), "clock reversal")
    seconds = (times[-1] - times[0]) / 1e9
    changes = sum(markers[i] != markers[i - 1] for i in range(1, count))
    return {
        "pictures": count,
        "changes": changes,
        "elapsed_ms": seconds * 1000,
        "nominal_ms": (count - 1) * 25,
        "avc_fps": (count - 1) / seconds,
        "marker_changes_per_second": changes / seconds,
    }


def inspect(folder, limit, mode):
    tr = read(folder / "trace.json")
    info = tr["uhd25"]
    opts = tr["provenance"]["device_options"]
    require(
        info["lab_sha256"]
        == tr["provenance"]["firmware"]["sha256"]
        == UHD_GRID_HASH[limit],
        "guest hash",
    )
    require(
        info.get("uhd_grid", {}).get("limit", 10) == limit
        and info["keep_tail"]
        and info["avc40"],
        "guest settings",
    )
    require(
        opts["Z50_LV_CPU_SHIFT"] == "2"
        and opts["Z50_PPC_STREAM_PERIOD_NS"] == "25000000"
        and opts["Z50_IIP_REC_HOLD"] == "2",
        "timing",
    )
    s = read(folder / "schedule.json")
    sync = read(folder / "sync.json")
    stop = read(folder / "demand.json")["stop"]
    require(
        s["mode"] == mode and s["fps"] == 40 and sync["stop"] == [sync["frames"]],
        "wrong experiment",
    )
    require(
        not stop["preview_start_pending"]
        and not stop["preview_start_allocated"]
        and stop["last_prep"] == 0
        and stop["last_ready"] == 3,
        "preview not restored",
    )
    grid = lifetime(tr["events"], limit)
    require(
        len(grid["3"]["bad"]) == s["wrong_grid_tags"], "different REC mismatch count"
    )
    clock = s["clock"]
    return {
        "limit": limit,
        "mode": mode,
        "qemu": sync["qemu"],
        "guest": sync["guest"],
        "grid": grid,
        "fps": clock["effective_fps"],
        "wait_ms": clock["wait_ms"],
        "peak_iip": sync["peak_depth_at_choice"],
        "frames": sync["frames"],
        "unique": sync["unique_markers"],
        "markers": sync["markers"],
        "repeats": sync["cached_pairs_verified"],
        "first39": window(
            (folder / "devices.log").read_text(errors="replace"), sync["markers"]
        ),
        "failures": sync["failures"],
        "stop": stop,
    }


def wide_history():
    results = {}
    for name in ("wait25", "redo25"):
        folder = OUT.parent / "s218-evidence" / name
        tr = read(folder / "trace.json")
        require(tr["uhd25"]["lab_sha256"] == GRID20_HASH, "wrong wide guest")
        grid = lifetime(tr["events"], 20, shape=(35, 23))
        results[name] = grid
    return results


def compare():
    runs = {}
    for name, (limit, mode) in SCENARIOS.items():
        folder = OUT.parent / "s218-evidence" / name if limit == 10 else OUT / name
        runs[name] = x = inspect(folder, limit, mode)
        print(
            name,
            x["unique"],
            x["frames"],
            round(x["fps"], 3),
            x["failures"],
            [(x["grid"][k]["uses"], len(x["grid"][k]["bad"])) for k in ("3", "4")],
        )
    require(len({x["qemu"] for x in runs.values()}) == 1, "different QEMU builds")
    common = set.intersection(
        *({r["tag"] for r in run["grid"]["rows"]} for run in runs.values())
    )
    require(
        common and common == set(range(min(common), max(common) + 1)),
        "non-contiguous common tags",
    )
    for x in runs.values():
        rows = [r for r in x["grid"]["rows"] if r["tag"] in common]
        x["common"] = {
            "first": min(common),
            "last": max(common),
            "uses": len(rows),
            "wrong": sum(r["seen"] != r["tag"] for r in rows),
        }
    (OUT / "comparison.json").write_text(json.dumps(runs, indent=2) + "\n")
    (OUT / "wide-history.json").write_text(json.dumps(wide_history(), indent=2) + "\n")


if __name__ == "__main__":
    compare()
