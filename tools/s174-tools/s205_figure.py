"""Show unaltered decoded thumbnails at the start, counter wrap and STOP."""

import json
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s205-evidence"


def render():
    sheet = Image.new("RGB", (1340, 850), "#0b1524")
    draw = ImageDraw.Draw(sheet)

    def label(x, y, text, size, fill="#e4edf8", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), text, font=font, fill=fill, anchor="lm")

    label(30, 42, "Nikon Z50    /    Кадры из MOV на виртуальной карте", 32, bold=True)
    for row, sub in enumerate(("25-native/qemu", "40-native")):
        folder = OUT / sub
        j = json.loads((folder / "decoded.json").read_bytes())
        if not j["movie_and_input_verified"] or not j["native_config"]:
            raise ValueError("Expected a verified native run")
        n = j["frames"]
        fps = j["fps"]
        wrap = j["markers"].index(0, 1)
        indices = [0, wrap - 1, wrap, n - 1]
        y = 96 + row * 350
        with av.open(str(folder / "fat-001.mov")) as movie:
            v = movie.streams.video[0]
            label(30, y, f"{v.width} × {v.height}    /    {fps}p", 25, "#86efdd", True)
            label(
                455,
                y,
                f"{n} кадров     •     {n / fps:.2f} с     •     {j['pcm_pairs']:,} стереопар PCM".replace(
                    ",", " "
                ),
                21,
            )
            for i, frame in enumerate(movie.decode(v)):
                if i not in indices:
                    continue
                x = 30 + indices.index(i) * 323
                im = frame.to_image()
                im.thumbnail((310, 210), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y + 38 + (210 - im.height) // 2))
                label(x, y + 277, f"№ {i + 1:02}     {float(frame.pts * frame.time_base):.3f} с", 20)
                if i == n - 1:
                    label(x + 221, y + 277, "STOP", 18, "#ffc65f", True)
    label(
        30,
        811,
        "Синтетическая мишень повторяется через 59 кадров. Время взято из видеодорожки.",
        21,
        "#9eb5cc",
    )
    sheet.save(OUT / "frames.png")


if __name__ == "__main__":
    render()
