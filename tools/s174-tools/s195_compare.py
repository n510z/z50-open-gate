"""Compare unmodified Z50 movie frames and the measured three-frame residual."""

import argparse
import subprocess
from pathlib import Path

import numpy as np
import s191_fov as fov
import s192_static as static
import s193_band as band
import s195_stop
from PIL import Image, ImageDraw, ImageFont


def triplet(movie, ff):
    cmd = [
        ff,
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-i",
        str(movie),
        "-map",
        "0:V:0",
        "-vf",
        r"select=between(n\,30\,32)",
        "-frames:v",
        "3",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    data = subprocess.check_output(cmd)
    return [Image.fromarray(frame) for frame in np.frombuffer(data, np.uint8).reshape(3, 2560, 3840, 3)]


def measure(folder, ff):
    (movie,) = (folder / "video").glob("*.MOV")
    scan = static.scan(static.decode(movie, ff))
    band.write(folder / "static.json", dict(movie=movie.name, **scan))
    clean = s195_stop.check(folder, scan)["clean_prefix"]
    result = band.report(band.patches(band.decode(movie, ff, clean)), movie.name)
    band.write(folder / "band.json", result)
    print(
        movie.name,
        clean,
        "tail",
        scan["frames"] - clean,
        result["y"]["peak_rms"],
        result["y"]["periodic"],
    )
    return movie, result, scan


def compare(directory, ff):
    canvas = Image.new("RGB", (1100, 818), "#101a27")
    draw = ImageDraw.Draw(canvas)

    def text(x, y, s, size=19, color="#f4f7ff"):
        draw.text((x, y), s, font=ImageFont.truetype("segoeui.ttf", size), fill=color)

    text(25, 9, "Nikon Z50    /    Open Gate    /    3840 × 2560    /    25p", 24)
    metrics = []
    for i, name in enumerate(("p660", "p666")):
        folder = directory / name
        movie, result, _scan = measure(folder, ff)
        frames = triplet(movie, ff)
        metrics.append((movie, result["y"]))
        x = 25 + i * 535
        col = ("#ffbe72", "#52e2ce")[i]
        text(x, 53, f"{movie.stem}     {name[1:]} / {int(name[1:]) // 2}", 22, col)
        frames[0].save(folder / "frame30.png")
        canvas.paste(frames[0].resize((510, 340), Image.Resampling.LANCZOS), (x, 92))
        text(x, 442, "Нижние 40 строк по центру, увеличение в 3 раза", 18)
        for j, frame in enumerate(frames):
            patch = frame.crop((1892, 2520, 1948, 2560))
            canvas.paste(patch.resize((168, 120), Image.Resampling.NEAREST), (x + 171 * j, 482))
            text(x + 171 * j, 607, f"Кадр {30 + j}", 17)
        text(x, 645, "Пик RMS по яркости   %.3f" % result["y"]["peak_rms"], 20, col)
    top = max(0.1, *(y["peak_rms"] for _, y in metrics))
    text(25, 688, "Мерцание по строкам", 18)
    text(25, 714, "Одна шкала для обоих MOV", 16, "#b8c8d7")
    for j in range(3):
        y = 780 - 46 * j
        draw.line((304, y, 1070, y), fill="#35475a")
        text(244, y - 13, "%.2f" % (top * j / 2), 15)
    for i, (_, y) in enumerate(metrics):
        draw.line(
            [(304 + k * 8, 780 - v * 92 / top) for k, v in enumerate(y["profile_rms"])],
            fill=("#ffbe72", "#52e2ce")[i],
            width=3,
        )
    for j in (0, 32, 64, 95):
        text(290 + j * 8, 786, str(2464 + j), 15)
    canvas.save(directory / "pair.png")
    fit = fov.compare(*(fov.frame(m, ff, 30) for m, _ in metrics), allow_partial=True)
    band.write(directory / "relative.json", fit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ffmpeg", required=True)
    args = parser.parse_args()
    compare(args.folder, args.ffmpeg)
