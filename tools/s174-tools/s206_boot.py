# SPDX-License-Identifier: GPL-2.0-or-later
"""WI Live View startup diagnosis. No hardware access or guest writes."""

from s180_buffers import sequence


def stalled_fe(samples):
    """S222. Recognise a stuck pre-LV guest despite a non-full queue."""
    if len(samples) < 3:
        return False
    a, b, c = samples[-3:]
    if not (a["t"] < b["t"] < c["t"] and c["t"] - a["t"] >= 7):
        return False
    if not all(
        e.get("name") == "sample"
        and e.get("mode") == 2 and e.get("cap_sm") == 1
        and e.get("svc15", "")[2:4] == "02"
        and e.get("allocated") == e.get("submitted") == e.get("stop_count") == 1
        and e.get("queue") == 3
        and e.get("ready") == e.get("lock") == e.get("prep") == 0
        and e.get("error_mask") == e.get("rec_state") == 0
        and not any(k in e for k in ("armed_for_keys", "key_request", "record_start_observed"))
        for e in (a, b, c)
    ):
        return False
    x, y, z = (e.get("fe_pending", 0) for e in (a, b, c))
    return 0 < x < y < z and z >= 512 and z - x >= 48


def undrained_start(samples):
    """Reject a growing WI movie LV backlog before issuing either REC key.

    The capture queue need not be full. In this failure all allocations remain
    pending, no LV frame ever retires, and both ordinary balance counters stay
    at zero. A slow host alone cannot meet the frame-count predicates.
    """
    if len(samples) < 3:
        return False
    a, b, c = samples[-3:]
    if c["t"] - a["t"] < 7 or c.get("stop_count", 0) < 192:
        return False
    if not all(
        e["name"] == "sample"
        and e["mode"] == 25
        and e.get("ready") == e.get("lock") == 1
        and e.get("cap_sm") == 2
        and e["svc15"][2:4] == "09"
        and e.get("prep") == e.get("rec_state") == e.get("error_mask") == 0
        and e.get("input_balance") == e.get("output_balance") == 0
        and 0 < e["stop_count"] == e["allocated"] <= e["submitted"]
        and sequence(e) == 0
        and not any(k in e for k in ("armed_for_keys", "key_request", "record_start_observed"))
        for e in (a, b, c)
    ):
        return False
    return (
        a["allocated"] < b["allocated"] < c["allocated"]
        and c["allocated"] - a["allocated"] >= 48
        and len({s["submitted"] - s["allocated"] for s in (a, b, c)}) == 1
    )
