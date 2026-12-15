"""Plot actual polling jitter separately from QEMU encoder callbacks."""

import json
import re
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFont
from s218_schedule import fields
from s221_check import OUT


def plot():
    canvas = Image.new("RGB", (1180, 706), "#0d1a2c")
    draw = ImageDraw.Draw(canvas)
    ink, muted, green, orange = "#eff7ff", "#aec0d7", "#53d7c6", "#ffab72"

    def label(x, y, s, size=18, color=ink, bold=False, anchor="lm"):
        draw.text(
            (x, y),
            s,
            font=ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size),
            fill=color,
            anchor=anchor,
        )

    label(42, 43, "Z50  /  Интервалы между кадрами в QEMU", 34, bold=True)
    label(42, 91, "Отклонение от периода, мс", 20, muted)
    for x, c, t in [(417, green, "Выдача кадра AVC"), (671, orange, "Чтение статуса прошивкой")]:
        draw.line((x, 92, x + 29, 92), fill=c, width=4)
        label(x + 40, 91, t, 20, c)
    for i, (name, title) in enumerate(
        [("length25", "4176 × 2784   /   25p"), ("long", "3840 × 2160   /   40p")]
    ):
        f = OUT / name
        data = json.loads((f / "audit.json").read_bytes())
        c = data["clips"][0]
        log = (f / "devices.log").read_text()
        times = [int(r["ns"]) for r in fields(log, "Z50_H264_PICTURE")]
        reads = [
            int(t)
            for v, t in re.findall(
                r"^Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=(0x[0-9a-f]+) .*? ns=(\d+) rejected=0",
                log,
                re.MULTILINE,
            )
            if int(v, 16) & 4096
        ]
        assert len(reads) == len(times) == c["frames"]
        period = 1000 / data["fps"]
        mid = 257 + i * 236
        label(42, mid - 112, title, 24, ink, True)
        label(
            420,
            mid - 112,
            f"Кадров  {len(times)}   •   {c['seconds']} с   •   период {period:.0f} мс".replace(
                ".", ","
            ),
            19,
            muted,
        )
        outside = data["guest_reads"]["intervals_outside_1pct"]
        label(1135, mid - 112, f"Чтения вне ±1 %   {outside}", 19, orange, True, "rm")
        for v, t in [(1, "+1"), (0, "0"), (-1, "−1")]:
            yy = mid - v * 72
            draw.line((93, yy, 1135, yy), fill="#344459")
            label(71, yy, t, 17, muted, anchor="rm")
        for xs, col in [(reads, orange), (times, green)]:
            points = [
                (93 + j * 1042 / (len(xs) - 2), mid - 72 * ((v - u) / 1e6 - period))
                for j, (u, v) in enumerate(pairwise(xs))
            ]
            draw.line(points, fill=col, width=2)
        for k in [2, 50, 100, 150, 200, len(times)]:
            label(93 + (k - 2) * 1042 / (len(times) - 2), mid + 90, str(k), 16, muted, anchor="mm")
    label(
        42,
        627,
        "По горизонтали указан номер кадра в MOV. На обоих графиках выдача AVC идёт с заданным периодом.",
        18,
    )
    label(
        42,
        667,
        "Синтетический источник, x264, 15 задержанных тактов с восстановлением. Скорость чипа камеры не измерялась.",
        18,
        muted,
    )
    canvas.save(OUT / "timing.png")


if __name__ == "__main__":
    plot()
