"""Separate stock USB frame counters, saved MOV timing and historical AVC events."""

import itertools
import json
import math
from fractions import Fraction
from pathlib import Path
from statistics import median

import numpy as np

from s190_uhd import WI, checked

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "emulator/reports/s206-evidence"
CAMERA = DEST / "camera"


def read(path):
    return json.loads(path.read_bytes())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def estimate(a, left, right, col):
    x = (a[:, left] + a[:, right]) / 2
    y = a[:, col]
    require(
        len(y) > 20 and min(np.diff(x)) > 0 and min(np.diff(y)) >= 0 and max(y) > min(y), "Counter reset"
    )
    slope, intercept = np.polyfit(x, y, 1)
    return {
        "hz": round(float(slope), 6),
        "max_poll_ms": float(1000 * max(a[:, right] - a[:, left])),
        "max_residual_frames": float(max(abs(y - (x * slope + intercept)))),
    }


def physical():
    before, after = (read(CAMERA / f"{s}.json") for s in ("before", "after"))
    require(
        all(before[k] == after[k] for k in ("identity", "size", "app", "selector", "tg", "gate", "prm")),
        "Restore mismatch",
    )
    result = []
    for mode, rate in [(0, Fraction(30000, 1001)), (1, Fraction(25))]:
        rec = read(CAMERA / f"stock{mode}.json")
        (obj,) = [x for x in read(CAMERA / "verification.json") if Fraction(x["video"]["rate"]) == rate]
        v = obj["video"]
        require(rec["start"] == rec["stop"] == 0x2001 and rec["mode"] == mode, "Take")
        require(
            v["decoded"]
            and v["all_pts"]
            and v["delta"] == 0
            and v["size"] == [3840, 2160]
            and v["codec"] == "h264",
            "MOV",
        )
        require(rec["tg"] == int(rec["registers"]["tg"][3], 16) == 3174, "TG window")
        a = np.array(rec["samples"])
        out = {
            "clip": obj["name"],
            "frames": v["frames"],
            "duration": v["duration"],
            "rate": str(rate),
            "tg_rows": rec["tg"],
            "sample_count": len(a),
            "sequence": estimate(a, 0, 2, 1),
            "allocated": estimate(a, 2, 7, 3),
            "submitted": estimate(a, 2, 7, 4),
            "recorder": estimate(a, 7, 11, 8),
            "file_mbit_s": round(obj["size"] * 8 / v["duration"] / 1e6, 3),
        }
        require(abs(out["sequence"]["hz"] - float(rate)) < 0.1, "Unexpected sequence frequency")
        result.append(out)
    return result


def irq(path):
    sample = read(path)
    events = sample["b"]
    done = [t for t, v, _ in events if v & 4096]
    nominal = next(
        (
            float(rate)
            for idx, rate in [
                (0, 30000 / 1001),
                (7, 30000 / 1001),
                (3, 120000 / 1001),
                (5, 60000 / 1001),
            ]
            if f"d0a0-{idx}" in path.name
        ),
        25,
    )
    require(len(done) > 1 and all(b > a for a, b in itertools.pairwise(done)), "Timing order")
    hz = sample["frq"] or 48000000
    spans = [
        (next(d for d in done if d > t) - t) * 1000 / hz
        for t, v, _ in events
        if v & 0x30000 and t < done[-1]
    ]
    return {
        "name": path.name,
        "width": sample["size"]["w"],
        "height": sample["size"]["h"],
        "frq": sample["frq"],
        "assumed_hz": hz,
        "estimated_hz_at_nominal": (done[-1] - done[0]) * nominal / (len(done) - 1),
        "completions": len(done),
        "nominal": nominal,
        "events": len(spans),
        "min_ms": min(spans) if spans else None,
        "median_ms": median(spans) if spans else None,
        "max_ms": max(spans) if spans else None,
        "combined_done_and_bank": sum(bool(v & 4096 and v & 0x30000) for _, v, _ in events),
        "outside_25ms": sum(v > 25 for v in spans),
        "overruns": sum(bool(v & 0x100000) for _, v, _ in events),
    }


def owner():
    pre, expanded, after, reopened = [
        read(CAMERA / (s + ".json"))
        for s in ("imp4176/before", "imp4176/expanded", "imp4176/after", "reopened/before")
    ]
    require(
        all(
            j["imp_owner"]["busy"] == 1 and j["imp_owner"]["tag"] == 0x11B0000
            for j in (pre, expanded, after, reopened)
        ),
        "Owner",
    )
    require(
        all(
            j["imp_owner"]["child"][:5] == pre["imp_owner"]["child"][:5]
            and all(j["pools"][k][1:6] == p[1:6] for k, p in pre["pools"].items())
            for j in (after, reopened)
        ),
        "Live pool restore",
    )
    require(
        expanded["imp_owner"]["child"][:5] == [0x11B0000, 0xB0364000, 47824896, 23912448, 2], "Child"
    )
    return {
        k: v["imp_owner"]["child"]
        for k, v in zip(("before", "expanded", "after", "reopened"), (pre, expanded, after, reopened))
    }


def archived_open_gate():
    """Cross-check existing full-card downloads against archived capture and integrity reports."""
    samples = []
    for key in ("s197-evidence/minute/w2", "s199-evidence/minute/guard"):
        folder = DEST.parent / key
        (path,) = folder.glob("*c2b*.json")
        rec = read(path)
        (download,) = read(folder / "video/download-manifest.json")
        check = read(folder / "integrity.json")
        tail = read(folder / "tail.json")
        require(
            download["complete"]
            and download["name"] == check["name"] == tail["name"]
            and check["verified_sha256"] == download["sha256"]
            and download["size"] == download["bytes"],
            "Archive identity",
        )
        steps = rec["steps"]
        require(
            steps["start"] == steps["stop"] == "0x2001"
            and steps["d0a0"] == 1
            and rec["during"]["coded"] == [3840, 2560]
            and rec["during"]["tg"] == 3780,
            "Archive take",
        )
        dims = [
            [int(v, 16) >> 16 for v in rec["snaps"][k]["frame"][2:4]] for k in ("rec_0.5s", "rec_1.5s")
        ]
        require(dims == [[4000, 2688]] * 2, "Unexpected intermediate geometry")
        frames = check["decoded"]
        require(
            frames == check["distinct"] == tail["frames"]
            and frames >= 1500
            and check["contiguous_pts"]
            and not check["duplicates"]
            and not tail["bad_tail"]
            and check["pcm_samples"] * 25 == 48000 * frames,
            "Archive continuity",
        )
        samples.append(
            {
                "folder": key,
                "profile": rec["profile"],
                "name": check["name"],
                "sha256": download["sha256"],
                "tg_rows": rec["during"]["tg"],
                "intermediate": dims[0],
                "coded": rec["during"]["coded"],
                "frames": frames,
                "seconds": frames / 25,
                "pcm_pairs": check["pcm_samples"],
            }
        )
    return samples


def target_load(w, h, fps, rows):
    # No assumption that chroma rate, reference complexity, memory bandwidth,
    # clock rates or codec alignment constraints are identical across modes.
    return {
        "coded": [w, h],
        "fps": fps,
        "macroblocks_s": math.ceil(w / 16) * math.ceil(h / 16) * fps,
        "tg_rows_assumed": rows,
        "maximum_line_us_without_blanking": 1e6 / fps / rows,
    }


def run():
    image = checked(ROOT / "mv10/apps/out/usbw/EG1630WI.BIN", WI).lower()
    counts = {
        k: image.count(k.encode()) + image.count(k.encode("utf-16le"))
        for k in ("hevc", "h265", "h.265", "hvc1", "hev1", "h264", "avc1")
    }
    return {
        "physical": physical(),
        "archived_open_gate": archived_open_gate(),
        "estimates_only": [
            target_load(*x)
            for x in [
                (3840, 2160, 30000 / 1001, 3174),
                (3840, 2560, 25, 3780),
                (4176, 2784, 25, 3780),
                (3840, 2160, 40, 3174),
            ]
        ],
        "owner": owner(),
        "wi": WI,
        "codec_strings": counts,
        "archived": [
            irq(f)
            for f in sorted((ROOT / "mv10/apps/enctest2/reports").glob("*.json"))
            if "b" in read(f)
        ],
        "scope": "Stock USB counters vs host monotonic clock. Event to completion is not the minimum possible frame period. No direct TG line time, physical 4176 REC, 40p REC or HEVC support inferred.",
    }


if __name__ == "__main__":
    report = run()
    (DEST / "measurements.json").write_text(json.dumps(report, indent=2))
    print(report["physical"])
    for row in report["archived"]:
        print(
            row["name"],
            row["events"],
            row["outside_25ms"],
            row["overruns"],
            int(row["estimated_hz_at_nominal"]),
        )
