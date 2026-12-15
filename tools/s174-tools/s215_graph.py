"""Render only measurements from completed S215 QEMU runs."""

import json

from PIL import Image, ImageDraw, ImageFont
from s215_trace import OUT


def render(report):
    ink = "#132f47"
    muted = "#43586b"
    tests = [
        ("hold1", "Без задержки", "#127463"),
        ("fault2", "Каждый второй такт", "#16579e"),
        ("fault5", "Каждый пятый такт", "#bf4b26"),
    ]
    im = Image.new("RGB", (1160, 625), "#f8fbff")
    d = ImageDraw.Draw(im)

    def label(x, y, s, size=20, c=ink, bold=False, anchor="la"):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        d.text((x, y), s, font=font, fill=c, anchor=anchor)

    label(44, 24, "QEMU    /    4176 × 2784    /    25p", 22, muted, True)
    label(44, 66, "Как растёт очередь обработки изображения", 34, ink, True)
    label(
        44,
        124,
        "Число ожидающих заданий IIP при каждом прерывании кодировщика",
        21,
        muted,
    )
    n = max(len(report[k]["pressure"]) for k, *_ in tests)
    peak = max(a["iip"] for k, *_ in tests for a in report[k]["pressure"])
    scale = 5 * ((peak + 4) // 5)

    def x(t):
        return 92 + (t - 1) * 1000 / (n - 1)

    def y(v):
        return 419 - 218 * v / scale

    for v in range(0, scale + 1, 5):
        d.line((x(1), y(v), x(n), y(v)), fill="#d3e1ec", width=1)
        label(73, y(v), str(v), 16, muted, anchor="rm")
    for tick in [1, *range(5, n + 1, 5)]:
        label(x(tick), 428, str(tick), 17, muted, anchor="ma")
    for i, (key, name, color) in enumerate(tests):
        r = report[key]
        coords = [(x(row["irq"]), y(row["iip"])) for row in r["pressure"]]
        d.line(coords, fill=color, width=3)
        for a, b in coords:
            d.ellipse((a - 2, b - 2, a + 2, b + 2), fill=color)
        a, b = coords[-1]
        d.ellipse((a - 5, b - 5, a + 5, b + 5), fill=color)
        left = 47 + i * 365
        label(left, 473, name, 22, color, True)
        label(left, 510, f"Выборов из кеша   {r['selection']['cached']}", 19)
        label(left, 542, f"Повторных чтений   {r['repeat_reads']}", 19)
    label(
        45,
        587,
        "Время задержки задано в модели. Точки показывают наблюдения до конца трассы.",
        17,
        muted,
    )
    im.save(OUT / "pressure.png")


if __name__ == "__main__":
    render(json.loads((OUT / "trace-analysis.json").read_bytes()))
