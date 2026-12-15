"""Draw the producer-to-DMA delay and encoded marker gaps in two long MOVs."""

import json
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFont
from s202_chart import PERIOD
from s218_schedule import fields
from s221_check import OUT


def plot():
    canvas = Image.new("RGB", (1180, 682), "#101e2d")
    draw = ImageDraw.Draw(canvas)
    ink, muted, teal, orange = "#edfafb", "#aabed5", "#65e0c3", "#ff9f79"

    def label(x, y, s, size=18, color=ink, bold=False, anchor="lm"):
        draw.text(
            (x, y),
            s,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
            fill=color,
            anchor=anchor,
        )

    label(42, 43, "Z50  /  Минута записи на виртуальную карту", 34, bold=True)
    label(
        42,
        88,
        "Ожидание входа от IIP до чтения кодировщиком, в тактах сенсора. Шаг графика — 1 секунда.",
        20,
        muted,
    )
    datasets = []
    for fps in (25, 40):
        f = OUT / f"minute{fps}"
        a = json.loads((f / "decoded.json").read_bytes())
        ages = [
            int(r["age"])
            for r in fields((f / "devices.log").read_text(errors="replace"), "Z50_IIP_VIDEO_DMA")
        ]
        marks = a["markers"]
        if len(ages) != len(marks) or len(marks) < fps * 60:
            raise ValueError("Incomplete minute")
        gaps = [i for i, (u, v) in enumerate(pairwise(marks), 2) if (v - u) % PERIOD != 1]
        datasets.append((a, ages, gaps))
    top = max(12, max(max(d[1]) for d in datasets))
    for i, (a, ages, gaps) in enumerate(datasets):
        fps = a["fps"]
        y = 311 + i * 231
        title = "4176 × 2784   /   25p" if fps == 25 else "3840 × 2160   /   40p"
        label(42, y - 170, title, 25, ink, True)
        label(
            433,
            y - 170,
            f"Всего кадров  {len(ages)}    •    {len(ages) / fps:.3f} с".replace(".", ","),
            20,
            muted,
        )
        label(
            1135, y - 170, f"Нарушений порядка   {len(gaps)}", 20, orange if gaps else teal, True, "rm"
        )
        for v in [0, top // 2, top]:
            yy = y - 124 * v / top
            draw.line((91, yy, 1136, yy), fill="#30445a")
            label(70, yy, str(v), 17, muted, anchor="rm")
        means = []
        for k in range(60):
            values = ages[k * fps : (k + 1) * fps]
            x = 91 + (k + 0.5) * 1045 / 60
            draw.line(
                (x, y - 124 * max(values) / top, x, y - 124 * min(values) / top),
                fill="#428e91",
                width=10,
            )
            means.append((x, y - 124 * sum(values) / len(values) / top))
        draw.line(means, fill=teal, width=3)
        for k in range(0, 61, 10):
            label(91 + k * 1045 / 60, y + 20, str(k), 17, muted, anchor="mm")
        for pos in gaps:
            x = 91 + (pos - 1) * 1045 / (fps * 60)
            draw.line((x, y, x, y - 124), fill=orange, width=2)
    label(
        42,
        608,
        "Столбцы показывают минимум и максимум, линия — среднее. Метки проверены на всех кадрах, включая STOP.",
        18,
    )
    label(
        42,
        647,
        "QEMU   /   x264   /   синтетический сигнал   /   без пропуска тактов IIP   /   время по шкале MOV",
        18,
        muted,
    )
    canvas.save(OUT / "minutes.png")


if __name__ == "__main__":
    plot()
