"""Reconcile actual WI FIFO assignments against later grid users, without touching the camera."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from s214_stop import HASH
from s215_trace import decoded, limits
from s216_jobs import GRID20_HASH

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s216-evidence"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def analyze(events, *, shape=(35, 23)):
    active = {}
    releases = {}
    assignments = {}
    tags = []
    grids = set()
    pointers = set()
    addrs = set()
    fifo = []
    counts = Counter()
    for idx, e in enumerate(events):
        b = e.get("grid_job")
        if not b:
            continue
        stage = b["stage"]
        # S216 uses 35 x 23. S218 also observes 32 x 18 in UHD, same 4B pool.
        if stage == "release":
            require(b["pool"] == 75, "wrong release")
            if b["header"]:
                releases[(b["slot"][0], b["header"][0])] = idx
            continue
        key = b["job"]
        if stage == "finish":
            if (
                b.get("flags")
                and b["flags"][0] & 4
                and key in active
                and active[key][1]["tag"] == b["tag"]
            ):
                del active[key]
            continue
        if not b.get("slot"):
            if stage == "use" and e["prep"] == 3:
                counts["missing_slot"] += 1
            continue
        head = b["slot"][0]
        if stage == "submit":
            require(head == b["entry"], "header not at job+3D04")
            active[key] = (idx, b)
            if b.get("header"):
                assignments[head] = (idx, b["header"][0])
            continue
        if stage != "use" or e["prep"] != 3:
            continue
        if b["shape"] != list(shape):
            counts["other_shape"] += 1
            continue
        counts["uses"] += 1
        if not b.get("header") or not b.get("buffer"):
            counts["missing"] += 1
            continue
        tag = b["tag"]
        cur = b["header"][0]
        data = b["header"][1]
        buf = b["buffer"]
        require(buf[1] == 524288 and 0 <= buf[2] < 24, "unexpected grid pool")
        require(buf[0] == 0xD3CCB400 + buf[2] * 0x80000, "unexpected 4B address")
        pointers.add(data)
        addrs.add(buf[0])
        grids.add(tuple(b["grid"]))
        if key not in active or active[key][1]["tag"] != tag:
            counts["no_submit"] += 1
            continue
        start, original = active[key]
        require(original["slot"] == b["slot"], "slot changed in job")
        fifo.append(original["fifo"][2])
        prior = original.get("header")
        if not prior or prior[0] != tag:
            counts["wrong_at_assignment"] += 1
            continue
        free = releases.get((head, tag))
        reuse, number = assignments[head]
        early = free is not None and start < free < idx
        reassigned = (
            early
            and free < reuse < idx
            and number == cur
            and assignments[head][1] != tag
        )
        if early:
            counts["released_before_use"] += 1
        if reassigned:
            counts["reuse_confirmed"] += 1
        if tag != cur:
            counts["wrong_at_use"] += 1
        if not b.get("grid") or not original.get("grid"):
            counts["missing_prefix"] += 1
        elif b["grid"] != original["grid"]:
            counts["grid_prefix_changed"] += 1
        tags.append(
            {
                "tag": tag,
                "seen": cur,
                "queue": e["wi_iip_queues"][2],
                "job": hex(key),
                "head": hex(head),
                "slot": buf[2],
                "same_buffer": original.get("buffer", [])[:3] == buf[:3],
                "submit_event": start,
                "release_event": free if early else None,
                "reuse_event": reuse if reassigned else None,
                "use_event": idx,
            }
        )
    return {
        "counts": dict(counts),
        "fifo_before_push": sorted(set(fifo)),
        "distinct_buffer_records": len(pointers),
        "distinct_grid_bases": len(addrs),
        "grid_prefix_variants": len(grids),
        "first_mismatch": next((a for a in tags if a["tag"] != a["seen"]), None),
        "rows": tags,
    }


def inspect(folder):
    t = json.loads((folder / "trace.json").read_bytes())
    report = json.loads((folder / "movie.json").read_bytes())
    log = (folder / "devices.log").read_text(errors="replace")
    info = t["uhd25"]
    opts = t["provenance"]["device_options"]
    shift = int(opts["Z50_LV_CPU_SHIFT"])
    require(
        t["grid_jobs"]
        and info["lab_sha256"] == (GRID20_HASH if "grid20" in info else HASH[False]),
        "wrong fixture",
    )
    require(
        f"Z50_PPC_CPU old_shift=5 requested={shift} applied=1" in log,
        "unconfirmed cpu change",
    )
    require(
        opts["Z50_H264_FPS"] == "25" and opts["Z50_PPC_STREAM_PERIOD_NS"] == "40000000",
        "wrong cadence",
    )
    sched = limits(log)
    events = t["events"]
    irqs = [x for x in events if x["name"] == "0x102bed12" and x.get("recorder_irqs")]
    data = analyze(events)
    pressure = [
        {
            "irq": i["recorder_irqs"],
            "iip": i["wi_iip_queues"][2],
            "attempt": i["wi_attempt_done"][0],
            "output": i["wi_attempt_done"][1],
        }
        for i in irqs
    ]
    movies = {}
    for p in folder.glob("fat-*.mov"):
        movies[p.name] = decoded(p)
        movies[p.name]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    return {
        "guest": info["lab_sha256"],
        "qemu": t["provenance"]["qemu"]["sha256"],
        "shift": shift,
        "schedule": sched,
        "stop_irq": report.get("stop_irq"),
        "early_stop": t.get("early_stop"),
        "trace_exit": report.get("trace_exit", 0),
        "photo_exit": report.get("photo_exit", {}).get("confirmed", False),
        "fifo": data,
        "pressure": pressure,
        "source": dict(Counter(i["wi_source"] for i in events if "wi_source" in i)),
        "stage_errors": re.findall(
            r"^Z50_(?:IIP_VIDEO_MISS|H264_ERROR|IIP_VIDEO_STALE).*", log, re.MULTILINE
        )[:5],
        "returned": bool(t.get("record_return_s")),
        "diagnostic": str(t.get("nor_diagnostic", ""))[:210],
        "movies": movies,
    }


def compare(results):
    require(set(results) == {"base", "fast", "grid20"}, "need all three runs")
    require(len({a["qemu"] for a in results.values()}) == 1, "different QEMU")
    groups = {}
    for name, a in results.items():
        require(
            a["guest"] == (GRID20_HASH if name == "grid20" else HASH[False]),
            "wrong run",
        )
        require(a["shift"] == (2 if name == "fast" else 3), "wrong CPU")
        require(
            a["schedule"]
            == {
                "ticks": 30,
                "skipped": 15,
                "complete": True,
                "divisor": 2,
                "extra_control_ticks": 0,
            },
            "hold timing",
        )
        rows = a["fifo"]["rows"]
        # Some tasks visit the probe twice. Keep only the first observation per tag.
        groups[name] = {r["tag"]: r for r in reversed(rows)}
    tags = sorted(set.intersection(*(set(d) for d in groups.values())))
    require(tags, "no comparable jobs")
    return {
        "tags": tags,
        "runs": {
            k: {
                "wrong": [i for i in tags if g[i]["seen"] != i],
                "released": [i for i in tags if g[i]["release_event"] is not None],
                "reused": [i for i in tags if g[i]["reuse_event"] is not None],
                "depth": [g[i]["queue"] for i in tags],
            }
            for k, g in groups.items()
        },
    }


if __name__ == "__main__":
    results = {}
    for p in [OUT / name for name in ("base", "fast", "grid20")]:
        if (p / "trace.json").is_file():
            a = inspect(p)
            results[p.name] = a
            print(p.name, a["shift"], a["fifo"]["counts"], a["source"], a["returned"])
    comparison = compare(results)
    (OUT / "comparison.json").write_text(
        json.dumps(comparison, indent=2) + "\n", encoding="utf8"
    )
    (OUT / "analysis.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf8"
    )
