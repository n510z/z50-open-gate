"""Generate a comparison from the S195 capture report and source pixels."""

import argparse
import json
from pathlib import Path
from statistics import median

import av
from PIL import Image, ImageDraw, ImageFont


def main(folder):
    p = folder / "pair/p666"
    (movie,) = (p / "video").glob("*.MOV")
    (photo,) = (folder / "reference/photo").glob("*.JPG")
    metrics = json.loads((p / "fit.json").read_bytes())["measurements"]
    pct = median(a["rectangular_overlap_percent"] for a in metrics)
    loss = [
        round(median(a[axis]["edge_loss_percent"][j] for a in metrics) * length / 100)
        for axis, length in [("x", 3840), ("y", 2560)]
        for j in range(2)
    ]
    n = json.loads((p / "stop.json").read_bytes())["clean_prefix"]
    with av.open(str(movie)) as src:
        v = src.streams.video[0]
        src.seek(int((n - 1) / 25 / v.time_base), stream=v)
        ends = [
            frame.to_image().resize((270, 180), Image.Resampling.LANCZOS)
            for frame in src.decode(video=0)
            if round(frame.time * 25) in (n - 1, n)
        ]
    assert len(ends) == 2
    out = Image.new("RGB", (1110, 720), "#101a27")
    draw = ImageDraw.Draw(out)

    def label(x, y, s, size=20, col="#f1f6fc"):
        draw.text((x, y), s, fill=col, font=ImageFont.truetype("segoeui.ttf", size))

    label(26, 13, "Охват кадра Z50   /   Одинаковая точка съёмки", 26)
    for j, (im, title) in enumerate(
        [
            (photo, f"Фото   {photo.name}    ·    5568 × 3712"),
            (p / "frame30.png", f"Видео   {movie.name}    ·    3840 × 2560"),
        ]
    ):
        x = 26 + j * 540
        label(x, 64, title, 20, "#bccbdd")
        with Image.open(im) as frame:
            out.paste(frame.resize((516, 344), Image.Resampling.LANCZOS), (x, 104))
    label(26, 469, f"{pct:.2f}".replace(".", ",") + " % площади фото", 29, "#52e2ce")
    label(26, 528, "Оценка потерь в пикселях видео", 19)
    label(26, 566, f"Слева ≈ {loss[0]}       Справа ≈ {loss[1]}", 20)
    label(26, 604, f"Сверху ≈ {loss[2]}     Снизу ≈ {loss[3]}", 20)
    label(26, 665, "Замер по JPEG, без проверки всей матрицы", 16, "#bccbdd")
    label(506, 470, "Остановка REC  ·  начало сбоя цвета", 20, "#ffbe72")
    for j, im in enumerate(ends):
        x = 507 + 292 * j
        out.paste(im, (x, 510))
        label(x, 691, f"Кадр {n - 1 + j}", 15)
    out.save(folder / "field.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
