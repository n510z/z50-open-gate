"""Plot two copies of the marker read from each unmodified FAT movie."""

import json

from PIL import Image, ImageDraw, ImageFont
from s217_refill import OUT


def plot():
    image = Image.new("RGB", (1160, 640), "#101928")
    g = ImageDraw.Draw(image)

    def label(x, y, string, size=22, color="#f1f6ff"):
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)
        g.text((x, y), string, font=font, fill=color)

    label(45, 28, "Nikon Z50   /   Какие кадры попали в MOV", 34)
    label(
        45,
        81,
        "QEMU   •   Синтетическая мишень   •   Один прямоугольник на каждый кадр файла",
        22,
        "#b6c4db",
    )
    for i, key in enumerate(("repeat25", "repeat40", "clean40")):
        result = json.loads((OUT / key / "sync.json").read_bytes())
        markers = result["markers"]
        assert len(markers) <= 58 and all(0 <= m < 59 for m in markers)
        y = 145 + i * 140
        prefix = "4176 × 2784   25p" if i == 0 else "3840 × 2160   40p"
        name = prefix + ("   /   задержка IIP" if i < 2 else "   /   без задержки")
        label(45, y, name, 25)
        label(784, y, f"{len(set(markers))} разных меток из {len(markers)}", 24)
        for j, m in enumerate(markers):
            repeat = j and m == markers[j - 1]
            x = 46 + 18 * j
            g.rounded_rectangle(
                [x, y + 44, x + 14, y + 82], 3, fill="#ffae55" if repeat else "#37d4b4"
            )
            if (j + 1) % 5 == 0 or not j:
                label(x - 2, y + 89, str(j + 1), 16, "#bbc9e1")
        for row in result["waits"] or []:
            x = 46 + 18 * row["frame"]
            g.rectangle([x - 2, y + 41, x + 16, y + 85], outline="#ffffff", width=2)
    label(45, 576, "Новая метка", 21, "#37d4b4")
    label(255, 576, "Повтор", 21, "#ffae55")
    label(423, 576, "Белая рамка — ожидание буфера перед кодированием", 21)
    image.save(OUT / "frames.png")


if __name__ == "__main__":
    plot()
