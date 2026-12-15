"""Measure actual decoded motion and frequency response of QEMU, not of Nikon optics."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(
    os.environ.get(
        "Z50_S200_OUT", Path(__file__).resolve().parents[2] / "emulator/reports/s200-evidence"
    )
).resolve()
SOURCE = OUT / "target"
# Cycles over the 4180 out of 4200 columns visible to WI. Avoid Nyquist itself.
FREQ = [320, 1280, 1800, 1930, 2016, 2056, 2076, 2104, 2180]


def make():
    SOURCE.mkdir(exist_ok=True, parents=True)
    x = (np.arange(5600) + 0.5 - 5600 * 10 / 4200) / (5600 * 4180 / 4200)
    gray = np.full((3728, 5600), 52, np.uint8)
    for i, f in enumerate(FREQ):
        gray[440 + i * 360 : 780 + i * 360] = np.rint(128 + 92 * np.sin(2 * np.pi * f * x + 0.3))
    for j in range(4):
        image = Image.fromarray(gray)
        draw = ImageDraw.Draw(image)
        draw.rectangle((1400 * j + 160, 60, 1400 * j + 1240, 360), fill=228)
        image.save(SOURCE / f"phase-{j}.png", compress_level=2)


def check(folder):
    with (folder / "movie.json").open() as f:
        data = json.load(f)
    if data["input_path"]["errors"] or not data["input_path"]["wi_order"]:
        raise ValueError("WI input path failed")
    path = folder / "fat-001.mov"
    log = (folder / "devices.log").read_text(errors="replace")
    if "Z50_IIP_VIDEO input=5600x3728 frames=4" not in log:
        raise ValueError("Unexpected Bayer input")
    widths = set(map(int, re.findall(r"^Z50_IIP_CROP .*?valid=1 .*?width=(\d+)", log, re.MULTILINE)))
    if widths not in ({4180}, {4188}):
        raise ValueError("Uncalibrated window")
    crop = widths.pop()
    expected = [round(f * crop / 4180) for f in FREQ]
    dma = list(map(int, re.findall(r"^Z50_IIP_VIDEO_DMA .*?input=(\d+) ", log, re.MULTILINE)))
    pictures = []
    levels = []
    with av.open(str(path)) as mov:
        v = mov.streams.video[0]
        w, h = v.width, v.height
        if (w, h, v.average_rate) != (4176, 2784, 25):
            raise ValueError("Unexpected video track")
        for i, f in enumerate(mov.decode(v)):
            if f.is_corrupt or f.pts * f.time_base * 25 != i:
                raise ValueError("Bad frame")
            plane = f.planes[0]
            y = np.frombuffer(plane, dtype=np.uint8).reshape(h, plane.line_size)[:, :w]
            boxes = y[80:220].reshape(140, 4, w // 4).mean(axis=(0, 2))
            if np.ptp(boxes) < 75:
                raise ValueError("Marker missing")
            pictures.append(int(boxes.argmax()))
            bands = []
            for j, cycles in enumerate(expected):
                pos = round((610 + j * 360 - 2) * h / 3723)
                row = y[pos - 64 : pos + 64].mean(axis=0)
                amp = 2 * np.abs(np.fft.rfft(row - row.mean())) / w
                bands.append(
                    (int(np.argmax(amp)), float(amp.max()), float(amp[min(cycles, w - cycles)]))
                )
            levels.append(bands)
        if (
            len(pictures) != v.frames
            or pictures != dma
            or not pictures
            or any(p != (pictures[0] + j) % 4 for j, p in enumerate(pictures))
        ):
            raise ValueError("Frame count, phase or DMA mismatch")
    summary = []
    for freq, col in zip(expected, zip(*levels), strict=True):
        peak, high, response = np.median(col, axis=0)
        summary.append(
            {
                "cycles": freq,
                "dominant": int(peak),
                "amplitude": round(float(high), 3),
                "target_or_folded_amplitude": round(float(response), 3),
                "above_nyquist": freq > w / 2,
            }
        )
    result = {
        "cycle_failures": data["cycle"]["failures"],
        "crop_width": crop,
        "frames": len(pictures),
        "decoded_phases": pictures,
        "dma": dma,
        "response": summary,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "limitations": "Four-phase synthetic Bayer chart. QEMU bilinear sub-lattices and x264, not physical T1 or camera MTF.",
    }
    (folder / "pattern.json").write_text(json.dumps(result, indent=2))
    print(pictures, summary)
    if result["cycle_failures"]:
        raise ValueError(f"Video measured, WI cycle incomplete: {result['cycle_failures']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", type=Path)
    a = p.parse_args()
    check(a.check) if a.check else make()
