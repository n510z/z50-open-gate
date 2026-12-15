"""Offline comparison of Z50 WI camera logs. No USB, MOV or QEMU access."""

import hashlib
import json
from collections import Counter
from itertools import pairwise
from pathlib import Path
from statistics import linear_regression

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports"
CONTROL = (
    "s213-evidence/control",
    "s214-evidence/control",
    "s219-evidence/stock30",
    "s219-evidence/burst30",
)
TRIAL = "s214-evidence/take25"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path, sources):
    raw = (ROOT / path).read_bytes()
    sources[path] = hashlib.sha256(raw).hexdigest()
    return [json.loads(line) for line in raw.splitlines()]


def observation(pending, iip, sequence, counters, ring):
    a, b = counters
    w, r = ring
    require(all(0 <= n < 30 for n in (w, r)), "WI input pointers")
    require(min(pending, iip, sequence, a, b) >= 0, "negative counter")
    return {
        "pending": pending,
        "iip": iip,
        "sequence": sequence,
        "attempt": a,
        "output_notification": b,
        "pending_minus_iip": pending - iip,
        "pending_minus_sequence": pending - sequence,
        "sequence_minus_attempt": sequence - a,
        "input_used": (w - r) % 30,
    }


def stock(rows):
    result = []
    for v in rows:
        fields = [v[k] for k in ("capture", "jobs", "iip", "in_ring", "attempt_done")]
        times = [x for field in fields for x in field[:2]]
        require(times == sorted(times), "stock USB order")
        result.append(
            observation(
                v["capture"][4],
                v["iip"][2],
                v["jobs"][3],
                v["attempt_done"][2:],
                v["in_ring"][2:],
            )
        )
    return result


def trial(row):
    _, v = row
    require(v["status"]["rec"] == 1 and v["status"]["prep"] == 3, "outside active REC")
    return observation(
        v["pending"],
        v["lists"][2],
        v["status"]["sequence"],
        v["avc"],
        v["rings"][:2],
    )


def summary(rows):
    require(rows, "no samples")
    return {
        "samples": len(rows),
        "range": {
            k: [min(v[k] for v in rows), max(v[k] for v in rows)] for k in rows[0]
        },
        "histogram": {
            k: dict(sorted(Counter(v[k] for v in rows).items()))
            for k in ("pending_minus_iip", "sequence_minus_attempt", "input_used")
        },
    }


def post_stop(rows):
    require(
        len(rows) > 2 and isinstance(rows[-1], dict) and "error" in rows[-1], "USB end"
    )
    samples = rows[:-1]
    t = [x[0] for x in samples]
    require(all(a < b for a, b in pairwise(t)), "time order")
    values = [trial(r) for r in samples]
    slopes = {}
    for k in (
        "sequence",
        "pending",
        "iip",
        "attempt",
        "output_notification",
        "pending_minus_iip",
    ):
        y = [v[k] for v in values]
        if k in ("sequence", "attempt", "output_notification"):
            require(all(a <= b for a, b in pairwise(y)), "counter reset")
        slopes[k] = round(linear_regression(t, y).slope, 6)
    return {
        **summary(values),
        "first": values[0],
        "last": values[-1],
        "clock_s": [round(t[0], 6), round(t[-1], 6)],
        "span_s": round(t[-1] - t[0], 6),
        "ols_change_per_second": slopes,
        "usb_end": rows[-1]["error"],
    }


def analyze():
    sources = {}
    groups = {}
    controls = []
    for folder in CONTROL:
        rows = stock(read(folder + "/timeline.jsonl", sources))
        controls.extend(rows)
        groups[folder] = summary(rows)
    rec = read(TRIAL + "/record.jsonl", sources)
    require(len(rec) == 1, "expected one REC sample")
    stop = post_stop(read(TRIAL + "/stop.jsonl", sources))
    return {
        "scope": "Physical Z50 archived USB telemetry only. S214 REC must not be repeated.",
        "source_sha256": sources,
        "units": {
            "pending": "C18C0650 outstanding capture jobs",
            "iip": "C233F2E8 entries in IIP list",
            "sequence": "C1890980 job sequence counter",
            "attempt": "C180A808 WI input attempts, including rejected submissions",
            "output_notification": "C180A80C WI output notifications, repeats possible",
            "input_used": "(C1D774BC - C1D774C0) modulo 30 entries",
            "ols_change_per_second": "Least squares on host poll end time, counts/s or entries/s",
        },
        "limits": [
            "USB reads are sequential. S214 reads pending after IIP, controls read it first.",
            "Controls are stock 4K30 during REC. Trial requested 4176x2784 25p. Geometry unverified.",
            "The post-STOP clock starts after the command returns. REC stays active. Do not splice the REC clock.",
            "Differences between queues are symptoms, not a count of leaked objects.",
            "These slopes neither identify IIP service time nor count unique exposures or saved frames.",
        ],
        "control_by_source": groups,
        "control_pooled": summary(controls),
        "trial_first_rec": trial(rec[0]),
        "trial_after_stop_command": stop,
    }


if __name__ == "__main__":
    result = analyze()
    out = ROOT / "s222-evidence/hardware.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(out, result["control_pooled"], result["trial_after_stop_command"])
