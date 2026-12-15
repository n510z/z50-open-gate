"""S218. Separate FE progress, IIP response, WI ring residence and MOV time."""

import itertools
import json
import struct
import sys
from collections import Counter
from pathlib import Path

from s206_cycle import programmed_inputs
from s215_trace import limits, require
from s216_analyze import analyze
from s217_check import inspect as verify_mov
from s217_demand import inspect as verify_demand


def fields(log, name):
    for line in log.splitlines():
        if line.startswith(name + " "):
            yield dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)


def jobs(events):
    # Only compare the same live job and tag, not historical slot contents.
    pending = {}
    result = []
    submits = releases = 0
    for e in events:
        g = e.get("grid_job")
        if g and g["stage"] == "release":
            releases += 1
        if not g or "tag" not in g or "job" not in g:
            continue
        key = g["job"], g["tag"]
        if g["stage"] == "submit":
            submits += 1
            pending[key] = e["iip_frame"], submits, releases
        elif g["stage"] == "finish":
            pending.pop(key, None)
        elif g["stage"] == "use" and e["prep"] == 3:
            require(key in pending, "missing job submission")
            tick, enqueued, freed = pending[key]
            delta = e["iip_frame"] - tick
            require(delta >= 0, "FE reset")
            result.append(
                {
                    "tag": key[1],
                    "submit": tick,
                    "later_submits": submits - enqueued,
                    "later_releases": releases - freed,
                    "use": e["iip_frame"],
                    "delay": delta,
                    "depth": e["wi_iip_queues"][2],
                    "grid_match": bool(g.get("header")) and g["header"][0] == key[1],
                }
            )
    require(result, "missing LVIIP jobs")
    return result


def retention(grid):
    # A release can happen before the new submit probe. Use the larger
    # count to include reads in that gap. This is a replay, not a patch.
    distances = [max(a["later_submits"], a["later_releases"]) for a in grid]
    return {
        "max_distance": max(distances),
        "at_risk": {
            str(n): [
                a["tag"] for a, gap in zip(grid, distances, strict=True) if gap >= n
            ]
            for n in (10, 15, 16, 20)
        },
    }


def descriptor_prefix(events, count):
    """Cross-check the upstream probe against actual pushes, not raw hit counts."""
    descriptors = []
    pushes = []
    repeated = []
    previous = None
    for i, e in enumerate(events):
        if "wi_push" in e:
            pushes.append(tuple(e["wi_push"][2:5:2]))
        if not e.get("encoder_input") or e.get("mode") != 16:
            continue
        raw = bytes.fromhex(e["encoder_input"])
        require(len(raw) == 28, "invalid observed descriptor")
        offset = struct.unpack_from("<H", raw, 14)[0]
        pair = tuple(x + offset for x in struct.unpack_from("<II", raw, 20))
        key = e["name"], e["iip_frame"], raw
        if previous == (i - 1, key) and len(descriptors) == len(pushes) + 1:
            repeated.append({"events": [i - 1, i], "position": len(descriptors)})
        else:
            descriptors.append(pair)
        previous = i, key
    n = min(len(descriptors), count)
    require(n > 0 and descriptors[:n] == pushes[:n], "upstream descriptor vs WI push")
    return {"checked_prefix": n, "extra_observations": repeated}


def transfers(events, writes, geometry):
    """Pair fresh choices against prior pushes in FIFO order even across address reuse."""
    pushes = []
    picked = []
    used = 0
    for e in events:
        if "wi_push" in e:
            w, h, y, sy, uv, suv = e["wi_push"]
            require([w, h, sy] == geometry and sy == suv, "push geometry")
            require(e["wi_attempt_done"][0] == len(pushes), "lost push")
            pushes.append((y, uv, e["iip_frame"]))
        if "wi_source" not in e:
            continue
        i = len(picked)
        require(i < len(writes), "unprogrammed choice")
        pair = tuple(int(writes[i][k], 16) for k in ("y", "uv"))
        row = {
            "index": i + 1,
            "cached": e["wi_source"] == "cached",
            "frame": e["iip_frame"],
        }
        if not row["cached"]:
            require(used < len(pushes), "missing input")
            y, uv, fe = pushes[used]
            require((y, uv) == pair and e["iip_frame"] >= fe, "push order or address")
            used += 1
            row.update(push=used, delay=e["iip_frame"] - fe)
        else:
            require(used and pushes[used - 1][:2] == pair, "different cache")
        picked.append(row)
    require(picked and len(writes) == len(picked), "missing choices")
    return {"attempts": len(pushes), "taken": used, "rows": picked}


def recovery(log, mode, bursts=1):
    schedule = limits(log, bursts)
    require(
        schedule["complete"] and schedule["skipped"] == 15 * bursts, "incomplete hold window"
    )
    held = [int(x["seq"]) for x in fields(log, "Z50_IIP_REC_LIMIT") if x["hold"] == "1"]
    late = list(fields(log, "Z50_IIP_RECOVER"))
    require(
        [int(x["from"]) for x in late] == (held if mode == "late" else []),
        "unpaired recovery",
    )
    for x in late:
        require(
            int(x["seq"]) == int(x["from"]) + 1 and not int(x["events"], 16) & 0x730,
            "extra sync or stale row",
        )
    return {
        "scheduled": len(late),
        "events": dict(Counter(x["events"] for x in late)),
        "outputs": dict(Counter(x["out"] for x in late)),
        "completed_both": sum((int(x["events"], 16) & 12) == 12 for x in late),
    }


def pacing(log, fps):
    delays = []
    pending = None
    for x in fields(log, "Z50_H264_PACE"):
        if "wait" in x:
            require(pending is None and int(x["depth"]) < 3, "bad bank wait")
            pending = x
        else:
            require(pending and pending["wait"] == x["resume"], "unmatched release")
            ns = int(x["ns"]) - int(pending["ns"])
            require(ns > 0 and int(x["resume"]) % 3 == 2, "invalid delay")
            delays.append(
                {
                    "picture": int(x["resume"]) + 1,
                    "ns": ns,
                    "before": int(pending["depth"]),
                    "after": int(x["depth"]),
                    "timeout": int(x["depth"]) < 3,
                }
            )
            pending = None
    pics = list(fields(log, "Z50_H264_PICTURE"))
    require(all(int(x["n"]) == n for n, x in enumerate(pics, 1)), "picture numbering")
    stamps = [int(x["ns"]) for x in pics]
    require(
        len(stamps) > 1 and all(a < b for a, b in itertools.pairwise(stamps)),
        "picture clock",
    )
    span = stamps[-1] - stamps[0]
    return {
        "delays": delays,
        "wait_ms": sum(x["ns"] for x in delays) / 1e6,
        "max_interval_ms": max(b - a for a, b in itertools.pairwise(stamps)) / 1e6,
        "pending_at_stop": pending,
        "pictures": len(stamps),
        "effective_fps": (len(stamps) - 1) * 1e9 / span,
        "overrun_ms": (span - (len(stamps) - 1) * 1e9 / fps) / 1e6,
    }


def publications(log):
    """Distinguish preloaded entries from logged slot submissions before DMA."""
    slots = []
    initial = matched = 0
    for line in log.splitlines():
        if not line.startswith(("Z50_IIP_VIDEO_SLOT ", "Z50_IIP_VIDEO_DMA ")):
            continue
        x = dict(t.split("=", 1) for t in line.split()[1:] if "=" in t)
        if "slot" in x:
            if x["slot"] == "1":
                y = int(x["y"], 16) + 128
                slots.append((int(x["seq"]), y, y + int(x["delta"], 16)))
        elif x["repeat"] == "0":
            if x["submitted"] == "0":
                require(not matched, "late preload")
                initial += 1
                continue
            sample = (int(x["seq"]), int(x["y"], 16), int(x["uv"], 16))
            require(
                matched < len(slots) and sample == slots[matched],
                "IIP publication vs DMA",
            )
            matched += 1
    return {"preloaded": initial, "published": len(slots), "matched_dma": matched}


def inspect(folder):
    tr = json.loads((folder / "trace.json").read_bytes())
    log = (folder / "devices.log").read_text(errors="replace")
    report = json.loads((folder / "movie.json").read_bytes())
    mode = report["iip_schedule"]
    opts = tr["provenance"]["device_options"]
    fps = int(opts["Z50_H264_FPS"])
    require(
        (opts.get("Z50_IIP_RECOVER") == "1") == (mode == "late")
        and (opts.get("Z50_WI_PACE_BANK") == "1") == (mode == "pace"),
        "different model",
    )
    geometry = {40: [3840, 2160, 3984], 25: [4176, 2784, 4320]}[fps]
    grid = jobs(tr["events"])
    lifecycle = analyze(tr["events"], shape=(35, 23) if fps == 25 else (32, 18))
    require(len(lifecycle["rows"]) == len(grid), "missing grid histories")
    for a, b in zip(grid, lifecycle["rows"], strict=True):
        require(
            a["tag"] == b["tag"] and a["grid_match"] == (b["tag"] == b["seen"]),
            "inconsistent grid observations",
        )
    ring = transfers(tr["events"], programmed_inputs(log), geometry)
    clock = pacing(log, fps)
    published = publications(log)
    require(
        published["preloaded"] + published["matched_dma"]
        == sum(not r["cached"] for r in ring["rows"][: clock["pictures"]]),
        "fresh choices vs DMA count",
    )
    data = {
        "mode": mode,
        "fps": fps,
        "geometry": geometry,
        "grid": grid,
        "lifecycle": lifecycle,
        "retention_replay": retention(grid),
        "peak_job_delay": max(x["delay"] for x in grid),
        "wrong_grid_tags": sum(not x["grid_match"] for x in grid),
        "ring": ring,
        "descriptor_prefix": descriptor_prefix(tr["events"], clock["pictures"]),
        "publications": published,
        "recovery": recovery(log, mode),
        "clock": clock,
    }
    (folder / "schedule.json").write_text(json.dumps(data, indent=2) + "\n")
    sync = verify_mov(folder)
    require(clock["pictures"] == sync["frames"], "movie count")
    verify_demand(folder)
    print(
        folder,
        mode,
        clock["effective_fps"],
        data["peak_job_delay"],
        sync["unique_markers"],
        sync["frames"],
        sync["failures"],
    )


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        inspect(Path(folder))
