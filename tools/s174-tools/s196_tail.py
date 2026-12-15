"""Inspect the original Z50 movie and visualize four frames up to EOF, with no trimming."""

import argparse
import hashlib
import json
import mmap
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from s186_date import inspect
from s195_shift import displacement


def integrity(folder, observe=None):
    """Independent full decode. Compare timestamps, hashes and actual PCM sample count."""
    (movie,) = (folder / "video").glob("*.MOV")
    (manifest,) = json.loads((movie.parent / "download-manifest.json").read_bytes())
    with movie.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    if sha != manifest["sha256"] or movie.stat().st_size != manifest["size"]:
        raise ValueError("Camera download mismatch")
    frames, seen, duplicates = [], set(), []
    samples = 0
    with av.open(str(movie)) as src:
        (video,) = src.streams.video
        (audio,) = src.streams.audio
        if audio.rate != 48000 or audio.channels != 2 or audio.codec_context.name != "pcm_s16le":
            raise ValueError("Expected stereo PCM 48 kHz")
        video.thread_type = "AUTO"
        for frame in src.decode(video=0, audio=0):
            if isinstance(frame, av.AudioFrame):
                if frame.pts * frame.time_base * 48000 != samples:
                    raise ValueError("Nonconsecutive audio timestamps")
                samples += frame.samples
                continue
            if frame.pts * frame.time_base * 25 != len(frames) or frame.is_corrupt:
                raise ValueError("Missing or corrupt video frame")
            if observe is not None:
                observe(frame)
            h = hashlib.blake2b(digest_size=16)
            for plane in frame.planes:
                if plane.width != plane.line_size:
                    raise ValueError("Unexpected decoded pitch")
                h.update(memoryview(plane)[: plane.line_size * plane.height])
            key = h.hexdigest()
            if key in seen:
                duplicates.append(len(frames))
            frames.append(key)
            seen.add(key)
        if len(frames) != video.frames or samples != len(frames) * 1920:
            raise ValueError("Incomplete decode or audio length mismatch")
    report = dict(
        name=movie.name,
        verified_sha256=sha,
        decoded=len(frames),
        distinct=len(seen),
        pcm_samples=samples,
        contiguous_pts=True,
        duplicates=duplicates,
    )
    (folder / "integrity.json").write_text(json.dumps(dict(report, blake2b_128=frames), indent=1))
    return report


def tail(folder):
    (movie,) = (folder / "video").glob("*.MOV")
    stop = json.loads((folder / "stop.json").read_bytes())
    n = stop["frames"]
    with movie.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        meta = inspect(data)
    out = dict(
        name=movie.name,
        frames=n,
        previews=meta["previews"],
        created=meta["headers"][0]["created_utc"],
        jumps=stop["earlier_jumps"],
        bad_tail=stop["tail_frames"],
        last={},
    )
    pictures = []
    with av.open(str(movie)) as src:
        (v,) = src.streams.video
        (a,) = src.streams.audio
        if v.frames != n or v.average_rate != 25 or (v.width, v.height) != (3840, 2560):
            raise ValueError("Unexpected video track")
        out.update(
            audio_samples=a.frames,
            audio_rate=a.rate,
            channels=a.channels,
            audio_matches=a.duration * a.time_base == v.duration * v.time_base,
            seconds=float(v.duration * v.time_base),
            video=v.codec_context.name,
            audio=a.codec_context.name,
        )
        first = n - 8
        src.seek(int(first / 25 / v.time_base), stream=v)
        for frame in src.decode(v):
            i = round(frame.time * 25)
            if i < first:
                continue
            planes = [
                np.frombuffer(p, np.uint8).reshape(p.height, p.line_size)[:, : p.width].copy()
                for p in frame.planes
            ]
            if i == first:
                reference = planes
            if i >= n - 4:
                pictures.append((i, frame.to_image(width=300, height=200)))
                out["last"][i] = {
                    k: displacement(r, p) for k, r, p in zip(("Y", "Cb", "Cr"), reference, planes)
                }
    if list(out["last"]) != list(range(n - 4, n)):
        raise ValueError("Incomplete EOF")
    (folder / "tail.json").write_text(json.dumps(out, indent=2))
    print(
        movie.name,
        n,
        out["audio_matches"],
        out["previews"],
        out["bad_tail"],
        [tuple(x["rows"] for x in p.values()) for p in out["last"].values()],
        flush=True,
    )
    return out, pictures


def chart(folders, path):
    canvas = Image.new("RGB", (1260, 80 + 302 * len(folders)), "#101927")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, s, size=19, color="#edf3fa"):
        draw.text((x, y), s, font=ImageFont.truetype("segoeui.ttf", size), fill=color)

    label(
        22,
        12,
        "Nikon Z50     /     Open Gate     3840 × 2560     25p                 Последние 4 кадра исходных MOV",
        25,
    )
    for j, folder in enumerate(folders):
        info, pictures = tail(folder)
        y = 68 + j * 302
        name = info["name"]
        n = info["frames"]
        bad = info["bad_tail"]
        label(22, y, f"{name}     {info['seconds']:.2f} с     •     {n} кадров", 21)
        label(
            665,
            y,
            f"Скачки в конце     {bad}     /     раньше     {len(info['jumps'])}",
            21,
            "#ffb582" if bad or info["jumps"] else "#60e2bd",
        )
        for k, (i, im) in enumerate(pictures):
            x = 21 + k * 306
            canvas.paste(im, (x, y + 41))
            shift = info["last"][i]
            label(
                x,
                y + 249,
                f"№ {i}     Cb {shift['Cb']['rows']}     Cr {shift['Cr']['rows']}",
                17,
                "#ffb582" if i >= n - bad else "#a9c1de",
            )
    canvas.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--verify", action="store_true", help="Decode and hash each frame and verify PCM"
    )
    args = parser.parse_args()
    if args.verify:
        for folder in args.folders:
            print(integrity(folder), flush=True)
    chart(args.folders, args.output)
