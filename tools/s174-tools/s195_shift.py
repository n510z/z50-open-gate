"""Measure luma/chroma displacement in the final frames of stationary Z50 clips."""

import argparse
from pathlib import Path
import json
import av
import numpy as np


def displacement(reference, image):
    # Positive values mean the current picture samples later source rows.
    # Compare a common rectangle for every candidate, excluding the new bottom margin.
    h, w = reference.shape

    def reduced(p):
        return p.reshape(h, -1, 16).mean(2).astype("f4")

    a, b = map(reduced, (reference, image))
    top = 16
    end = h - 450
    errors = np.array([np.abs(a[top + i : end + i] - b[top:end]).mean() for i in range(451)])
    k = int(errors.argmin())
    corr = np.corrcoef(a[top + k : end + k].ravel(), b[top:end].ravel())[0, 1]
    return dict(
        rows=k,
        zero_mae=round(float(errors[0]), 4),
        best_mae=round(float(errors[k]), 4),
        at400_mae=round(float(errors[400]), 4),
        corr=round(float(corr), 5),
    )


def run(folder):
    (movie,) = (folder / "video").glob("*.MOV")
    k = json.loads((folder / "stop.json").read_bytes())["clean_prefix"]
    result = {}
    with av.open(str(movie)) as x:
        v = x.streams.video[0]
        v.thread_type = "AUTO"
        x.seek(int((k - 2) / 25 / v.time_base), stream=v)
        for frame in x.decode(v):
            n = round(frame.time * 25)
            if n < k - 2:
                continue
            a = [
                np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)[:, : p.width].copy()
                for p in frame.planes
            ]
            if n == k - 2:
                ref = a
                continue
            result[n] = {
                name: displacement(old, new) for name, old, new in zip(("Y", "Cb", "Cr"), ref, a)
            }
            print(n, result[n])
    (folder / "shift.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    run(p.parse_args().folder)
