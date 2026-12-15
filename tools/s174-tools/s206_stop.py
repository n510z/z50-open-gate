"""Read-only WI capture STOP accounting. No keys or synthesized acknowledgements."""

import json
from pathlib import Path

from s190_uhd import WI

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "emulator/reports/s205-evidence"


def restart_transition(rows, first):
    """The first encoder probe may interrupt a job before WI unlinks it.

    Require progress on the very next FE tick and settled queues before the
    second encoder probe. Never apply this exception at the drain boundary.
    """
    start = rows.index(first)
    nxt = next((x for x in rows[start + 1 :] if x["name"] == "0x102bed12"), None)
    if not nxt or first["wi_iip_queues"] != [1, 0, 1] or first["stop_count"] != 3:
        raise ValueError("Unexpected WI queue topology")
    attempts, completed = first["wi_attempt_done"]
    # A second legal ordering has a new WI input between the completion
    # and the encoder snapshot. Require proof on both sides of that push.
    if nxt["wi_attempt_done"] == [attempts + 1, completed + 1]:
        tick = first["iip_frame"] + 1
        end = rows.index(nxt)
        later = next((x for x in rows[end+1:] if x["name"] == "0x102bed12"), None)
        mid = [e for e in rows[start+1:end] if e["name"] in ("0x1012ee80", "0x10292dfe")]
        if not (
            later and [e["name"] for e in mid] == ["0x1012ee80", "0x10292dfe"]
            and mid[1].get("wi_push")
            and all(e["iip_frame"] == tick and e["wi_attempt_done"] == [attempts, completed + 1]
                    and e["wi_iip_queues"] == [0, 0, 2] and e["stop_count"] == 2 for e in mid)
            and nxt["iip_frame"] == tick and nxt["wi_iip_queues"] == [0, 0, 2]
            and nxt["stop_count"] == 3 and later["iip_frame"] == tick+1
            and later["wi_attempt_done"] == [attempts+2, completed+2]
            and later["wi_iip_queues"] == [0, 0, 2] and later["stop_count"] == 2
            and all(e["prep"] == 3 and not e["error_mask"] for e in rows[start:rows.index(later)+1])
        ):
            raise ValueError("Unresolved WI restart queue")
        return {"before": first["wi_iip_queues"], "after": later["wi_iip_queues"],
                "ticks": 2, "interleaved_push": True}
    if not (
        nxt["prep"] == 3
        and nxt["iip_frame"] == first["iip_frame"] + 1
        and nxt["wi_attempt_done"] == [attempts, completed + 1]
        and nxt["wi_iip_queues"] == [0, 0, nxt["stop_count"]]
        and nxt["stop_count"] > 0
        and all(x["prep"] == 3 and not x["error_mask"] for x in rows[start : rows.index(nxt) + 1])
    ):
        raise ValueError("Unresolved WI restart queue")
    return {
        "before": first["wi_iip_queues"],
        "after": nxt["wi_iip_queues"],
        "ticks": nxt["iip_frame"] - first["iip_frame"],
    }


def inspect_stop(trace, *, verified_restart=False):
    cfg = trace.get("uhd25", {})
    if cfg.get("source_sha256") != WI or cfg.get("profile") != "lab-shadow-4176":
        raise ValueError("Expected WI shadow 4176")
    rows = trace["events"]
    keys = [i for i, e in enumerate(rows) if e.get("key_request", {}).get("key") == "rec"]
    if len(keys) != 2:
        raise ValueError("Expected one REC and one STOP")
    first, stop = keys
    reset = next(
        (
            e
            for e in rows[first:stop]
            if e["mode"] == 16
            and e["prep"] == 1
            and e["svc15"][2:4] in ("06", "08")
            and e["allocated"] == 0
        ),
        None,
    )
    encoder = next(
        (
            e
            for e in rows[first:stop]
            if e["name"] == "0x102bed12" and e["prep"] == 3 and "wi_iip_queues" in e
        ),
        None,
    )
    drain = [e for e in rows[stop:] if e["name"] == "0x10209718" and e["prep"] == 6]
    if reset is None or encoder is None or len(drain) != 1:
        raise ValueError("Incomplete startup or drain observations")
    done = drain[0]
    if done["wi_stop_mask"] or done["wi_stop_units"] or done["svc15"][2:4] != "0e":
        raise ValueError("Not at capture drain boundary")
    transition = {}
    if len(done["wi_iip_queues"]) != 3 or done["wi_iip_queues"][:2] != [0, 0]:
        raise ValueError("Unexpected WI queue topology")
    if len(encoder["wi_iip_queues"]) != 3 or encoder["wi_iip_queues"][:2] != [0, 0]:
        if not verified_restart:
            raise ValueError("Unexpected WI queue topology")
        transition["restart_transition"] = restart_transition(rows[first:stop], encoder)
    # WI 0x10149648 increments C18C0650, 0x1014901C decrements it.
    # The independent IIP list-depth word is C233F2E8. A sampled mismatch
    # is not, by itself, proof of a leaked descriptor.
    gap = done["stop_count"] - done["wi_iip_queues"][2]
    tail = [e for e in rows if e["name"] == "sample" and e["t"] > done["t"]]
    returned = bool(trace.get("record_return_s"))
    waiting = (
        not returned
        and len(tail) >= 3
        and tail[-1]["t"] - tail[-3]["t"] >= 5
        and all(
            e["prep"] == 6
            and e["svc15"][2:4] == "0e"
            and e["stop_count"] == gap > 0
            and e["stop_acks"] == 0x1B
            for e in tail[-3:]
        )
    )
    return {
        **transition,
        "rec_pending": rows[first]["stop_count"],
        "reset_pending": reset["stop_count"],
        "first_encoder_gap": encoder["stop_count"] - encoder["wi_iip_queues"][2],
        "drain_pending": done["stop_count"],
        "drain_jobs": done["wi_iip_queues"][2],
        "drain_gap": gap,
        "outcome": "lv_return" if returned else "pending_after_drain" if waiting else "unknown",
        "observed_after_drain_s": round(tail[-1]["t"] - done["t"], 3) if tail else None,
    }


def run():
    result = {}
    for path in sorted(EVIDENCE.rglob("trace.json")):
        trace = json.loads(path.read_bytes())
        if trace.get("uhd25", {}).get("profile") != "lab-shadow-4176":
            continue
        key = path.parent.relative_to(EVIDENCE).as_posix()
        try:
            result[key] = inspect_stop(trace)
        except ValueError as err:
            result[key] = {"outcome": "unknown", "reason": str(err)}
    return result


if __name__ == "__main__":
    out = ROOT / "emulator/reports/s206-evidence/stop"
    out.mkdir(exist_ok=True, parents=True)
    report = run()
    (out / "accounting.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    for key, summary in report.items():
        print(key, summary)
