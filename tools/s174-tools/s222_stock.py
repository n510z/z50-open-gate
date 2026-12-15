"""S222 physical control. Audit the stock MOV and sequential WI counter reads."""

import json
from collections import Counter
from statistics import median

from s206_verify import check
from s213_analysis import control, lines, movie
from s219_measure import frame_stats
from s222_hardware import ROOT, require


def brackets(rows):
    data = []
    for row in rows:
        pre, iip, post, other = [
            row[k] for k in ("pending_before", "iip", "pending_after", "other_pending")
        ]
        times = [t for field in (pre, iip, post, other) for t in field[:2]]
        require(times == sorted(times), "USB order")
        data.append((pre[2] - iip[2], post[2] - iip[2], other[2], post[1] - pre[0]))
    left, right, alt, spans = zip(*data)
    return {
        "samples": len(data),
        "pending_before_minus_iip": dict(Counter(left)),
        "pending_after_minus_iip": dict(Counter(right)),
        "other_counter": dict(Counter(alt)),
        "changed_between_reads": sum(a != b for a, b in zip(left, right)),
        "median_bracket_ms": round(1000 * median(spans), 3),
        "max_bracket_ms": round(1000 * max(spans), 3),
    }


def audit(folder):
    before, after, transfer = [
        json.loads((folder / (x + ".json")).read_bytes())
        for x in ("before", "after", "transfer")
    ]
    require(
        all(
            before[k] == after[k]
            for k in (
                "app",
                "mode",
                "code",
                "size",
                "selector",
                "gate",
                "prm",
                "rows",
                "literal",
            )
        ),
        "changed settings",
    )
    seq = after["seq"]
    require(
        seq["ready"] == 3 and not any(seq[k] for k in ("prep", "rec", "error", "lock")),
        "not idle",
    )
    rows = lines(folder)
    path = folder / "camera.mov"
    meta = check(path)
    frames = frame_stats(path)
    require(
        meta["rate"] == "30000/1001"
        and meta["frames"] == frames["n"]
        and meta["all_pts"],
        "video",
    )
    return {
        "transfer": transfer,
        "control": control(rows),
        "queues": brackets(rows),
        "video": movie(folder),
        "decoded": frames,
        "tracks": meta,
        "audio_minus_video_us": round(1e6 * meta["delta"] / meta["rate_hz"], 3),
        "after": seq,
        "battery": [before["battery"], after["battery"]],
    }


if __name__ == "__main__":
    folder = ROOT / "s222-evidence/stock30"
    result = audit(folder)
    (folder / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["queues"],
        result["control"],
        result["decoded"]["distinct"],
        result["video"],
    )
