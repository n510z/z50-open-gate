"""Offline stock Z50 measurements. No camera required."""

import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

import av
import numpy as np
from s213_analysis import control, lines, movie

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s219-evidence"


def need(value, message):
    if not value:
        raise ValueError(message)


def read(p):
    return json.loads(p.read_bytes())


def frame_stats(path):
    hashes = []
    ydiff = []
    prev = None
    with av.open(str(path)) as stream:
        for frame in stream.decode(video=0):
            need(
                not frame.is_corrupt and (frame.width, frame.height) == (3840, 2160),
                "bad frame",
            )
            need(frame.pts * frame.time_base * 30000 == len(hashes) * 1001, "timestamp")
            need(frame.format.name in ("yuv420p", "yuvj420p"), "unexpected chroma")
            digest = hashlib.blake2b(digest_size=16)
            for idx, plane in enumerate(frame.planes):
                a = np.frombuffer(
                    plane, dtype=np.uint8, count=plane.line_size * plane.height
                ).reshape(plane.height, plane.line_size)[:, : plane.width]
                digest.update(np.ascontiguousarray(a))
                if idx == 0:
                    sample = a[::8, ::8].astype(np.int16)
                    if prev is not None:
                        ydiff.append(float(np.abs(sample - prev).mean()))
                    prev = sample
            hashes.append(digest.hexdigest())
    need(len(hashes) > 1, "empty video")
    return {
        "n": len(hashes),
        "distinct": len(set(hashes)),
        "identical_neighbors": [
            i for i, (a, b) in enumerate(itertools.pairwise(hashes), 2) if a == b
        ],
        "sampled_abs_luma_delta": ydiff,
        "yuv_blake2b128": hashes,
    }


def edge_windows(bursts):
    # At an unknown instant between request and response WI returned count k.
    # The transition k->k+1 lies between the prior request and the next response.
    intervals = []
    windows = []
    skips = 0
    for burst in bursts:
        last = None
        for a, b in itertools.pairwise(burst):
            need(a[0] <= a[1] <= b[0] <= b[1] and b[3] >= a[3], "time or counter reset")
            if a[3] == b[3]:
                continue
            if b[3] - a[3] != 1:
                skips += 1
                last = None
                continue
            w = (a[0], b[1])
            windows.append(w)
            if last is not None:
                lo = max(0, w[0] - last[1])
                hi = w[1] - last[0]
                mid = (sum(w) - sum(last)) / 2
                intervals.append([1000 * x for x in (lo, mid, hi)])
            last = w
    need(intervals, "no consecutive transitions")
    data = np.array(intervals)
    return {
        "edges": len(windows),
        "intervals": len(intervals),
        "skips": skips,
        "bounds_ms": intervals,
        "median_bounds_ms": np.median(data, axis=0).tolist(),
        "midpoint_percentiles_ms": np.percentile(data[:, 1], [5, 50, 95]).tolist(),
        "edge_window_median_ms": float(np.median([1000 * (b - a) for a, b in windows])),
        "definitely_over_50ms": int((data[:, 0] > 50).sum()),
    }


def analyze(folder):
    before = read(folder / "before.json")
    after = read(folder / "after.json")
    need(
        all(
            before[k] == after[k]
            for k in (
                "size",
                "selector",
                "app",
                "mode",
                "code",
                "prm",
                "literal",
                "gate",
                "rows",
            )
        ),
        "changed profile",
    )
    need(
        after["seq"]["ready"] == 3
        and not any(after["seq"][k] for k in ("rec", "error", "lock", "prep")),
        "not idle",
    )
    rows = lines(folder)
    meta = read(folder / "verified.json")
    video = movie(folder)
    frames = frame_stats(folder / "camera.mov")
    need(
        meta["all_pts"]
        and meta["rate"] == "30000/1001"
        and meta["delta"] == 0
        and meta["frames"] == frames["n"],
        "tracks",
    )
    result = {
        "file": read(folder / "transfer.json"),
        "tracks": meta,
        "video": video,
        "frames": frames,
        "control": control(rows),
        "battery": [before["battery"], after["battery"]],
        "after": after["seq"],
    }
    if "burst" in rows[0]:
        bursts = [r["burst"] for r in rows]
        samples = [s for burst in bursts for s in burst]
        result["edges"] = edge_windows(bursts)
        result["edges"]["samples"] = len(samples)
        result["edges"]["counter_gap"] = dict(Counter(a - b for _, _, a, b in samples))
        result["edges"]["read_ms_percentiles"] = np.percentile(
            [1000 * (s[1] - s[0]) for s in samples], [5, 50, 95]
        ).tolist()
    else:
        result["fifo_counts"] = dict(Counter(r["grid_fifo"][4] for r in rows))
        result["cache_uv_offset"] = dict(
            Counter(r["wi_cache"][4] - r["wi_cache"][3] for r in rows)
        )
    return result


if __name__ == "__main__":
    data = {}
    for name in ("stock30", "burst30"):
        data[name] = x = analyze(OUT / name)
        print(
            name,
            x["control"],
            x["video"]["video_mbps"],
            x["frames"]["distinct"],
            flush=True,
        )
        if "edges" in x:
            print({k: v for k, v in x["edges"].items() if k != "bounds_ms"})
    (OUT / "analysis.json").write_text(json.dumps(data, indent=2) + "\n")
