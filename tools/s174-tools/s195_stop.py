"""Tripod-only STOP check for Z50. Combine position and chroma changes."""

import argparse
import json
from itertools import chain, islice
from pathlib import Path

import numpy as np


def chroma(movie):
    import av

    with av.open(str(movie)) as source:
        stream = source.streams.video[0]
        stream.thread_type = "AUTO"
        for i, frame in enumerate(source.decode(stream)):
            if (
                (frame.width, frame.height) != (3840, 2560)
                or frame.format.name not in ("yuv420p", "yuvj420p")
                or frame.pts * frame.time_base * 25 != i
            ):
                raise ValueError("Expected consecutive 3840x2560 25p frames")
            yield np.stack(
                [
                    np.frombuffer(p, dtype=np.uint8).reshape(p.height, p.line_size)[::8, : p.width : 8]
                    for p in frame.planes[1:]
                ]
            )


def analyze(frames, gray):
    frames = iter(frames)
    initial = list(islice(frames, 12))
    if len(initial) < 12:
        raise ValueError("No reference")
    ref = np.median(initial[4:12], axis=0).astype("f4")
    error = []
    jumps = set(gray["earlier_jumps"])
    if gray["tail_start"] is not None:
        jumps.update(range(gray["tail_start"], gray["frames"]))
    color_jumps = []
    for i, uv in enumerate(chain(initial, frames)):
        if uv.shape != ref.shape:
            raise ValueError("Chroma shape changed")
        diff = np.abs(uv - ref)
        fraction = float((diff.max(0) > 16).mean())
        if fraction > 0.10:
            color_jumps.append(i)
        error.append(round(fraction, 6))
    if len(error) != gray["frames"]:
        raise ValueError("Decode count mismatch")
    changes = jumps.union(color_jumps)
    n = len(error)
    while n and n - 1 in changes:
        n -= 1
    return dict(
        frames=len(error),
        clean_prefix=n,
        tail_frames=len(error) - n,
        color_jumps=color_jumps,
        luma_jumps=sorted(jumps),
        earlier_jumps=sorted(i for i in changes if i < n),
        fraction_over_16=error,
    )


def check(folder, gray):
    (movie,) = (folder / "video").glob("*.MOV")
    result = analyze(chroma(movie), gray)
    (folder / "stop.json").write_text(json.dumps(result, indent=2))
    if result["earlier_jumps"]:
        raise ValueError("Not a static prefix")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    args = parser.parse_args()
    for folder in args.folders:
        a = check(folder, json.loads((folder / "static.json").read_bytes()))
        print(
            folder,
            a["clean_prefix"],
            a["luma_jumps"],
            a["color_jumps"],
            a["fraction_over_16"][-10:],
            flush=True,
        )
