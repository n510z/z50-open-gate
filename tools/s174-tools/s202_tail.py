"""Compare same-phase pictures before/after wrap, including both chroma planes."""

import hashlib
import json

import av
import numpy as np

from s202_chart import OUT, PERIOD
from s202_ring import load, require


def decode(path, start, stop):
    with av.open(str(path)) as mov:
        for i, frame in enumerate(mov.decode(video=0)):
            if i >= stop:
                return
            if i >= start:
                require(
                    frame.format.name == "yuv420p" and i == frame.pts * frame.time_base * 25,
                    "Video format",
                )
                yield [
                    np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)[:, : p.width]
                    for p in frame.planes
                ]


def check(folder=OUT / "counter-run"):
    info = load(folder, "ring")
    path = folder / "fat-001.mov"
    require(info["mov"] == hashlib.sha256(path.read_bytes()).hexdigest(), "FAT extraction changed")
    n = info["frames"]
    require(n > PERIOD, "Not enough pictures")
    rows = []
    for i, (before, current) in enumerate(
        zip(decode(path, 0, n - PERIOD), decode(path, PERIOD, n), strict=True)
    ):
        left, right = info["rows"][i], info["rows"][i + PERIOD]
        require(
            left["decoded"] == right["decoded"] and left["slot"] != right["slot"],
            "Not a cross-slot pair",
        )
        entry = {"frame": i + PERIOD, "reference": i}
        for key, a, b in zip("YUV", before, current, strict=True):
            h = a.shape[0]
            diff = av_absdiff(a, b)
            band = diff[-h // 29 :]
            # Six rectangles well inside the chart's static bars.
            bars = [
                abs(float(x.mean()) - float(y.mean()))
                for x, y in zip(bar_samples(a), bar_samples(b), strict=True)
            ]
            entry[key] = [
                round(float(v), 4) for v in (diff.mean(), band.mean(), diff[-1].mean(), max(bars))
            ]
        rows.append(entry)
    result = {
        "columns": ["mean_abs", "bottom_band_mean_abs", "last_row_mean_abs", "max_bar_mean_shift"],
        "units": "8-bit YUV, decoded vs same phase 59 pictures earlier",
        "pairs": len(rows),
        "max": {k: np.max([r[k] for r in rows], axis=0).tolist() for k in "YUV"},
        "last": rows[-1],
        "rows": rows,
    }
    print({k: v for k, v in result.items() if k != "rows"})
    (folder / "tail.json").write_text(json.dumps(result, indent=2))


def av_absdiff(a, b):
    return np.maximum(a, b) - np.minimum(a, b)


def bar_samples(a):
    h, w = a.shape
    for i in range(6):
        x = round(w * (200 + 200 * i) / 1400)
        yield a[round(0.76 * h) : round(0.81 * h), x - 32 : x + 32]


if __name__ == "__main__":
    check()
