"""Offline prediction at the first WI choice in each bank, before reading cache decisions."""

import json
import sys
from pathlib import Path

from s215_trace import require


def predict(events):
    """Reconstruct demand from cumulative WI push counts. No pixels or branch decisions."""
    used = 0
    groups = []
    predicted = []
    prev = 0
    for i, e in enumerate(events):
        attempts, done = e["wi_attempt_done"]
        queued = e["wi_banks"][5]
        require(queued == i * 3, "missing or reordered bank")
        require(
            attempts >= prev and used <= attempts < used + 30,
            "reset or full input ring",
        )
        available = attempts - used
        fresh = min(3, available)
        # WI rotates the Y/UV bank in some isolated tests. Positions here
        # are a hypothesis to verify against live MMIO and decoded markers.
        missing = list(range(queued + fresh + 1, queued + 4))
        predicted.extend(missing)
        groups.append(
            {
                "queued_before": queued,
                "pushed": attempts,
                "done": done,
                "available": available,
                "expected_cached": missing,
                "reserve_after": available - 3,
                "iip": e["wi_iip_queues"][2],
            }
        )
        prev = attempts
        used += fresh
    return groups, predicted


def boundary(trace):
    """Separate movie drain from newly submitted preview work."""
    events = trace["events"]
    starts = [
        i for i, e in enumerate(events) if e["name"] == "0x10209718" and e["prep"] == 6
    ]
    require(len(starts) == 1, "ambiguous drain")
    offset = starts[0]
    first = events[offset]
    tail = events[offset + 1 :]
    transition = next(e for e in tail if e["prep"] == 7)
    require(
        first["wi_stop_mask"] == 0 and first["stop_count"] == first["wi_iip_queues"][2],
        "drain mismatch",
    )
    require(
        transition["stop_count"] == transition["allocated"] == 0,
        "pending at preview transition",
    )
    last = events[-1]
    return {
        "drain_pending": first["stop_count"],
        "drain_iip": first["wi_iip_queues"][2],
        "preview_start_pending": transition["stop_count"],
        "preview_start_allocated": transition["allocated"],
        "last_allocated": last["allocated"],
        "last_pending": last["stop_count"],
        "last_prep": last["prep"],
        "last_ready": last["ready"],
        "return_sample_host_seconds": trace.get("record_return_s"),
    }


def inspect(folder):
    trace = json.loads((folder / "trace.json").read_bytes())
    choices = [e for e in trace["events"] if "wi_source" in e]
    require(choices and len(choices) % 3 == 0, "partial bank")
    groups, predicted = predict(choices[::3])
    actual = [i + 1 for i, e in enumerate(choices) if e["wi_source"] == "cached"]
    sync = json.loads((folder / "sync.json").read_bytes())
    require(predicted == actual, "branch forecast failed")
    frames = sync["frames"]
    require(
        [n for n in predicted if n <= frames] == sync["cached_pairs_verified"],
        "decoded forecast failed",
    )
    require(len(choices) == frames + 6, "unexpected lookahead")
    result = {
        "source": sync["sha256"],
        "stop": boundary(trace),
        "groups": groups,
        "predicted": predicted,
        "frames": frames,
        "choices": len(choices),
        "scope": "Only at WI bank boundaries with a verified zero baseline. "
        "Predicts from attempted submissions. Excludes actual DMA readiness. "
        "Last six positions were programmed but not consumed.",
    }
    (folder / "demand.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8"
    )
    print(folder, len(predicted), "of", len(choices), "cached")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        inspect(Path(arg))
