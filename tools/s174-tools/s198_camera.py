"""Verify original Field files offline. Never opens a USB connection."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from s191_fov import compare
from s195_compare import measure as scan
from s196_tail import chart, integrity
from s197_crosscheck import measure
from s197_report import frames, gray


ROOT = Path(__file__).resolve().parents[2] / "emulator/reports/s198-evidence"


def read(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def geometry(folder, photo, total):
    with Image.open(photo) as src:
        if src.size != (5568, 3712):
            raise ValueError("Expected a full-size JPEG")
        ref = src.convert("L")
    still = ref.resize((3840, 2560), Image.Resampling.LANCZOS)
    small = np.asarray(ref.resize((1536, 1024), Image.Resampling.LANCZOS), float)
    (movie,) = (folder / "video").glob("*.MOV")
    checks, fits = [], []
    # Regular samples, including the start and final frame before EOF.
    indices = sorted({0, 12, total - 1, total - 5, *range(25, total, 125 if total >= 500 else 25)})
    for i, f in zip(indices, frames(folder, indices), strict=True):
        im = gray(f)
        fits.append(dict(frame=i, **measure(still, im)))
        try:
            reduced = np.asarray(im.resize((1536, 1024), Image.Resampling.LANCZOS), float)
            checks.append(dict(frame=i, **compare(small, reduced, allow_partial=True)))
        except ValueError as e:
            checks.append(dict(frame=i, error=str(e)))
        print(
            i,
            fits[-1]["polygon_percent"],
            fits[-1]["worst_endpoint_loss"],
            checks[-1].get("rectangular_overlap_percent"),
            flush=True,
        )
    (folder / "fit.json").write_text(
        json.dumps(
            dict(
                photo=photo.name,
                movie=movie.name,
                units="output pixels, positive means missing",
                order=["left", "right", "top", "bottom"],
                sensor_verified=False,
                measurements=fits,
            ),
            indent=2,
        )
    )
    (folder / "phase.json").write_text(json.dumps(checks, indent=2))


def last_row_delta(band):
    """Detect a stationary change invisible to the three-phase residual.

    Compare the same two rows within each phase. Scene edges may contribute.
    """
    rows = np.asarray(band["y"]["row_means"], dtype=float)
    if rows.shape != (3, 96) or not np.isfinite(rows).all():
        raise ValueError("Unexpected band row data")
    return np.round(rows[:, -1] - rows[:, -2], 3).tolist()


def summarize(folder):
    verified = read(folder, "integrity")
    stop = read(folder, "stop")
    band = read(folder, "band")
    fit = read(folder, "fit")
    phase = read(folder, "phase")
    samples = fit["measurements"]
    if (
        verified["name"] != fit["movie"]
        or verified["name"] != band["source"]
        or verified["decoded"] != stop["frames"]
        or [m["frame"] for m in samples] != [m["frame"] for m in phase]
    ):
        raise ValueError("Inconsistent evidence")
    phase_values = [
        m["rectangular_overlap_percent"]
        for m in phase
        if m.get("rectangular_overlap_percent") is not None
    ]
    return dict(
        name=verified["name"],
        reference=fit["photo"],
        seconds=verified["decoded"] / 25,
        distinct=verified["distinct"],
        decoded=verified["decoded"],
        sampled=len(samples),
        min_overlap=min(m["polygon_percent"] for m in samples),
        min_margin_lrtb=np.min([-np.array(m["worst_endpoint_loss"]) for m in samples], axis=0).tolist(),
        median_margin_lrtb=[-median(v) for v in zip(*(m["loss"] for m in samples))],
        weak_samples=sum(bool(m["extrapolated"]) for m in samples),
        phase_count=len(phase_values),
        phase_min=min(phase_values, default=None),
        band_rms=[band[c]["peak_rms"] for c in "yuv"],
        periodic=any(band[c]["periodic"] for c in "yuv"),
        last_minus_previous_y_per_phase=last_row_delta(band),
        jumps=len(stop["earlier_jumps"]),
        tail=stop["tail_frames"],
        undo_verified=read(folder.parent, "recheck")["undo_verified"],
    )


def plot(folders, photo):
    results = [summarize(f) for f in folders]
    (ROOT / "hardware.json").write_text(json.dumps(results, indent=2))
    canvas = Image.new("RGB", (1296, 820), "#101927")
    d = ImageDraw.Draw(canvas)

    def label(x, y, s, size=20, color="#e5edf7", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        d.text((x, y), s, font=font, fill=color)

    label(30, 18, "Nikon Z50    /    Field     •     3840 × 2560     /     25p", 30, bold=True)
    label(30, 69, f"Фото    {photo.name}    •    5568 × 3712", 22)
    i = results[-1]["decoded"] // 2
    label(660, 69, f"Видео    {results[-1]['name']}    •    кадр {i}", 22)
    with Image.open(photo) as im:
        canvas.paste(im.resize((606, 404), Image.Resampling.LANCZOS), (30, 112))
    canvas.paste(next(frames(folders[-1], [i])).to_image(width=606, height=404), (660, 112))

    def row(y, values, head=False):
        for n, (x, s) in enumerate(zip((30, 252, 455, 655, 867, 1080), values)):
            label(x, y, s, 18 if head else 22, "#a8bfd6" if head else "#78e0c3" if n == 3 else "#edf3fa")

    row(
        540,
        ["Видео с карты", "Длительность", "Разных кадров", "Мин. охват", "Замеров", "Сбой на STOP"],
        True,
    )
    for j, r in enumerate(results):
        y = 588 + 54 * j
        d.line((30, y - 8, 1266, y - 8), fill="#34465b")
        row(
            y,
            [
                r["name"],
                f"{r['seconds']:.2f} с".replace(".", ","),
                f"{r['distinct']} / {r['decoded']}",
                f"{r['min_overlap']:.4f} %".replace(".", ","),
                str(r["sampled"]),
                str(r["tail"]),
            ],
        )
    label(
        30,
        718,
        "Охват рассчитан относительно фотографии с той же точки. Нижний край сцены размыт.",
        20,
        "#afc5dc",
    )
    label(30, 759, "Все кадры проверены на целостность. Границы измерены на выборке.", 20, "#afc5dc")
    canvas.save(ROOT / "hardware.png")
    print(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", choices=["trial1", "minute"])
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--rescan", action="store_true")
    parser.add_argument("--fit", action="store_true")
    parser.add_argument("--plot", action="store_true")
    opt = parser.parse_args()
    (photo,) = (ROOT / "reference/photo").glob("*.JPG")
    folders = [ROOT / n / "field" for n in opt.runs]
    for folder in folders:
        if opt.rescan:
            print(integrity(folder), flush=True)
            scan(folder, opt.ffmpeg)
        if opt.fit:
            geometry(folder, photo, read(folder, "integrity")["decoded"])
    if opt.plot:
        chart(folders, ROOT / "real-tails.png")
        plot(folders, photo)
