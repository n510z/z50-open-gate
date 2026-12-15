"""Plot the actual stock measurements, with separate scales for the queues."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "emulator/reports/s219-evidence"


def draw():
    data = json.loads((OUT / "analysis.json").read_bytes())
    frames = sum(v["frames"]["n"] for v in data.values())
    image = Image.new("RGB", (1160, 580), "#101E2D")
    g = ImageDraw.Draw(image)

    def label(x, y, value, size=20, fill="#edf6ff", bold=False, anchor="lm"):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        g.text((x, y), str(value), font=font, fill=fill, anchor=anchor)

    label(45, 46, "Nikon Z50    /    Два замера на камере", 34, bold=True)
    label(
        45,
        95,
        f"3840 × 2160   •   29,97 кадра/с   •   {frames} кадров проверено   •   H.264 High 5.1",
        22,
        "#b8cfe0",
    )
    for j, (name, clip) in enumerate(data.items()):
        left = 85 + j * 550
        right = left + 463
        series = [
            json.loads(s)
            for s in (OUT / name / "timeline.jsonl").read_text().splitlines()
        ]
        label(left, 160, clip["file"]["name"], 23, bold=True)
        label(
            right,
            160,
            f"{clip['video']['video_mbps']:.2f} Мбит/с".replace(".", ","),
            20,
            "#b8cfe0",
            anchor="rm",
        )
        for n in range(0, 9, 2):
            y = 420 - 26 * n
            g.line((left, y, right, y), fill="#33485b")
            label(left - 16, y, n, 17, "#b8cfe0", anchor="rm")
        for n in (1, 3, 5, 7, 9):
            label(left + n * 46, 447, f"{n} с", 17, "#b8cfe0", anchor="mm")
        for key, color in (("iip", "#52dcc5"), ("out_ring", "#ffbc74")):
            for row in series:
                a, b, *v = row[key]
                x = left + 46 * (a + b) / 2
                y = 420 - 26 * (v[0] if key == "iip" else (v[0] - v[1]) % 180)
                g.ellipse((x - 3, y - 3, x + 3, y + 3), fill=color)
    label(48, 494, "●  Задания обработки IIP", 21, "#52dcc5", True)
    label(415, 494, "●  Выходная очередь", 21, "#ffbc74", True)
    label(
        48,
        544,
        "Каждая точка — один опрос по USB. Между опросами возможны короткие пики.",
        20,
        "#b8cfe0",
    )
    image.save(OUT / "queues.png")


if __name__ == "__main__":
    draw()
