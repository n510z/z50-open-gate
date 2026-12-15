"""Separate hardware rate estimates from the QEMU grid experiment."""

import json

from PIL import Image, ImageDraw, ImageFont
from s216_analyze import OUT


def read(path):
    return json.loads(path.read_bytes())


def rates():
    s213 = OUT.parent / "s213-evidence"
    m = read(s213 / "analysis.json")["bursts"]
    hw = read(OUT.parent / "s214-evidence/analysis.json")["physical"]
    secs = hw["last_s"] - hw["first_s"]
    first, last = hw["avc_first_last"]
    samples = [m["32"], *m["35"]["tail"]]
    clock = read(s213 / "clock.json")["irq"]
    return {
        "scope": "Hardware logs only. Counter rates are not frame rates. No clock setting is inferred.",
        "uhd_capture_proxy": [
            {
                "input_per_s": x["allocated_hz"],
                "retired_proxy_per_s": x["retired_proxy_hz"],
                "required_throughput_gain_percent_to_40": 100
                * (40 / x["retired_proxy_hz"] - 1),
            }
            for x in samples
        ],
        "failed_s214_after_stop": {
            "seconds": secs,
            "iip_depth": hw["iip"],
            "pending": hw["pending"],
            "attempt_counter_per_s": (last[0] - first[0]) / secs,
            "output_counter_per_s": (last[1] - first[1]) / secs,
        },
        "isolated_uhd_encoder": {
            "budget_ms_40": 25,
            "measurements": [
                {
                    "file": k,
                    "median_ms": x["median_ms"],
                    "peak_ms": x["max_ms"],
                    "gain_percent_to_22_5ms": 100 * (x["max_ms"] / 22.5 - 1),
                }
                for k, x in clock.items()
                if x["size"] == [3840, 2160] and x.get("median_ms")
            ],
        },
    }


def chart():
    summaries = read(OUT / "analysis.json")
    matching = read(OUT / "comparison.json")
    tags = matching["tags"]
    image = Image.new("RGB", (1200, 618), "#F4F7FB")
    draw = ImageDraw.Draw(image)

    def label(x, y, value, size=20, color="#152944", bold=False, anchor="lm"):
        font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        draw.text((x, y), str(value), font=font, fill=color, anchor=anchor)

    label(46, 48, "Nikon Z50   /   4176 × 2784   /   25p", 30, bold=True)
    label(1150, 48, "QEMU    •    S216", 20, "#326287", True, "rm")
    label(
        46, 94, "Одинаковая искусственная задержка обработки во всех трёх прогонах", 23
    )
    green = "#158270"
    red = "#C43E37"
    for x, color, title in [
        (48, green, "Номер совпал"),
        (275, red, "Запись уже выдана другому заданию"),
    ]:
        draw.rounded_rectangle((x, 131, x + 16, 147), 4, fill=color)
        label(x + 26, 139, title, 18)
    label(
        1150,
        139,
        "Цвет показывает состояние записи, а не кадра",
        16,
        "#46617F",
        anchor="rm",
    )
    label(48, 193, "Вариант", 17, "#46617F")
    label(275, 193, "Номер задания", 17, "#46617F")
    label(1148, 193, "Ошибки", 17, "#46617F", anchor="rm")
    dx = 776 / len(tags)
    for i, n in enumerate(tags):
        if dx >= 23 or i % 2 == 0:
            label(275 + (i + 0.5) * dx, 225, n, 15, "#46617F", anchor="mm")
    for j, (name, title) in enumerate(
        [
            ("base", "10 записей"),
            ("fast", "10 записей, CPU ×2"),
            ("grid20", "20 записей"),
        ]
    ):
        y = 264 + 98 * j
        wrong = matching["runs"][name]["wrong"]
        label(48, y, title, 20, bold=True)
        for i, n in enumerate(tags):
            x = 275 + i * dx
            draw.rounded_rectangle(
                (x + 1, y - 16, x + dx - 2, y + 16),
                4,
                fill=red if n in wrong else green,
            )
        label(
            1148,
            y,
            f"{len(wrong)} / {len(tags)}",
            20,
            red if wrong else green,
            True,
            "rm",
        )
        movie = next(iter(summaries[name]["movies"].values()), None)
        note = "MOV отсутствует"
        if movie:
            note = f"MOV целиком, уникальных меток {movie['distinct']} из {movie['frames']}, соседних повторов {movie['adjacent_repeats']}"
        label(275, y + 41, note, 18, "#46617F")
    draw.line((48, 543, 1150, 543), fill="#C2D2DF", width=2)
    label(
        48,
        577,
        "Сравнены общие номера заданий. CPU ×2 означает удвоенный бюджет инструкций эмулятора.",
        19,
    )
    image.save(OUT / "jobs.png")


if __name__ == "__main__":
    (OUT / "rates.json").write_text(
        json.dumps(rates(), indent=2) + "\n", encoding="utf8"
    )
    chart()
