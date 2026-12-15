"""S218. Plot checked MOV markers and the independently timed AVC callbacks."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from s218_schedule import pacing

ROOT = Path(__file__).resolve().parents[2] / "emulator/reports"
OUT = ROOT / "s218-evidence"


def plot():
    canvas = Image.new("RGB", (1240, 760), "#101c2b")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size=21, fill="#e9f4ff", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        draw.text((x, y), text, fill, font)

    label(
        44,
        28,
        "Nikon Z50    /    Повторы кадров при задержках обработки",
        34,
        bold=True,
    )
    label(
        44,
        87,
        "QEMU  •  15 задержек IIP за 30 тактов сенсора  •  одна ячейка на кадр MOV",
        22,
        "#b1c9df",
    )
    label(44, 140, "Режим и модель", 19, "#a3bdd5")
    label(365, 140, "Метки в порядке воспроизведения", 19, "#a3bdd5")
    label(924, 140, "Разных", 19, "#a3bdd5")
    label(1060, 140, "AVC, кадр/с", 19, "#a3bdd5")
    for k, fps in enumerate((25, 40)):
        top = 188 + 226 * k
        label(
            44,
            top,
            ("4176 × 2784   /   25p", "3840 × 2160   /   40p")[k],
            24,
            bold=True,
        )
        for j, (name, desc) in enumerate(
            (
                ("repeat", "Пропуск такта (S217)"),
                ("wait", "Ожидание тройки"),
                ("redo", "Доработка за полтакта"),
            )
        ):
            folder = (ROOT / "s217-evidence" if j == 0 else OUT) / (name + str(fps))
            sy = json.loads((folder / "sync.json").read_bytes())
            clock = pacing((folder / "devices.log").read_text(errors="replace"), fps)
            markers = sy["markers"]
            assert len(markers) == clock["pictures"] == sy["frames"]
            y = top + 45 + j * 48
            label(44, y, desc)
            for i, value in enumerate(markers):
                x = 365 + i * 9
                repeat = i and markers[i - 1] == value
                draw.rounded_rectangle(
                    (x, y + 4, x + 6, y + 26),
                    radius=2,
                    fill="#ff967d" if repeat else "#52dcc5",
                )
            label(924, y, f"{len(set(markers))} / {len(markers)}", bold=True)
            label(1060, y, f"{clock['effective_fps']:.2f}".replace(".", ","), bold=True)
    label(44, 656, "Новая метка", 20, "#52dcc5", True)
    label(208, 656, "Повтор", 20, "#ff967d", True)
    label(
        365,
        656,
        "Темп AVC измерен по виртуальному времени между первым и последним кадром.",
        18,
    )
    label(
        44,
        708,
        "Синтетическая мишень и x264. Скорость аппаратного кодировщика Z50 здесь не измеряется.",
        19,
        "#b1c9df",
    )
    canvas.save(OUT / "cadence.png")


if __name__ == "__main__":
    plot()
