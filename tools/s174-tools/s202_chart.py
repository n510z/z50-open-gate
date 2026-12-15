"""Timed chart for the S202 buffer test. The period 59 is coprime to 34."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s202-evidence"
PERIOD = 59


def make(folder=OUT / "counter", label="NIKON Z50   /   4176 × 2784   /   25p"):
    folder.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("segoeuib.ttf", 220)
    small = ImageFont.truetype("segoeui.ttf", 40)
    for phase in range(PERIOD):
        im = Image.new("RGB", (1400, 932), "#111e30")
        draw = ImageDraw.Draw(im)
        draw.text((700, 185), label, font=small, anchor="mm")
        draw.text((700, 402), f"{phase:02}", font=font, fill="#86efdd", anchor="mm")
        draw.line((120, 604, 1280, 604), width=6, fill="#657c97")
        x = 120 + phase * 20
        draw.ellipse((x - 32, 572, x + 32, 636), fill="#ffc65f")
        for i, color in enumerate(("#d95e64", "#ffc65f", "#84eac0", "#47acd1", "#8681c2", "#cd70ae")):
            draw.rectangle((100 + 200 * i, 690, 299 + 200 * i, 770), fill=color)
            for y0 in (24, 816):
                value = 235 if phase & (1 << i) else 22
                draw.rectangle((110 + 200 * i, y0, 289 + 200 * i, y0 + 91), fill=(value,) * 3)
        im.save(folder / f"test-{phase:02}.png", compress_level=1)


def read_marker(y, *, uhd=False):
    """Read two copies of a six-bit counter independently from decoded luma."""
    h, w = y.shape
    decoded = []
    for cy in ((24, 908) if uhd else (70, 862)):
        bits = []
        for i in range(6):
            cx = 200 + i * 200
            x0, y0 = round(cx * w / 1400), round(cy * h / 932)
            sample = y[y0 - 16 : y0 + 16, x0 - 32 : x0 + 32]
            v = float(np.mean(sample))
            if not (v < 70 or v > 185):
                raise ValueError("Damaged marker")
            bits.append(int(v > 185))
        decoded.append(sum(bit << i for i, bit in enumerate(bits)))
    if decoded[0] != decoded[1] or decoded[0] >= PERIOD:
        raise ValueError(f"Counter mismatch {decoded}")
    return decoded[0]


if __name__ == "__main__":
    make()
