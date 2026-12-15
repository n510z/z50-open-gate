"""Offline QEMU WI comparisons: guest selection vs DMA consumption, not USB captures."""

import itertools
import json
import re
from collections import Counter
from pathlib import Path

import av
import numpy as np

from s202_chart import read_marker
from s212_mov import dimensions
from s214_stop import HASH

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s215-evidence"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def limits(log, bursts=1):
    require(1 <= bursts <= 16, "burst count")
    rows = [
        tuple(map(int, m.groups()))
        for m in re.finditer(
            r"^Z50_IIP_REC_LIMIT tick=(\d+) seq=(\d+) divisor=(\d+) hold=(\d+)$",
            log,
            re.MULTILINE,
        )
    ]
    # Older builds could re-arm on the photo exit. Report that separately
    # so it cannot be folded into a 30-period movie window.
    split = next((i for i, row in enumerate(rows) if i and row[0] == 15), len(rows))
    tail = rows[split:]
    if tail:
        require(
            bursts == 1 and split == 30
            and all(
                row[2:] == (1, 0) and row[0] == 15 + i for i, row in enumerate(tail)
            ),
            "unexpected second episode",
        )
    rows = rows[:split]
    for i, (tick, seq, n, h) in enumerate(rows):
        require(
            1 <= n <= 8
            and tick == 15 + 60 * (i // 30) + i % 30
            and i < bursts * 30
            and (bursts == 1 or (n == 2 and seq - tick == rows[0][1] - 15))
            and h == int((tick - 14) % n != 0),
            "bad hold schedule",
        )
        if i:
            require(
                seq > rows[i - 1][1] and n == rows[0][2], "missed or restarted schedule"
            )
    return {
        "extra_control_ticks": len(tail),
        "ticks": len(rows),
        "skipped": sum(r[-1] for r in rows),
        "complete": len(rows) == 30 * bursts,
        "divisor": rows[0][2] if rows else None,
    }


def selection(events):
    choices = [e for e in events if "wi_source" in e]
    first = None
    for e in choices:
        kind = e["wi_source"]
        require(
            e["name"] == {"new": "0x102931ce", "cached": "0x1029317e"}[kind],
            "branch mixup",
        )
        if kind == "cached":
            require(e["wi_repeat_byte"] == 1, "unexpected mode")
            if first is None:
                first = {
                    k: e[k]
                    for k in (
                        "iip_frame",
                        "wi_attempt_done",
                        "wi_iip_queues",
                        "wi_cached",
                        "stop_count",
                        "prep",
                    )
                }
    return {
        "new": sum(e["wi_source"] == "new" for e in choices),
        "cached": sum(e["wi_source"] == "cached" for e in choices),
        "repeat_flags": sorted({e["wi_repeat_byte"] for e in choices}),
        "first_cached": first,
    }


def decoded(path):
    markers = []
    with av.open(str(path)) as f:
        video = f.streams.video[0]
        require(
            video.average_rate == 25 and (video.width, video.height) == (4176, 2784),
            "video format",
        )
        for i, frame in enumerate(f.decode(video)):
            require(
                not frame.is_corrupt
                and frame.pts is not None
                and frame.pts * frame.time_base * 25 == i,
                "PTS",
            )
            y = frame.planes[0]
            data = np.frombuffer(
                y, dtype=np.uint8, count=y.line_size * frame.height
            ).reshape(frame.height, y.line_size)
            markers.append(read_marker(data[:, : frame.width]))
        require(len(markers) == video.frames > 0, "decode count")
    return {
        "geometry": dimensions(path),
        "frames": len(markers),
        "indices": markers,
        "distinct": len(set(markers)),
        "adjacent_repeats": sum(x == y for x, y in itertools.pairwise(markers)),
    }


def fault(tr):
    diag = tr.get("nor_diagnostic", "")
    site = None
    if diag:
        pc = re.search(r"R\[15\]\(PC\)=([0-9A-Fa-f]{8})", diag)
        task = re.search(r"task +: \[([^\]]+)\]", diag)
        far = re.search(r"DFAR =([0-9A-Fa-f]{8})", diag)
        site = {
            "pc": pc[1] if pc else None,
            "task": task[1] if task else None,
            "dfar": far[1] if far else None,
        }
    samples = [e for e in tr["events"] if "lviip" in e]
    valid = [e for e in samples if e["lviip"]["coherent"] and e["lviip"]["data"]]
    nulls = [e for e in samples if e["lviip"]["coherent"] and not e["lviip"]["data"]]

    def compact(e):
        return {
            k: e[k]
            for k in (
                "lviip",
                "wi_iip_queues",
                "wi_attempt_done",
                "iip_frame",
                "stop_count",
                "prep",
            )
        }

    stream = [
        {
            "frame": e["iip_frame"],
            "q": e["wi_iip_queues"][-1],
            "tag": e["lviip"]["info"][0],
            "pointer": e["lviip"]["data"],
        }
        for e in samples
        if e["lviip"]["coherent"] and e["prep"] == 3
    ]
    unique = sorted({row["pointer"] for row in stream if row["pointer"]})
    jumps = [
        {"a": a["tag"], "b": b["tag"], "q": b["q"]}
        for a, b in itertools.pairwise(stream)
        if b["tag"] != a["tag"] + 1
    ]
    period = next(
        (
            n
            for n in range(1, len(stream) // 2 + 1)
            if all(
                x["pointer"] == y["pointer"] != 0 for x, y in zip(stream, stream[n:])
            )
        ),
        None,
    )
    return {
        "pointer_period": period,
        "stream": stream,
        "jumps": jumps,
        "pointer_steps": sorted({b - a for a, b in itertools.pairwise(unique)}),
        "diagnostic": site,
        "observed": len(samples),
        "valid": len(valid),
        "null": len(nulls),
        "different_heads": len({e["lviip"]["head"] for e in valid}),
        "different_data": len({e["lviip"]["data"] for e in valid}),
        "last_valid": compact(valid[-1]) if valid else None,
        "first_null": compact(nulls[0]) if nulls else None,
    }


def inspect(p):
    tr = json.loads((p / "trace.json").read_bytes())
    meta = tr["provenance"]
    guest = tr["uhd25"]["lab_sha256"]
    require(guest == HASH[False], "unexpected WI guest")
    opt = meta["device_options"]
    log = (p / "devices.log").read_text(encoding="utf8", errors="replace")
    events = tr["events"]
    keys = [
        i for i, e in enumerate(events) if e.get("key_request", {}).get("key") == "rec"
    ]
    bounds = [0, *keys, len(events)]
    sections = []
    for label, a, b in zip(("preview", "record", "stop"), bounds, bounds[1:]):
        part = events[a:b]
        if not part:
            continue
        q = [e["wi_iip_queues"][2] for e in part if "wi_iip_queues" in e]
        pending = [e["stop_count"] for e in part]
        sections.append(
            dict(
                stage=label,
                peak_pending=max(pending),
                end_pending=pending[-1],
                peak_iip=max(q, default=None),
                **selection(part),
            )
        )
    dma = [
        (int(n), int(order), int(repeat))
        for n, order, repeat in re.findall(
            r"^Z50_IIP_VIDEO_DMA n=(\d+) .*?order=(\d+) .*?repeat=(\d+)",
            log,
            re.MULTILINE,
        )
    ]
    interrupts = [
        e for e in events if e["name"] == "0x102bed12" and "wi_attempt_done" in e
    ]
    balance = [e["wi_attempt_done"][0] - e["wi_attempt_done"][1] for e in interrupts]
    sources = selection(events)
    schedule = limits(log)
    if schedule["ticks"]:
        require(
            str(schedule["divisor"]) == opt.get("Z50_IIP_REC_HOLD"),
            "unexpected active hold",
        )
    nor = tr.get("nor_diagnostic")
    require(not nor or isinstance(nor, str), "bad NOR diagnostic")
    return {
        "lviip": fault(tr),
        "stop_on_repeat": tr.get("stop_on_repeat", False),
        "cached_stop": tr.get("cached_stop"),
        "guest": guest,
        "qemu": meta["qemu"]["sha256"],
        "options": {
            k: v
            for k, v in opt.items()
            if k
            in (
                "Z50_IIP_REC_HOLD",
                "Z50_IIP_OUTPUT_DIVISOR",
                "Z50_H264_FPS",
                "Z50_PPC_STREAM_PERIOD_NS",
            )
        },
        "sections": sections,
        "ready_timeout": bool(tr.get("ready_timed_out")),
        "keys": len(keys),
        "rec_return": bool(tr.get("record_return_s")),
        "schedule": schedule,
        "selection": sources,
        "interrupts": len(interrupts),
        "min_input_minus_output": min(balance, default=None),
        "dma_reads": len(dma),
        "dma_indices": len({d[1] for d in dma}),
        "repeat_reads": sum(d[2] > 0 for d in dma),
        "errors": dict(
            Counter(
                re.findall(
                    r"^Z50_(IIP_VIDEO_(?:ERROR|STALE|MISS)|H264_ERROR)\b",
                    log,
                    re.MULTILINE,
                )
            )
        ),
        "encoder_stop_frames": [
            int(n)
            for n in re.findall(r"^Z50_H264_STOP frames=(\d+)", log, re.MULTILINE)
        ],
        "pressure": [
            {
                "irq": i + 1,
                "input": e["wi_attempt_done"][0],
                "output": e["wi_attempt_done"][1],
                "pending": e["stop_count"],
                "iip": e["wi_iip_queues"][2],
            }
            for i, e in enumerate(interrupts)
        ],
        "movies": {m.name: decoded(m) for m in p.glob("fat-*.mov")},
    }


if __name__ == "__main__":
    report = {
        p.name: inspect(p)
        for p in sorted(OUT.iterdir())
        if (p / "trace.json").is_file()
    }
    require(report, "no S215 runs")
    (OUT / "trace-analysis.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
    for name, r in report.items():
        print(name, r["keys"], r["selection"], r["schedule"], r["encoder_stop_frames"])
